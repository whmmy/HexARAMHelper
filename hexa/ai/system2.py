"""System 2：加载期 ChampionContext 生成（计划 §2，每局 1 次）

输入：英雄 + 双方阵容（含敌方伤害构成）+ 敌方实战事实（有快照回流时：
    等级/KDA/实际装备原样直出）+ 出装事实（《海斗出装事实》为主源 /
    《OP.GG 数据》兜底，海斗为主案 20261207）+ 海克斯先验 top20
  （逐条带 KB 语义标签：path_bias/tags/升级型——新模式海克斯基座模型多无
  先验，喂事实把"评亲和"从考幻觉变成按事实+阵容做语境排序）
  + 第三方人工套路《套路参考》（套路接入案 20261130，纯可选上下文：
  只作海克斯亲和排序/note 与流派命名参考，出装仍锚出装事实（《海斗出装
  事实》/《OP.GG 数据》）；无缓存不进 prompt）
输出：ChampionContext（海克斯亲和/出门装方案/多流派出装方案/海克斯→出装联动）
质量链：JSON 解析 → schema 校验 → 装备/海克斯名过 B 层校验（防幻觉）
      → 失败重试 1 次（附上次失败原因）→ 再失败降级规则版 Context（离线兜底）。
"""
import threading

from hexa.ai.client import LLMError, parse_json
from hexa.core.rules_engine import _is_fullstat_item
# 套路接入案 20261130：第三方「海克斯大乱斗一图流」人工套路只读加载器。
# 别名 strat 而非 strategies——ChampionContext.strategies 属性与 generate
# 局部变量都要用原名，模块名让位（缺缓存时接口全返空，见加载器头注）。
from hexa.knowledge import strategies as strat

SYSTEM_PROMPT = """你是英雄联盟「海克斯大乱斗（ARAM Mayhem）」的版本军师。\
你的任务：为指定英雄预生成一局的知识上下文（ChampionContext），供局内快速裁决使用。

铁律：
1. 海克斯名必须严格使用《海克斯候选名单》中的原名；装备名必须是《出装事实》（《海斗出装事实》或《OP.GG 数据》）中的原名或英雄联盟国服真实装备名（输出会逐名校验，无效名直接丢弃），禁止编造、改写、缩写。
2. 出装方案以《出装事实》为核心锚点：每个方案的核心三件取自其中的高频组合（《海斗出装事实》下即流派的核心三件，或某一特殊玩法的推荐出装）；在此基础上结合双方阵容构成做适配性权衡并写进 note——例如敌方坦克多/堆护甲时考虑破甲或百分比伤害件、敌方堆魔抗时考虑法穿件、敌方治疗体系强时考虑重伤件、敌方爆发/刺客威胁高时考虑保命件。针对方向由你自行判断，方案里不需要的就不加。
3. 方案是"流派"而非伤害类型：同一伤害类型可以有多个流派方案（如 AP 的灼烧消耗流/金身容错流/爆发流），也要覆盖其他伤害类型的方案；每个方案是一套完整出装序列，供局内按战局切换。
4. "升级型"海克斯的决策语义是"升级哪件已购装备"，写亲和 note 时据此与普通海克斯区分。
5. 只输出 JSON，不输出任何其他文字。
6. 若提供了《套路参考》：它是第三方人工撰写的攻略，仅作海克斯亲和的排序与 note、流派命名与适配理由的参考；其中的海克斯名已过白名单，可以用于 augment_affinity（包括不在《海克斯候选名单》top20 里的）；套路里的出装不作为依据，不得因此改变方案核心三件的锚点（《出装事实》）。

输出 JSON schema（字段缺一不可）：
{
 "briefing":         "<=40字开局定调",                                                      // 一句话概括本局要点：敌方构成威胁/我方阵容缺口/出装大方向，供局内常驻展示
 "augment_affinity": [{"name":"海克斯名","bias":"ad|ap|tank|none","note":"<=18字"}],   // 12~20 个，按该英雄适配度降序
 "opening_items":    [{"combo":["装备名"],"when":"<=10字适用场景"}],                    // 恰好 3 组
 "builds":           [{"name":"<=8字流派名","path":"ap|ad|tank","items":["装备名"],      // 2~4 个方案
                       "note":"<=24字本局适配理由"}],
 "skill_order":      "主X副Y",
 "augment_item_links":[{"augment":"海克斯名","shift":"出装影响<=20字","reason":"<=24字"}] // 0~5 条
}"""


# 海斗联动铁律 7（海斗为主案 20261207）：仅海斗为主英雄拼在 SYSTEM_PROMPT
# 末尾；OP.GG 英雄的 system prompt 不含铁律 7（其与接入前的差异仅铁律
# 1/2/6 措辞按出装事实改写）。内容按任务书原文，出处数据（流派常配海克斯/
# 特玩必备、优先海克斯）装载端已过白名单，故允许模型用于 augment_affinity
# 并点名构建。
HAIDOU_LINK_RULE = (
    "7. 出装与海克斯是联动的：《海斗出装事实》里每个流派列了常配海克斯，"
    "特殊玩法以「必备海克斯」为核心并给出整套出装。围绕某个海克斯构建的"
    "方案，要在 name 或 note 里点明核心海克斯；流派常配海克斯与特殊玩法的"
    "必备、优先海克斯已过白名单，可以用于 augment_affinity（包括不在"
    "《海克斯候选名单》top20 里的），但仍须逐字使用原名。")


def _haidou_facts_of(kb, hero: str):
    """海斗为主英雄的归一化事实（防御式读取，海斗为主案 20261207）。

    代理/替身 kb（冒烟测试里的 _NoAnchorKB 等）未必有 build_source/
    haidou_facts 方法，查询中途形状异常也要兜——一律按非海斗处理：
    prompt/锚门/rule_context 全部保持 OP.GG 现状逐字节不变。
    """
    src = getattr(kb, "build_source", None)
    facts = getattr(kb, "haidou_facts", None)
    if src is None or facts is None:
        return None
    try:
        if src(hero) != "haidou":
            return None
        data = facts(hero)
    except (AttributeError, TypeError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _fmt_qty(names: list) -> str:
    """出门件渲染（海斗为主案 20261207）：重复件合并写「名×n」，其余原名。"""
    counts, order = {}, []
    for n in names:
        if n not in counts:
            order.append(n)
        counts[n] = counts.get(n, 0) + 1
    return "+".join(f"{n}×{counts[n]}" if counts[n] > 1 else n for n in order)


def _fmt_haidou(kb, hero: str) -> str:
    """《海斗出装事实》块（海斗为主案 20261207，站点归一化事实数据直出）。

    仅海斗为主英雄渲染（_fmt_builds 路由）：流派（样本量降序，前 5）+
    特殊玩法（前 4）；常配/必备海克斯名装载端已过白名单，原样直出让
    模型自己下判断（数据出事实、模型出判断，不做代码侧预消化）。
    空段省略；重复出门件写「名×n」；summary 截 80 字；胜率/选取率装载
    即剥离，此处天然无数字（合规红线，冒烟咬住）。facts 缺席 → 空串。
    """
    facts = _haidou_facts_of(kb, hero)
    if not facts:
        return ""
    lines = [f"来源：海斗数据站 版本 {facts.get('patch') or ''}"
             f"（数据日期 {facts.get('fetched_at') or ''}）"]
    flows = [f for f in facts.get("flows") or [] if isinstance(f, dict)]
    if flows:
        lines.append("流派（按样本量降序；「常配海克斯」= 该流派里最常选的"
                     "海克斯，各稀有度列前 4）：")
        for i, f in enumerate(flows[:5], 1):
            head = (f"{i}. {f.get('name') or ''}"
                    f"（{f.get('sample_count') or 0} 局"
                    + ("，站方标注估算" if f.get("estimated") else "") + "）")
            bits = []
            core = [n for n in f.get("core") or [] if n]
            if core:
                bits.append("核心 " + "+".join(core))
            items = [n for n in f.get("items") or [] if n]
            if items:
                bits.append("出装 " + "、".join(items))
            starter = _fmt_qty([n for n in f.get("starter") or [] if n])
            if starter:
                bits.append("出门 " + starter)
            if f.get("skill_order"):
                bits.append("加点 " + str(f["skill_order"]))
            aug = f.get("augments") or {}
            aug_bits = []
            for label, key in (("棱彩", "prismatic"), ("金色", "gold"),
                               ("白银", "silver")):
                names = [n for n in aug.get(key) or []][:4]
                if names:
                    aug_bits.append(f"{label}:" + "、".join(names))
            if aug_bits:
                bits.append("常配海克斯 " + "/".join(aug_bits))
            lines.append(head + "：" + "；".join(bits))
    plays = [p for p in facts.get("special_plays") or [] if isinstance(p, dict)]
    if plays:
        lines.append("特殊玩法（站方人工维护，以必备海克斯为核心）：")
        for p in plays[:4]:
            bits = []
            req = [n for n in p.get("required_augments") or [] if n]
            if req:
                bits.append("必备 " + "、".join(req))
            prio = [n for n in p.get("priority_augments") or [] if n]
            if prio:
                bits.append("优先 " + "、".join(prio))
            rec = [n for n in p.get("recommended_items") or [] if n]
            if rec:
                bits.append("出装 " + "、".join(rec))
            summary = str(p.get("summary") or "").strip()
            if summary:
                bits.append("要点 " + summary[:80])
            lines.append(f"- {p.get('name') or ''}：" + "；".join(bits))
    return "\n".join(lines)


def _fmt_builds(kb, hero: str) -> str:
    # 海斗为主英雄（海斗为主案 20261207）渲染《海斗出装事实》块；其余
    # 英雄保持 OP.GG 渲染逐字节不变（含无数据兜底句）。
    if _haidou_facts_of(kb, hero):
        return _fmt_haidou(kb, hero)
    b = kb.build_for(hero)
    if not b:
        return "（该英雄暂无 OP.GG builds 数据，请基于你的知识谨慎给出）"
    lines = [f"版本 {b.get('patch')}（抓取 {b.get('fetched_at')}）："]
    if b.get("core_builds"):
        lines.append("高频核心出装方案：" +
                     "；".join("+".join(c) for c in b["core_builds"][:4]))
    if b.get("starter_items"):
        lines.append("出门装：" + "；".join("+".join(c) for c in b["starter_items"][:2]))
    if b.get("boots"):
        lines.append("鞋子：" + "/".join(c[0] for c in b["boots"][:2] if c))
    sa = kb.skill_advice(hero)
    if sa["priority"]:
        lines.append(f"加点：{sa['priority']}")
    return "\n".join(lines)


def _augment_entries(kb, hero: str, n: int = 20):
    """候选名单渲染条目迭代（套路接入案 20261130 拆出，供两处共用）。

    返回 (parts, official_seen)：parts 为逐条渲染文本列表（None=该英雄
    无先验数据，由调用方落「暂无数据」文案）；official_seen 标记本次
    渲染是否出现过「官方描述」条目——候选名单标题的补充说明只在它为
    真时追加，保证无套路缓存时 prompt 与接入前逐字节一致。
    """
    top = kb.top_augments(hero, n)
    if not top:
        return None, False
    infos = kb.hero_augments.get(hero, {})
    parts = []
    official_seen = False
    for name in top:
        if name not in infos:
            continue
        tag = kb.augment_tag_info(name) or {}
        bits = [infos[name]["tier"], f"bias={tag.get('path_bias') or 'none'}"]
        tags = tag.get("tags") or []
        if tags:
            bits.append("tags:" + "/".join(tags))
        if tag.get("is_upgrade"):
            bits.append("升级型")
        # 描述来源标注（T2 官方描述回退）：OCR 卡面原文仍渲染「原文:」
        # （真机事实优先级不变）；仅 OCR 库缺席时回落套路源官方目录
        # 文本，渲染「官方描述:」并标记标题需追加说明。
        desc, src = kb.augment_desc_with_source(name)
        desc = (desc or "").strip()
        if desc:
            bits.append(("原文:" if src == "ocr" else "官方描述:") + desc[:60])
            if src != "ocr":
                official_seen = True
        parts.append(f"{name}（{'，'.join(bits)}）")
    return parts, official_seen


def _fmt_augments(kb, hero: str, n: int = 20) -> str:
    """先验 top20 逐条带 KB 语义标签（bias/tags/升级型）。

    海克斯大乱斗是新模式，基座模型对很多海克斯名零先验——只给"名(档位)"
    等于考幻觉；augments.json 的翻译事实喂进来，亲和评级才有依据。
    20261013 描述自举贯通：augment_descs 的卡面 OCR 原文一并直出——
    标签是离线压缩结论（可能过时/误标，实锤 大法师 被标 ap/法穿/爆发
    而原文是技能花费返还），带原文的条目以原文为准，与 System1 评级
    prompt 同口径。截 60 字防 prompt 膨胀（top20 × 60 ≈ 1.2k 上限）。
    渲染细节在 _augment_entries（generate 标题联动共用同一次迭代）。
    """
    parts, _ = _augment_entries(kb, hero, n)
    if parts is None:
        return "（该英雄暂无海克斯先验数据）"
    return "；".join(parts) or "（无）"


def _fmt_teams(ally: list, enemy: list) -> str:
    return f"我方阵容：{'、'.join(ally) or '未知'}\n敌方阵容：{'、'.join(enemy) or '未知'}"


def _fmt_enemy_comp(kb, enemy: list) -> str:
    """敌方构成一行（champ_damage_profile 现成画像，数据直出）。

    每敌喂 damage + Role 标签原文（如 Tank/Support/Mage），治疗系、
    坦克、刺客威胁的识别与针对方向全部交给模型判断——代码侧不写
    任何语义表（泰坦案口径推广：数据出事实，模型出判断）。
    """
    bits = []
    for name in enemy or []:
        info = kb.champ_profile.get(name, {})
        dmg = info.get("damage")
        tags = info.get("tags") or []
        if not dmg and not tags:
            continue
        role = "/".join(tags) if tags else "?"
        bits.append(f"{name}({dmg or '?'},{role})")
    return "敌方构成：" + "；".join(bits) if bits else ""


def _fmt_enemy_facts(enemy_facts: dict, enemy: list) -> str:
    """敌方实战事实段（N5 敌方画像模型化 20261019，Live 快照直出）。

    每敌一行「名 [Lvn] [KDA k/d/a] [装备:a、b]」原文拼接，仅在派发时刻
    有快照回流时非空（中途启动/改锚重派——system2 一局一发，重派正是
    唯一能把局内实证带进 ctx 的时机）；选人期预生成与常规开局派发彼时
    敌方尚无出装/KDA 可言，空串不占位（名单与画像已由 _fmt_teams/
    _fmt_enemy_comp 覆盖，不重复）。原文直出不预消化：莫雷洛=重伤、
    沙漏=海克斯之类结论一律模型自己下（无"装备=含义"名单）。
    防御式取值：快照字段脏值/缺键归零省略，绝不炸生成线程。
    """
    if not isinstance(enemy_facts, dict):
        return ""
    rows = []
    for name in (enemy or [])[:5]:
        fact = enemy_facts.get(name)
        if not isinstance(fact, dict):
            continue
        try:
            lv = int(fact.get("level") or 0)
            k, d, a = (int(x) for x in (fact.get("kda") or (0, 0, 0)))
        except (TypeError, ValueError):
            lv, k, d, a = 0, 0, 0, 0
        items = [str(n) for n in (fact.get("items") or []) if n]
        if not (lv or k or d or a or items):
            continue
        bits = [name]
        if lv:
            bits.append(f"Lv{lv}")
        if k or d or a:
            bits.append(f"KDA {k}/{d}/{a}")
        if items:
            bits.append("装备:" + "、".join(items))
        rows.append(" ".join(bits))
    if not rows:
        return ""
    return ("敌方快照（Live 直出；出装组合/等级/KDA 暗示什么威胁、可能拿了"
            "什么海克斯，由你判断）：" + "；".join(rows))


def _fmt_strategies(sts: list, notes: list) -> str:
    """《套路参考》块（套路接入案 20261130，第三方人工套路数据直出）。

    渲染边界（用户拍板）：
    - 只渲染海克斯名（装载端已过 kb 白名单）与人工撰写的自由文本
      （组名/海克斯说明/提示/玩法说明/联动点评）——套路数据本就不存
      装备名，也不得在此补任何装备；不引入胜率/排名数字（数据层没存，
      保持没有）；summoner_spells/skill_order 不渲染（出装与加点仍锚
      《出装事实》，铁律 6）。
    - 上限：套路 8 套、点评 12 条；组名「必选」全列，其余组最多 8 名；
      自由文本分段截断，防 prompt 膨胀。
    - 两者皆空返回空串：无缓存用户的 prompt 不追加任何字节（与接入前
      逐字节一致）。形状异常由调用方 try 兜（与 _fmt_* 同口径）。
    """
    if not sts and not notes:
        return ""
    lines = ["《套路参考》（第三方攻略的人工撰写套路，仅供参考：只用于"
             "海克斯亲和的排序与 note、流派命名与适配理由；出装核心三件"
             "仍以《出装事实》为准）"]
    for st in (sts or [])[:8]:
        rating = str(st.get("rating") or "").strip()
        head = (f"- {st.get('name') or ''}"
                f"（{'评级' + rating if rating else '未评级'}）")
        segs = []
        for g in st.get("augment_groups") or []:
            names = list(g.get("augments") or [])
            if (g.get("title") or "") != "必选" and len(names) > 8:
                names = names[:8] + ["…"]
            if names:
                segs.append(f"{g.get('title') or ''}：{'、'.join(names)}")
        if st.get("augment_note"):
            segs.append("海克斯说明：" + str(st["augment_note"])[:50])
        if st.get("tips"):
            segs.append("提示：" + str(st["tips"])[:60])
        if st.get("notes"):
            segs.append("玩法：" + "／".join(
                str(n) for n in st["notes"])[:80])
        lines.append(head + ("　" + "｜".join(segs) if segs else ""))
    if notes:
        bits = []
        for ent in notes[:12]:
            rating = str(ent.get("rating") or "").strip()
            bits.append(f"{ent.get('name') or ''}"
                        f"({rating or '未评级'})："
                        f"{str(ent.get('remark') or '')[:50]}")
        lines.append("海克斯联动点评：" + "；".join(bits))
    return "\n".join(lines)


def _load_strat_ctx(hero: str, kb):
    """构造点装载套路上下文（策略同 generate 循环外装载）：kb=None（旧
    mock、各测试直接构造 ctx 处）→ 双空列表；形状异常按空降级——套路是
    纯可选上下文，绝不许它把 AI 主链或降级路径炸穿（降级路径构造点在
    generate 的重试 try 之外，必须自兜）。正常路径缺缓存本就返回空列表。
    """
    if kb is None:
        return [], []
    try:
        return (list(strat.for_hero(hero, kb)),
                list(strat.hero_augment_notes(hero, kb)))
    except (AttributeError, TypeError, ValueError):
        return [], []


class ChampionContext:
    """System2 产物（内存缓存，整局有效；schema 已校验、名字已过 B 层）"""

    def __init__(self, data: dict, hero: str, source: str = "ai",
                 meta: dict = None, kb=None):
        self.raw = data
        self.hero = hero
        self.source = source          # ai / rule（降级）
        self.meta = meta or {}
        # 开局定调（提示语优化案 20261013）：<=40 字一句话，KIND_CTX 就绪
        # 时由 GameSession 推进军师列表常驻展示；缺失容忍为空（旧 mock/旧
        # 模型输出不带此字段不炸）
        self.briefing = str(data.get("briefing") or "").strip()
        self.augment_affinity = data.get("augment_affinity", [])
        self.opening_items = data.get("opening_items", [])
        self.builds = data.get("builds", [])          # 出装方案列表（流派制）
        self.skill_order = data.get("skill_order", "")
        self.augment_item_links = data.get("augment_item_links", [])
        # 套路上下文透传（套路接入案 20261130）：AI 路径与规则降级路径
        # 在 generate() 两个构造点传同一 kb 实参，在此装载——天然同源同
        # 参，「AI 精修」与「AI 失败降级」看到同一份套路事实（冒烟
        # test_strategies_system2_context 咬住）。kb=None 或缺缓存或形状
        # 异常（_load_strat_ctx 内兜）→ 两个空列表，消费方按空跳过。
        # 只作模型上下文（数据直出），不参与任何推荐决策的事实锚。
        self.strategies, self.augment_notes = _load_strat_ctx(hero, kb)

    # ── 查询接口（System1 / GameSession 消费） ────────────────────

    def affinity_rank(self, name: str) -> int:
        """海克斯在亲和表中位次（1 起；榜外返回大数）"""
        for i, a in enumerate(self.augment_affinity):
            if a.get("name") == name:
                return i + 1
        return 999

    def augment_bias(self, name: str) -> str:
        for a in self.augment_affinity:
            if a.get("name") == name:
                return a.get("bias") or "none"
        return "none"

    def opening_for(self, first_augment: str = None) -> list:
        """出门装 3 组（联动优先置顶）"""
        combos = []
        if first_augment:
            for link in self.augment_item_links:
                if link.get("augment") == first_augment:
                    for grp in self.opening_items:
                        text = "".join(grp.get("combo", [])) + grp.get("when", "")
                        # "心之刚"不在 kb.augment_names 名单内，永不可能成为
                        # 合法首个海克斯，关键词只留通用"联动"与实际海克斯名
                        if any(k in text for k in ("联动", first_augment)):
                            combos.insert(0, grp)
                            break
        out = list(combos)
        for grp in self.opening_items:
            if grp not in out:
                out.append(grp)
        return out[:3]

    def pool_for(self, path: str) -> list:
        """path 匹配方案 items 并集（第一匹配方案序优先，其余方案独有件
        按序追加）——规则底线 build_sequence 的主池数据源。无匹配 → []。"""
        path = (path or "").lower()
        out, seen = [], set()
        for b in self.builds:
            if (b.get("path") or "").lower() != path:
                continue
            for n in (b.get("items") or []):
                if n not in seen:
                    seen.add(n)
                    out.append(n)
        return out

    def all_pools(self) -> list:
        """全方案 items 并集（跨方案权衡白名单的数据源）"""
        out, seen = [], set()
        for b in self.builds:
            for n in (b.get("items") or []):
                if n not in seen:
                    seen.add(n)
                    out.append(n)
        return out

    def skill_order_text(self) -> str:
        """加点一行（顶层单值）"""
        return self.skill_order or ""


# ── 校验（防幻觉：名字必须过 B 层） ──────────────────────────────────

def _vote_path(names, kb):
    """装备序列按 item_path_bias 计票定路线，取首个最大值；无 bias → None。

    插入序 dict 计票：平票取 names 里先出现的那种 bias（海斗为主案
    20261207 抽取——原 validate_and_clean 锚池与 rule_context 海斗分支
    各写一份且口径相左：预置 {"ap","ad","tank"} dict 平票恒取 ap，海斗
    369 组核心里 6 组两边结论不同（规则版方案挂错 path、回灌时被锚门
    丢弃），同源同参破口；统一共用本函数，两处同一份事实同一套判定。"""
    votes = {}
    for n in names:
        bias = kb.item_path_bias(n)
        if bias:
            votes[bias] = votes.get(bias, 0) + 1
    return max(votes, key=votes.get) if votes else None


def validate_and_clean(data: dict, kb, hero: str) -> dict:
    """schema 校验 + 名字过滤。关键结构不完整 → raise LLMError（上层重试/降级）"""
    if not isinstance(data, dict):
        raise LLMError("Context 不是 JSON 对象")

    affinity = []
    for a in (data.get("augment_affinity") or [])[:20]:
        name = (a or {}).get("name") or ""
        if kb.valid_augment(name):
            affinity.append({"name": name,
                             "bias": (a.get("bias") or "none")[:4],
                             "note": str(a.get("note") or "")[:24]})
    if len(affinity) < 8:
        raise LLMError(f"海克斯亲和有效项不足（{len(affinity)}/8）")

    openings = []
    for grp in (data.get("opening_items") or [])[:4]:
        combo = [n for n in ((grp or {}).get("combo") or [])
                 if kb.valid_item(n)]
        if combo and len(openings) < 3:
            openings.append({"combo": combo,
                             "when": str((grp or {}).get("when") or "标准")[:12]})
    if len(openings) < 2:
        raise LLMError(f"出门装有效组不足（{len(openings)}/2）")

    builds = []
    seen_keys = set()
    # 前三件锚出装事实门（狂厄蔷薇案 2026-10-23）：原则4"方案核心三件
    # 以版本统计为准"是事实边界，不是判断——本局模型给 Briar 把 兰顿之兆
    # 塞进 AD 方案第 2 件（OP.GG 五套组合零兰顿），防幻觉校验只查名字
    # 真伪拦不住（全是真名）。门只对"锚定路径"生效：该英雄版本组合
    # 按 bias 投票出的路径（与 rule_context 同法），其上方案前三件必须
    # 全在对应组合并集，越界整条丢弃，全弃 → LLMError → rule_context
    # 兜底。模型自创的备选流派线（AD 英雄的 AP 线等，版本数据本就没有）
    # 不设门——那是原则2"局内留切换空间"的判断空间，杀了它 AD 英雄
    # 海克斯偏 AP 时就无池可切（测试两方案切池回归实锤过）。库无
    # 出装数据的英雄同样不设门。
    # 20261207 海斗为主案：锚池数据源随 build_for 切换——海斗为主英雄
    # 的锚池即海斗流派核心三件（build_for 已被海斗事实覆盖，同源同参）；
    # 并额外放行"前三件取自同一套特殊玩法推荐出装"的方案——特玩是站方
    # 人工维护的整套出装，与流派核心同属出装事实，故判定改为「不在路线
    # 锚池 且 也不属于任何一套特殊玩法」才丢弃。
    anchor_paths = {}
    for combo in (kb.build_for(hero) or {}).get("core_builds") or []:
        path = _vote_path(combo, kb)
        if path:
            anchor_paths.setdefault(path, set()).update(
                n for n in combo if kb.valid_item(n))
    sp_recs = []
    hd_facts = _haidou_facts_of(kb, hero)
    if hd_facts:
        for p in hd_facts.get("special_plays") or []:
            rec = [n for n in (p.get("recommended_items") or [])
                   if isinstance(n, str) and kb.valid_item(n)]
            if len(rec) >= 3:
                sp_recs.append(rec)
    for b in (data.get("builds") or [])[:4]:
        if not isinstance(b, dict):
            continue
        path = str(b.get("path") or "").lower()
        if path not in ("ap", "ad", "tank"):
            continue
        items = []
        for n in (b.get("items") or []):
            if (isinstance(n, str) and kb.valid_item(n) and n not in items
                    and not _is_fullstat_item(kb, n)):
                items.append(n)
        if len(items) < 3:
            continue  # 流派方案至少要成线（核心+后续），碎件组不收
        anchor_pool = anchor_paths.get(path)
        if anchor_pool and not all(n in anchor_pool for n in items[:3]):
            # 海斗为主案 20261207：路线锚池越界，但前三件取自同一套特殊
            # 玩法的推荐出装 → 仍是锚定出装事实，放行
            if not any(all(n in rec for n in items[:3]) for rec in sp_recs):
                continue  # 锚定路径的核心三件必须锚出装事实：越界方案整条丢弃
        key = (path, tuple(items))
        if key in seen_keys:
            continue
        seen_keys.add(key)
        builds.append({"name": str(b.get("name") or "")[:8] or "流派",
                       "path": path, "items": items[:8],
                       "note": str(b.get("note") or "")[:24]})
    if not builds:
        raise LLMError("builds 无有效方案（真名/成线/前三件未锚出装事实）")
    skill_order = str(data.get("skill_order") or "")[:16]

    links = []
    for l in (data.get("augment_item_links") or [])[:6]:
        aug = (l or {}).get("augment") or ""
        if kb.valid_augment(aug):
            links.append({"augment": aug,
                          "shift": str((l or {}).get("shift") or "")[:24],
                          "reason": str((l or {}).get("reason") or "")[:28]})

    # component_rules 已从 schema 移除：全项目零消费（小件持有决策由规则层
    # component_advice/saving_advice 承担），每局白烧 ~150 输出 token。
    # briefing 开局定调：超长截断 40 字（防大模型啰嗦把 overlay 军师行撑爆），
    # 缺失容忍为空串——它是增强展示不是结构骨架，不参与"结构不完整→重试"判定。
    briefing = str(data.get("briefing") or "").strip()[:40]
    return {"briefing": briefing,
            "augment_affinity": affinity, "opening_items": openings,
            "builds": builds, "skill_order": skill_order,
            "augment_item_links": links}


# ── 规则版 Context（离线兜底，全部确定性） ───────────────────────────

def rule_context(kb, hero: str, rules=None, ally: list = None,
                 enemy: list = None) -> dict:
    top = kb.top_augments(hero, 16)
    affinity = [{"name": n, "bias": (kb.augment_tag_info(n).get("path_bias") or "none"),
                 "note": "先验榜第" + str(i + 1)}
                for i, n in enumerate(top)]
    # 海斗为主分支（海斗为主案 20261207）：出门装 when 标流派名、方案按
    # 样本量取前 4 套流派、联动先放特玩必备海克斯——与 prompt 的《海斗
    # 出装事实》同一份 facts（同源同参）；非海斗英雄走 OP.GG 原分支，
    # 输出逐字节不变。
    hd_facts = _haidou_facts_of(kb, hero)
    if hd_facts:
        sources = hd_facts.get("starter_sources") or []
        openings = []
        seen_combos = set()
        for i, c in enumerate(kb.starter_combos(hero)[:3]):
            key = tuple(c)
            if key in seen_combos:
                continue
            seen_combos.add(key)
            src = str(sources[i]) if i < len(sources) else ""
            openings.append({"combo": list(c),
                             "when": src[:12] or f"海斗主流{i + 1}"})
        # 多流派同一套出门在海斗数据里很常见（真实缓存 34/139 英雄去重后
        # 仅 1 组）——出门装有效组校验要求 ≥2 组（schema 恰好 3 组），
        # 这里按序用通用兜底补足到 2 组（combo 已出现过的跳过，when 沿用
        # 通用标签）；零组走下方既有 3 组兜底不变。T3 CR 修复案 20261207。
        if openings and len(openings) < 2:
            for c, w in ((["多兰之刃"], "标准"), (["多兰之戒"], "AP"),
                         (["红水晶"], "防守")):
                if len(openings) >= 2:
                    break
                if tuple(c) not in seen_combos:
                    seen_combos.add(tuple(c))
                    openings.append({"combo": list(c), "when": w})
    else:
        openings = [{"combo": list(c), "when": f"OP.GG 高频{i + 1}"}
                    for i, c in enumerate(kb.starter_combos(hero)[:3])]
    if not openings:
        openings = [{"combo": ["多兰之刃"], "when": "标准"},
                    {"combo": ["多兰之戒"], "when": "AP"},
                    {"combo": ["红水晶"], "when": "防守"}]
    profile = kb.champ_profile.get(hero, {})
    # 方案 path 须与 infer_current_path 的取值域（ap/ad/tank）对齐：
    # 版本组合（海斗流派核心 / OP.GG core_builds）每组按组内件 bias
    # 投票定 path（坦克英雄 damage=ap 的组合组内坦件占多 → 投 tank，
    # 降级局 current_path=tank 时 pool_for(tank) 仍能查到）；同票/零票
    # 回落英雄画像。
    fallback = ("tank" if profile.get("is_tank")
                else (profile.get("damage") or "ad"))
    builds = []
    if hd_facts:
        for f in hd_facts.get("flows") or []:
            if not isinstance(f, dict):
                continue
            items = [n for n in (f.get("items") or []) if kb.valid_item(n)]
            core = [n for n in (f.get("core") or []) if kb.valid_item(n)]
            for n in core:          # 完整出装不足 3 件时用流派核心补齐
                if len(items) >= 3:
                    break
                if n not in items:
                    items.append(n)
            if len(items) < 3:
                continue
            path = _vote_path(core[:3], kb) or fallback  # 与锚门同口径
            builds.append({"name": str(f.get("name") or "")[:8] or "流派",
                           "path": path, "items": items[:8],
                           "note": ("海斗流派·站方估算" if f.get("estimated")
                                    else "海斗流派")})
            if len(builds) >= 4:    # 按样本量降序取前 4 套流派
                break
    else:
        b = kb.build_for(hero)
        for i, combo in enumerate((b.get("core_builds") if b else []) or []):
            items = [n for n in combo if kb.valid_item(n)]
            if len(items) < 3:
                continue
            votes = {"ap": 0, "ad": 0, "tank": 0}
            for n in items:
                bias = kb.item_path_bias(n)
                if bias:
                    votes[bias] += 1
            path = (max(votes, key=votes.get)
                    if any(votes.values()) else fallback)
            builds.append({"name": f"OP.GG高频{i + 1}", "path": path,
                           "items": items[:8], "note": "OP.GG 高频组合"})
            if len(builds) >= 3:
                break
    if not builds:
        main_items = kb.core_item_pool(hero)[:8]
        if main_items:
            builds.append({"name": "主线", "path": fallback,
                           "items": main_items, "note": "OP.GG 主线"})
    # 联动不硬编码海克斯名（曾写死"心之刚"，不在 kb.augment_names 229 名单
    # 内——AI 路径有 validate_and_clean 过滤、规则降级路径没有，恰在最需要
    # 兜底时产出无效名）。改取知识层 augments.json 的 opening_shift 事实，
    # 名字过 kb.valid_augment、装备过 kb.valid_item（与 AI 路径同口径），
    # 英雄先验榜内的排前面提相关性，至多 5 条（与 schema 0~5 一致）。
    # 海斗为主案 20261207：特殊玩法的第一个必备海克斯置顶（shift 直接给
    # 推荐出装前 3 件，数据直出），同一海克斯不重复，其余沿用 opening_shift
    # 补足到 5 条。
    links = []
    seen_aug = set()
    if hd_facts:
        for p in hd_facts.get("special_plays") or []:
            req = [n for n in (p.get("required_augments") or [])
                   if isinstance(n, str) and kb.valid_augment(n)]
            rec = [n for n in (p.get("recommended_items") or [])
                   if isinstance(n, str) and kb.valid_item(n)]
            if not req or not rec or req[0] in seen_aug:
                continue
            seen_aug.add(req[0])
            links.append({"augment": req[0],
                          "shift": ("出装→" + "、".join(rec[:3]))[:24],
                          "reason": (str(p.get("name") or "") + "核心")[:28]})
            if len(links) >= 5:
                break
    ranked = list(top) + [n for n in kb.augment_tags if n not in top]
    for name in ranked:
        if name in seen_aug:
            continue
        info = kb.augment_tag_info(name) or {}
        shift = str(info.get("opening_shift") or "").strip()
        if not (shift and kb.valid_augment(name) and kb.valid_item(shift)):
            continue
        seen_aug.add(name)
        links.append({"augment": name,
                      "shift": f"出门装→{shift}"[:24],
                      "reason": str(info.get("opening_shift_reason") or "")[:28]})
        if len(links) >= 5:
            break
    return {"briefing": _rule_briefing(kb, rules, hero, ally, enemy),
            "augment_affinity": affinity, "opening_items": openings,
            "builds": builds, "skill_order": kb.skill_advice(hero)["priority"],
            "augment_item_links": links}


def _rule_briefing(kb, rules, hero: str, ally: list, enemy: list) -> str:
    """降级版开局定调：威胁画像 / 阵容缺口两条现成事实句拼接（<=40 字）。

    只组事实不组结论（数据直出口径，同 _fmt_enemy_comp）：敌方构成取
    threat_profile.summary()（法伤×N | 坦克×N | 治疗:…），我方缺口取
    ally_gap().summary()（缺前排/缺AP…）。名单不全（<5 人/空名单）时
    相应侧落"暂无数据"，按空跳过不编造；两者都缺 → 空串（KIND_CTX
    消费侧对空 briefing 不推送）。
    """
    if rules is None:
        return ""
    ally5 = list(dict.fromkeys(
        [c for c in (ally or []) if c] + ([hero] if hero else [])))
    enemy5 = [c for c in (enemy or []) if c]
    if not ally5 and not enemy5:
        return ""
    bits = []
    if enemy5:
        ts = rules.threat_profile(enemy5).summary()
        if ts and ts != "暂无数据":
            bits.append("敌方" + ts)
    if len(ally5) >= 5:
        gs = rules.ally_gap(ally5, hero).summary()
        if gs and gs != "暂无数据":
            bits.append("我方" + gs)
    return "；".join(bits)[:40]


# ── 生成入口 ─────────────────────────────────────────────────────────

def generate(kb, rules, client, hero: str, ally: list, enemy: list,
             data_version: str = "", enemy_facts: dict = None) -> ChampionContext:
    """System2 一次调用生成 ChampionContext；失败重试 1 次；再失败降级规则版。

    重试时附上次校验失败原因（原样重发等于再掷一次同样的骰子）。
    enemy_facts: 敌方实战事实 {英雄名: {"level","kda","items"}}（N5
    20261019，本帧 Live 快照直出，仅改锚/中途启动重派时非空）——原样
    并入 prompt，不新增调用。
    返回的 ChampionContext.source 标明 'ai' 或 'rule'（UI 据此显示模式）。
    """
    last_err = None
    # 套路上下文装载（套路接入案 20261130）：循环外取一次，两轮重试共享
    # 同一份事实（重试不该翻新数据；ChampionContext 构造点经
    # _load_strat_ctx 亦同源）。渲染同包 try 与 _fmt_* 同口径——加载器
    # 只静默兜「缺文件/坏 JSON」，脏形状（strategies 给成字符串等）仍可能
    # 抛 AttributeError/TypeError，绝不能炸出 engine.gen 后台线程。套路块
    # 是纯可选上下文：装载/渲染异常按空降级（只损失参考块），AI 主链照常。
    sts, notes = _load_strat_ctx(hero, kb)
    try:
        strat_block = _fmt_strategies(sts, notes)
    except (AttributeError, TypeError, ValueError):
        strat_block = ""
    # 海斗为主英雄的出装事实（海斗为主案 20261207）：循环外取一次，两轮
    # 重试共享同一份事实（与降级路径 rule_context 的 _haidou_facts_of
    # 同源同参）；非海斗英雄为 None，user prompt 与接入前逐字节一致。
    hd_facts = _haidou_facts_of(kb, hero)
    for attempt in range(2):  # 失败重试 1 次
        try:
            # prompt 组装（_fmt_* 读 KB 数据）同在 try 内：知识库数据形状
            # 变动抛 AttributeError/TypeError 时同样必须走重试/降级——否则
            # 异常直接炸出 engine.gen 后台线程，cache.set 永不执行，
            # pending 永久挂起、本局后续所有精修静默跳过。
            comp = _fmt_enemy_comp(kb, enemy)
            head = f"英雄：{hero}\n{_fmt_teams(ally, enemy)}"
            if comp:
                head += f"\n{comp}"
            facts = _fmt_enemy_facts(enemy_facts, enemy)
            if facts:
                head += f"\n{facts}"
            # 候选名单标题的官方描述补充说明（套路接入案 20261130）只在
            # 本次渲染真出现过「官方描述」条目时追加——无套路缓存时标题
            # 与接入前逐字节一致（user prompt 不变）。
            aug_parts, aug_official = _augment_entries(kb, hero)
            aug_body = ("（该英雄暂无海克斯先验数据）" if aug_parts is None
                        else ("；".join(aug_parts) or "（无）"))
            cand_title = ("《海克斯候选名单》（该英雄先验 top20；含档位与"
                          "语义标签：bias=路线倾向，tags=玩法标签，"
                          "升级型=升级已购装备；带「原文」的是卡面 OCR 直出"
                          "事实，与标签冲突时以原文为准")
            if aug_official:
                cand_title += "；带「官方描述」的是官方目录文本，同样以描述为准"
            cand_title += "）"
            blocks = [
                head,
                # 出装事实块按来源切换（海斗为主案 20261207）：海斗为主
                # 用《海斗出装事实》，其余保持《OP.GG 数据》原文。
                (f"《海斗出装事实》\n{_fmt_haidou(kb, hero)}" if hd_facts
                 else f"《OP.GG 数据》\n{_fmt_builds(kb, hero)}"),
                cand_title + "\n" + aug_body,
            ]
            # 《套路参考》块（铁律 6 约束其用法）：空串时不入 blocks——
            # 无缓存用户 prompt 与接入前逐字节一致，不追加任何字节。
            if strat_block:
                blocks.append(strat_block)
            if hd_facts:
                blocks.append(f"数据版本：海斗 {hd_facts.get('patch') or ''}"
                              f"（数据日期 {hd_facts.get('fetched_at') or ''}）")
            else:
                blocks.append(f"数据版本：{data_version or kb.dd_version}")
            blocks.append("请输出 ChampionContext JSON。")
            user = "\n\n".join(blocks)
            if attempt and last_err is not None:
                user += (f"\n\n注意：上一次输出未通过校验（{last_err}）。"
                         "请严格按 schema 输出，名字必须逐字取自名单。")
            # 铁律 7（出装↔海克斯联动）仅海斗为主英雄拼接——OP.GG 英雄的
            # system prompt 不含铁律 7（与接入前的差异仅铁律 1/2/6 措辞）。
            system = (SYSTEM_PROMPT + "\n" + HAIDOU_LINK_RULE
                      if hd_facts else SYSTEM_PROMPT)
            text, meta = client.chat(system, user, max_tokens=2000,
                                     purpose="ctx")
            data = validate_and_clean(parse_json(text), kb, hero)
            return ChampionContext(data, hero, source="ai", meta=meta, kb=kb)
        except (LLMError, AttributeError, TypeError) as e:
            # LLMError=质量链契约异常（client.chat 已把网络/SDK 失败收敛为其，
            # parse_json/validate_and_clean 亦只 raise 它）；AttributeError/
            # TypeError=模型输出形状跑偏（如 bias 给数字、affinity 给字符串）
            # 时 validate_and_clean 的取值路径会抛，同样必须走重试/降级——
            # engine.gen 后台线程无兜底 except，漏掉即静默挂起 pending。
            last_err = e
    print(f"[WARN] System2 降级规则版 Context: {last_err}")
    return ChampionContext(rule_context(kb, hero, rules, ally=ally, enemy=enemy),
                           hero, source="rule",
                           meta={"error": str(last_err)[:120]}, kb=kb)


class ContextCache:
    """整局缓存：按 (hero, ally, enemy) 阵容键控，线程安全（System2 在后台线程生成）。

    选人期预生成（engine.prepare_game）→ 开局同键命中复用（零新增 LLM 调用）；
    骰子换人/阵容变化 → 键失配即视为无效（开局照旧重派，绝不复用错阵容的
    方案池）。不带键的 get()/pending 为兼容口径：只看"当前缓存"本身，键
    匹配判断由 engine 侧经 ready_for/pending_for 完成。"""

    def __init__(self):
        self._lock = threading.Lock()
        self._ctx = None
        self._key = None             # _ctx 对应的阵容键
        self._pending = False
        self._pending_key = None     # 在途生成对应的阵容键

    @staticmethod
    def make_key(hero: str, ally: list, enemy: list) -> tuple:
        """阵容键：英雄 + 己方名单（剔除英雄并排序去重）+ 敌方名单（排序去重）。

        己方剔除英雄本人：同一局的三个派发点 ally 口径不一（LCU 选人/
        GameFlow 含我、Live 快照兜底不含我），归一后同局必同键；排序去重
        防名单顺序抖动造成假性失配（失配的代价只是开局重派一次，不会
        复用错阵容的上下文，宁失配勿错配）。"""
        hero = str(hero or "")
        mates = tuple(sorted({str(a) for a in (ally or []) if a} - {hero}))
        foes = tuple(sorted({str(e) for e in (enemy or []) if e}))
        return (hero, mates, foes)

    def set(self, ctx: ChampionContext, key: tuple = None):
        with self._lock:
            self._ctx = ctx
            self._key = key
            self._pending = False
            self._pending_key = None

    def get(self, key: tuple = None) -> ChampionContext | None:
        """取当前上下文；给定 key 时键失配返回 None（防跨局/跨阵容串用）"""
        with self._lock:
            if key is not None and self._key != key:
                return None
            return self._ctx

    def ready_for(self, key: tuple) -> bool:
        """键匹配且已生成完毕（开局复用的判据）"""
        with self._lock:
            return (self._ctx is not None and self._key == key
                    and not self._pending)

    def pending_for(self, key: tuple) -> bool:
        """键匹配的生成在途（开局等待其落位、不重复派发的判据）"""
        with self._lock:
            return self._pending and self._pending_key == key

    @property
    def pending(self) -> bool:
        with self._lock:
            return self._pending

    def invalidate(self):
        with self._lock:
            self._ctx = None
            self._key = None

    def start_pending(self, key: tuple = None):
        with self._lock:
            self._ctx = None
            self._key = None
            self._pending = True
            self._pending_key = key

    def fail(self):
        """生成失败落位：清 pending（ctx_source 从"生成中"转"生成失败"）。

        看门狗消费（engine._ctx_ready）：System2 长时间不返回时放行——
        否则浮窗永久"AI 生成中…"且用户无从判断（2026-09-30 牛头案：
        qwen3 思考挂死 12 分钟，ctx_source 全局卡"生成中"）。"""
        with self._lock:
            self._ctx = None
            self._key = None
            self._pending = False
            self._pending_key = None
