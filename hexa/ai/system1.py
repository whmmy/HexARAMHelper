"""System 1：局内快照建议器（计划 §2，每局 8~11 次，flash 档）

职责边界：层 0 已构造候选池、已定 current_path；System 1 只做
「候选内排序 + 结合语境写理由」，不允许引入候选外的装备名
（输出过 B 层校验，幻觉条目直接丢弃；有效项 <2 降级规则排序）。
满六神装时层 0 给的是替换候选对（SwapCandidate），本模块自动切到
替换 prompt：在候选对内选优，picks.name 填买件名（与下一件协议同构，
引擎层无需感知替换类型）。

军师上下文（v4.5）：GameSession 把规则层军师提示（阵容缺口/顺逆风/
攒钱决策等）写入模块态（set_coach_context），suggest_next/swap 组装
prompt 时带上，供模型参考；模型可在输出 JSON 里给可选字段 coach
（≤30字）精修军师文案，GameSession 消费（last_coach）后覆盖规则版。
"""
import threading

from hexa.ai.client import LLMError, parse_json
from hexa.core.rules_engine import SwapCandidate

SYSTEM_PROMPT = """你是英雄联盟海克斯大乱斗的局内快讯参谋。给你当前对局快照、\
预生成的英雄上下文（ChampionContext，含 System2 按双方阵容适配的多流派出装方案）\
和层 0 规则引擎已筛出的候选清单。\
你的任务：结合当下局面，在候选内排序/微调档位，并写精炼理由。

铁律：
1. 装备名/海克斯名只能用输入清单里的原名，一个字都不能改；\
清单外的名字仅当任务明确允许"开放提名"时可用（且必须同为真实\
装备原名），否则不得引入。
2. 理由 <=22 字，结合敌方阵容/威胁/已选海克斯/身上小件，说人话。
3. 只输出 JSON，不输出任何其他文字；具体字段以任务末尾给出的《输出格式》为准。"""

# 三选任务（opening/next/swap）共用的输出协议。原写在 SYSTEM_PROMPT 里，
# 但 rank_augments 任务要求输出 grades 数组——全局写死 picks 格式与之一致性
# 冲突，flash 档模型可能服从 system 格式导致评级精修静默失效，故格式下放
# 到各任务 user prompt 末尾（rank_augments 自带 grades 格式）。
# 三条理由各自成立（20261019 产品评估 §3.3 牛头酋长案）：连续 5 条
# swap_items 的 ①②③ 理由一字不差（「敌方物伤成型而它零护甲，换入补
# 护甲短板」只是装备名不同）——模型没被要求区分就被三条挤出一个理由。
# 这是 prompt 层引导，不写任何"哪类装备该说什么"的名单（判断归模型）。
PICKS_FORMAT = """《输出格式》只输出 JSON：
{"picks": [{"name": "候选原名", "reason": "一句话理由"}, \
{"name": "...", "reason": "..."}, {"name": "...", "reason": "..."}], \
"coach": "≤30字军师总提示（可选）"}
picks 按推荐度降序，恰好 3 项（候选不足 3 时给实际数量）。\
每条 picks 的 reason 必须各自成立：分别说清这一件/这一对当下具体解决\
什么（针对谁/补什么/为什么是现在），不得把同一条理由原样复制到多条——\
说不出独立理由的候选降位或不选。coach 可省略；给出时结合《军师提示》\
修正规则层判断，须 <=30 字。"""

# 开放提名（钢化你心案 20261015）：任务型海克斯描述会点名具体装备
# （"需求：持有【心之钢】"），而 System2 池锚 OP.GG——16.20 数据把
# 心之钢从狼人核心线摘掉后，模型看得到点名却无件可选，整局 60 条建议
# 零次提及。选择权扩到池外 1 件：点名依据必须来自输入事实（描述原文/
# 战局实证），引擎侧再过 kb.valid_item + 地图可买性 + 杂项/已拥有守卫；
# 不写任何"海克斯→装备"映射表（判断归模型，代码只守校验边界）。
NOMINATION_RULE = """《开放提名（最多 1 件）》若已选海克斯的描述（卡面 OCR 共识\
优先，无则官方描述）\
或其他输入事实点名了某件具体装备（如任务要求"持有【X】"），而它不在候选清单里，\
picks 里可以直接给这件装备：name 用装备原名（一个字不能改），reason \
引用点名依据（哪条事实要求它）。其余 picks 仍必须来自候选清单；\
没有这样的事实时不得提名，非法提名会被系统丢弃。"""

# ── 军师上下文模块态（GameSession ↔ System1 桥接） ────────────────
# engine 层接口（next_candidates）不透传军师数据（本期未改 engine.py），
# 以模块态作桥。写入发生在 GameSession 锁内（建议生成前），读取在后台
# 线程 prompt 组装时——毫秒级窗口内的竞态最坏影响是文案略旧，可接受。
_coach_lock = threading.Lock()
_coach_lines = []   # 最近一次写入的军师提示（规则层文案）
_last_coach = ""    # 最近一次模型输出的 coach 字段（消费后由 clear_coach 清空）


def set_coach_context(lines):
    """GameSession 写入军师上下文（列表，自动截断到 4 条 ×60 字）"""
    global _coach_lines
    with _coach_lock:
        _coach_lines = [str(x).strip()[:60] for x in (lines or [])
                        if str(x).strip()][:4]


def coach_context():
    with _coach_lock:
        return list(_coach_lines)


def _set_last_coach(text):
    global _last_coach
    with _coach_lock:
        _last_coach = text


def last_coach():
    with _coach_lock:
        return _last_coach


def clear_coach():
    _set_last_coach("")


def _clean_coach(text) -> str:
    """模型 coach 字段清洗：去空白、截 30 字（任务口径 ≤30 字）"""
    return str(text or "").strip()[:30]


def _briefing_line(ctx) -> str:
    """开局定调一行（System2 预生成的 <=40 字事实/判断句；空则不占位）。

    随 ctx 免费进 prompt（不新增调用）：给局内模型一个"这局打什么"的
    锚，评级/换装微调时口径不漂。
    """
    text = (getattr(ctx, "briefing", "") or "").strip()
    return f"《本局定调》{text}" if text else ""


def _builds_line(ctx, current_path: str) -> str:
    """ChampionContext 出装方案 → 语境段（全部方案，当前路线方案置前）。

    方案 = System2 基于双方阵容预生成的完整流派出装（含情境件，是否放
    破甲/重伤等由预生成侧判断）。模型在此语境上做方案权衡：优先当前
    方案主线，敌情/海克斯指向其他方案时可跨方案取件（allowed 已含
    全方案并集，见 suggest_next 的 extra_allowed）。
    """
    builds = getattr(ctx, "builds", None) if ctx else None
    if not builds:
        return ""
    cur = (current_path or "").lower()
    ordered = sorted(builds, key=lambda b: 0 if (b.get("path") or "").lower() == cur
                     else 1)  # stable：同路线方案保持预生成序
    lines = []
    for b in ordered:
        items = "→".join(b.get("items") or [])
        if not items:
            continue
        note = b.get("note") or ""
        lines.append(f"{b.get('name') or '方案'}"
                     f"（{(b.get('path') or '?').upper()}）：{items}"
                     + (f"——{note}" if note else ""))
    if not lines:
        return ""
    return ("《本局适配出装方案（优先当前方案，敌情/已选海克斯指向"
            "其他方案时可跨方案取件）》\n" + "\n".join(lines))


def _cand_line(c) -> str:
    """候选行带价格/金币标注。System1 手里有金币却不知道单价，无法判断
    "攒钱 vs 买小件"（军师提示里恰有攒钱文案，等于让它对着提示猜）；
    afford_note 由 GameSession 建议定型后按序累计填写，AI 线程组装 prompt
    时可能尚未填上（良性竞态，缺省只少标注），价格来自规则层恒在。"""
    price = f"{c.price}G" if getattr(c, "price", 0) else ""
    afford = getattr(c, "afford_note", "") or ""
    meta = "，".join(x for x in (price, afford) if x)
    return f"- {c.name}" + (f"（{meta}）" if meta else "") + f"：{c.reason}"


def _fmt_snapshot(my_items, gold, current_path, threat_summary, augments,
                  enemy, first_augment="", coach=None, allies=None,
                  augment_descs=None, augment_tiers=None) -> str:
    # 已选阶级随行（N1 20261019）：「已选【棱彩】升级：无尽之刃」数据直出
    # ——OCR 实测/KB 先验的档位原文照摆，棱彩级收益值不值得调整路线是
    # 模型的判断；查不到阶级的名字原样列出不编造
    tiers = augment_tiers or {}

    def _aug_disp(name: str) -> str:
        t = str(tiers.get(name) or "").strip()
        return f"【{t}】{name}" if t else name

    aug_line = "、".join(_aug_disp(n) for n in (augments or [])) or "暂无"
    lines = [
        f"我英雄已选海克斯：{aug_line}",
        f"我身上装备：{'、'.join(my_items) or '无'}（金币 {gold:.0f}）",
        f"当前路线：{current_path.upper() if current_path else '未定（出门装阶段）'}",
        f"敌方阵容与威胁：{threat_summary or '未知'}",
    ]
    # 已选海克斯描述（升级：无尽之刃案 20261014）：升级型收益以持有
    # 目标件为前提，只喂名字模型无从判断"先出目标件"；来源是 OCR 共识
    # 优先、无则官方目录描述（官方描述回退案 20261130），仍是数据直出
    # 事实（两头皆无的海克斯不出现在这里，调用方按空值过滤）
    if augment_descs:
        desc_bits = [f"{n}：{augment_descs[n]}" for n in (augments or [])
                     if augment_descs.get(n)]
        if desc_bits:
            lines.append("《已选海克斯描述（卡面 OCR 共识优先，无则官方描述）》："
                         + "；".join(desc_bits))
    if enemy:
        # N5 敌方画像模型化（20261019）：行内可带 等级/KDA/实际装备/击杀我
        # （Live 快照直出）。敌方海克斯读不到，出装组合是仅存的间接情报——
        # "这套出装暗示什么威胁/可能拿了什么海克斯/对我意味着什么"由模型
        # 判断，代码只给事实（标签只提示用途，不是结论）
        lines.append("敌方实战明细（Live 快照直出：出装组合/KDA/击杀我各自"
                     "暗示什么威胁、可能拿了什么海克斯、怎么应对，由你判断）："
                     + "；".join(enemy))
    # 队友出装摘要（快照直出，含我；判断"谁在游走/谁缺装"归模型）
    if allies:
        lines.append("《队友装备摘要（快照直出）》\n" + "\n".join(allies))
    if first_augment:
        lines.append(f"首海克斯联动参考：{first_augment}")
    # 军师上下文（v4.5）：coach=None 表示读取模块态（GameSession 写入）；
    # 显式传 [] 表示本调用不带军师（出门装阶段等）
    if coach is None:
        coach = coach_context()
    if coach:
        lines.append("《军师提示（规则层判断，供参考/纠正）》：" + "；".join(coach))
    return "\n".join(lines)


def _dedup_picks(picks: list, allowed: set, nominate: bool = False) -> list:
    """防幻觉过滤：只留候选内名字，保持模型给出的顺序。

    nominate=True 时放行至多 1 件清单外提名（开放提名，钢化你心案
    20261015）：打 nominated 标记交引擎侧二次校验（真实装备 + 地图
    可买 + 杂项守卫），本函数只做形状、去重与数量上限。
    """
    out, seen, nominated = [], set(), False
    for p in picks or []:
        if not isinstance(p, dict):
            continue
        name = (p.get("name") or "").strip()
        if not name or name in seen:
            continue
        if name in allowed:
            seen.add(name)
            out.append({"name": name, "reason": str(p.get("reason") or "")[:24]})
        elif nominate and not nominated:
            nominated = True
            seen.add(name)
            out.append({"name": name,
                        "reason": str(p.get("reason") or "")[:24],
                        "nominated": True})
    return out


def suggest_opening(client, ctx, hero: str, first_augment: str,
                    threat_summary: str, rule_candidates: list,
                    enemy=None, augment_descs=None,
                    augment_tiers=None) -> list:
    """出门装三选排序。ctx.opening_items 提供组合与场景；失败 → 规则版原序。

    返回 [{"name","reason","combo"}]（与 Candidate 解耦，调用方转换）。
    enemy: 敌方明细行 ["名(伤害)[ Lv/KDA/装备/击杀我]"]（engine 保留的
    start_game 名单+画像+快照实战事实，开局快照未回流时只有前两段）。
    """
    combos = ctx.opening_for(first_augment) if ctx else []
    if not combos:
        return []
    allowed = set()
    for grp in combos:
        allowed.update(grp.get("combo", []))
    parts = [
        _fmt_snapshot([], 0, "", threat_summary,
                      [first_augment] if first_augment else [],
                      enemy=enemy or [],
                      coach=[],  # 出门装阶段不带军师（阵容类提示尚未生成）
                      augment_descs=augment_descs,
                      augment_tiers=augment_tiers),
        "《出门装候选组合》\n" + "\n".join(
            f"{i + 1}. {'+'.join(g['combo'])}（{g.get('when', '')}）"
            for i, g in enumerate(combos)),
        "选出装顺序建议的三组出门装（每组=组合里的一个主件，按主件名输出 picks）。",
        PICKS_FORMAT,
    ]
    brief = _briefing_line(ctx)
    if brief:
        parts.insert(1, brief)
    user = "\n\n".join(parts)
    try:
        text, _ = client.chat(SYSTEM_PROMPT, user, max_tokens=300,
                              purpose="opening")
        picks = _dedup_picks(parse_json(text).get("picks"), allowed)
    except LLMError as e:
        print(f"[WARN] System1 出门装降级规则序: {e}")
        picks = []
    out = []
    for grp in combos:
        main = grp["combo"][0]
        hit = next((p for p in picks if p["name"] == main), None)
        reason = hit["reason"] if hit else grp.get("when") or "OP.GG 高频出门"
        out.append({"name": main, "reason": reason, "combo": grp["combo"]})
    # 按模型给出的排序稳定重排（未命中的按原序排后）
    rank = {p["name"]: i for i, p in enumerate(picks)}
    out.sort(key=lambda x: rank.get(x["name"], len(rank)))
    return out[:3]


def suggest_next(client, ctx, my_items: list, gold: float, current_path: str,
                 threat_summary: str, augments: list,
                 rule_candidates: list, coach_lines=None, enemy=None,
                 allies=None, extra_allowed: list = None,
                 augment_descs=None, augment_tiers=None,
                 allow_nomination: bool = False) -> list:
    """下一件三选重排+写理由。返回 [{"name","reason"}]；失败/有效<2 → 规则版。

    rule_candidates: 层 0 Candidate 列表（已带规则理由，作降级文案）。
    满六神装时层 0 传 SwapCandidate 替换对 → 自动切 suggest_swap。
    coach_lines: 军师上下文（None=读模块态；GameSession 已写入）。
    enemy: 敌方明细行 ["名(伤害,Role)[ Lv/KDA/装备/击杀我][ 召唤师技能]"
    ]（N5 20261019 起含快照实战事实与死亡实证，出装组合/KDA 暗示什么由
    模型判断）。ctx：出装方案段进 prompt。
    allies: 队友出装摘要行 ["英雄: 装备1、装备2"]（快照直出，含我）。
    extra_allowed: 跨方案权衡白名单（全方案池并集，engine 已过校验/
    地图可买性/杂项过滤）——模型可从其他方案取件，防幻觉边界不变。
    allow_nomination: 开放提名（钢化你心案 20261015）——任务允许 picks
    携带至多 1 件清单外装备（nominated 标记），点名依据须为输入事实；
    引擎侧逐字过校验后才进推荐，本函数不做白名单判断。
    模型可选输出 coach 字段（≤30字）→ 模块态 last_coach，由
    GameSession._apply_ai_coach 消费覆盖规则军师文案。
    """
    if not rule_candidates:
        return []
    if isinstance(rule_candidates[0], SwapCandidate):
        return suggest_swap(client, ctx, my_items, gold, current_path,
                            threat_summary, augments, rule_candidates,
                            coach_lines=coach_lines, enemy=enemy,
                            allies=allies, augment_descs=augment_descs,
                            augment_tiers=augment_tiers)
    allowed = {c.name for c in rule_candidates}
    allowed |= {n for n in (extra_allowed or []) if isinstance(n, str)}
    parts = [
        _fmt_snapshot(my_items, gold, current_path, threat_summary, augments,
                      enemy=enemy or [], coach=coach_lines, allies=allies,
                      augment_descs=augment_descs,
                      augment_tiers=augment_tiers),
        "《候选清单（只能从中选）》\n" + "\n".join(
            _cand_line(c) for c in rule_candidates),
    ]
    if allow_nomination:
        parts.append(NOMINATION_RULE)
    brief = _briefing_line(ctx)
    if brief:
        parts.append(brief)
    route = _builds_line(ctx, current_path)
    if route:
        parts.append(route)
    parts.append(PICKS_FORMAT)
    user = "\n\n".join(parts)
    try:
        text, _ = client.chat(SYSTEM_PROMPT, user, max_tokens=400,
                              purpose="next")
        data = parse_json(text)
        picks = _dedup_picks(data.get("picks"), allowed,
                             nominate=allow_nomination)
        _set_last_coach(_clean_coach(data.get("coach")))
    except LLMError as e:
        print(f"[WARN] System1 下一件降级规则序: {e}")
        picks = []
        _set_last_coach("")
    if len(picks) < 2:
        picks = [{"name": c.name, "reason": c.reason} for c in rule_candidates]
    else:
        # 模型没覆盖到的候选用规则理由补齐（保持模型顺序优先）
        named = {p["name"] for p in picks}
        picks += [{"name": c.name, "reason": c.reason}
                  for c in rule_candidates if c.name not in named]
    return picks[:3]


def suggest_swap(client, ctx, my_items: list, gold: float, current_path: str,
                 threat_summary: str, augments: list,
                 swap_candidates: list, coach_lines=None, enemy=None,
                 allies=None, augment_descs=None,
                 augment_tiers=None) -> list:
    """满六神装替换对选优。返回 [{"name","reason"}]（name=买件名，
    与 suggest_next 同构，引擎层按 Candidate 协议转换）；失败/有效<2 → 规则版原序。

    铁律延续：只能从候选对的买件里选（卖件由对子绑定，不存在单独选），
    理由 <=22 字。净差已含在规则理由/对子事实里，模型只判断"哪对最值得"。
    coach_lines 语义同 suggest_next；enemy（含快照实战事实）/allies/ctx
    同 suggest_next。
    """
    if not swap_candidates:
        return []
    allowed = {c.buy for c in swap_candidates}
    parts = [
        _fmt_snapshot(my_items, gold, current_path, threat_summary, augments,
                      enemy=enemy or [], coach=coach_lines, allies=allies,
                      augment_descs=augment_descs,
                      augment_tiers=augment_tiers),
        "已满六神装，以下是《替换候选对（只能从中选，name 填买件名）》：",
    ] + [
        f"- 卖[{c.sell}] → 买[{c.buy}]（卖回{c.sell_price}G / 买价{c.price}G）：{c.reason}"
        for c in swap_candidates
    ]
    brief = _briefing_line(ctx)
    if brief:
        parts.append(brief)
    route = _builds_line(ctx, current_path)
    if route:
        parts.append(route)
    parts += [
        "选出当下最值得执行的替换对（1~3 个，按推荐度降序），"
        "picks 的 name 必须是上面的买件名原文。",
        PICKS_FORMAT,
    ]
    user = "\n\n".join(parts)
    try:
        # 输出与下一件同规模（3 项 × 名字+短理由），max_tokens 相应收窄
        text, _ = client.chat(SYSTEM_PROMPT, user, max_tokens=300,
                              purpose="swap")
        data = parse_json(text)
        picks = _dedup_picks(data.get("picks"), allowed)
        _set_last_coach(_clean_coach(data.get("coach")))
    except LLMError as e:
        print(f"[WARN] System1 替换建议降级规则序: {e}")
        picks = []
        _set_last_coach("")
    if len(picks) < 2:
        picks = [{"name": c.buy, "reason": c.reason} for c in swap_candidates]
    else:
        named = {p["name"] for p in picks}
        picks += [{"name": c.buy, "reason": c.reason}
                  for c in swap_candidates if c.buy not in named]
    return picks[:3]


def _relevant_strategies(ctx, current_augments):
    """按当前海克斯成员过滤套路与点评（纯事实交集，不做语义判断）。"""
    sts = getattr(ctx, "strategies", None) or []
    notes = getattr(ctx, "augment_notes", None) or []
    current = {str(n) for n in current_augments if n}
    sts = [st for st in sts
           if any(str(a) in current
                  for g in (st.get("augment_groups") or [])
                  for a in (g.get("augments") or []))]
    notes = [ent for ent in notes if ent.get("name") in current]
    return sts, notes


def _fmt_fit_strategies(ctx, current_augments=None) -> str:
    """《套路参考》块（套路接入案 20261130 局内侧）：ctx.strategies /
    ctx.augment_notes（装载端已过白名单）数据直出，贴合判断归模型。

    current_augments 非空时，只保留与「已拿海克斯 ∪ 本轮卡片」有事实
    交集的套路/点评——这是成员过滤，不是语义阈值；无关套路不进 prompt，
    避免模型在多套资料里硬选。调用方未传时保留旧行为，供直接格式化测试。

    渲染边界（与 system2._fmt_strategies 同口径收敛）：只渲染套路名/
    评级/组名/海克斯名/海克斯说明/提示/联动点评；不渲染 notes/
    skill_order/summoner_spells；不引入任何数字统计（合规红线：无胜率）。
    上限 8 套、其余组 6 名、自由文本 40 字截断防膨胀。两者皆空返回空串。
    """
    sts = getattr(ctx, "strategies", None) or []
    notes = getattr(ctx, "augment_notes", None) or []
    if current_augments is not None:
        sts, notes = _relevant_strategies(ctx, current_augments)
    if not sts and not notes:
        return ""
    lines = ["《套路参考》（第三方人工撰写的可选玩法；仅当已拿海克斯/身上"
             "装备/本轮卡片明显对上某套时才提示，不得覆盖卡面事实与主档位）"]
    for st in sts[:8]:
        rating = str(st.get("rating") or "").strip()
        head = (f"- {st.get('name') or ''}"
                f"（{'评级' + rating if rating else '未评级'}）：")
        segs = []
        for g in st.get("augment_groups") or []:
            names = list(g.get("augments") or [])
            if (g.get("title") or "") != "必选" and len(names) > 6:
                names = names[:6] + ["…"]
            if names:
                segs.append(f"{g.get('title') or ''}：{'、'.join(names)}")
        augment_note = str(st.get("augment_note") or "").strip()
        if augment_note:
            segs.append("海克斯说明：" + augment_note[:40])
        tips = str(st.get("tips") or "").strip()
        if tips:
            segs.append("提示：" + tips[:40])
        lines.append(head + "｜".join(segs))
    if notes:
        bits = [f"{e.get('name') or ''}"
                f"({str(e.get('rating') or '').strip() or '未评级'})："
                f"{str(e.get('remark') or '').strip()[:40]}"
                for e in notes[:8]]
        lines.append("海克斯联动点评：" + "；".join(bits))
    return "\n".join(lines)


def rank_augments(client, ctx, hero: str, card_names: list, augments_taken: list,
                  my_items: list, threat_summary: str,
                  rule_ranks: list, enemy=None, descriptions=None,
                  allies=None, augment_tiers=None) -> list:
    """海克斯三卡片评级（薄包装）：只取 grades 列表，签名/返回协议与
    接入前一致（既有调用方与测试零迁移）。"""
    return rank_augments_with_fit(
        client, ctx, hero, card_names, augments_taken, my_items,
        threat_summary, rule_ranks, enemy=enemy, descriptions=descriptions,
        allies=allies, augment_tiers=augment_tiers)["grades"]


def rank_augments_with_fit(client, ctx, hero: str, card_names: list,
                           augments_taken: list, my_items: list,
                           threat_summary: str, rule_ranks: list, enemy=None,
                           descriptions=None, allies=None,
                           augment_tiers=None) -> dict:
    """海克斯三卡片评级 + 贴合套路选择（套路接入案 20261130）。

    返回 {"grades": [同 rank_augments 协议], "fit_strategy": 明显贴合的
    套路原名 | None}。失败降级 → {"grades": rule_ranks, "fit_strategy": None}
    （行为与接入前降级一致，只多一个恒 None 的键）。

    ctx.strategies 里出现但不在白名单的名字理论上已在装载端过滤；
    grades 沿用现有逻辑不重复校验。fit_strategy 校验：模型输出 strip 后
    必须逐字等于 ctx.strategies 里某个 name，否则置 None——模型只负责
    选名字，overlay 展示的必选海克斯由代码从套路数据取（不给模型第二个
    幻觉面）。

    其余参数语义同旧 docstring 口径：
    rule_ranks: rules_engine.rank_augments 的输出（含 name/grade/reason）。
    enemy: 敌方明细行（评级也吃阵容语境，如全 AD 局抗性海克斯升值；
    N5 20261019 起含快照实战事实——对面已起飞/成型的出装方向是评级语境）。
    allies: 队友出装摘要行（同 enemy 参数模式，快照直出——队友成型度/
    装备方向是评级语境事实，怎么用归模型）。
    descriptions: {卡名: 卡面原文描述}（20261013 描述自举：OCR 直出的
    事实层——标签/亲和是离线压缩结论，真机实锤 大法师 被标 ap/法穿/爆发
    而原文是技能花费返还；prompt 明示冲突时以描述为准）。
    augment_tiers: {已选海克斯名: 阶级}（N1 20261019 OCR 实测/KB 先验
    直出——「已拿【棱彩】升级：无尽之刃」，本轮是否再吃同级/换路线归模型）。
    输出格式（grades）只在 user prompt 声明——SYSTEM_PROMPT 已不再全局
    写死 picks 格式，二者曾互斥导致评级精修静默回落规则版。
    《套路参考》块只在 ctx 带套路数据时追加（放在《本轮卡片描述》
    之前）；无套路时 prompt 与 max_tokens 与接入前逐字节一致。
    """
    if not ctx or not rule_ranks:
        return {"grades": rule_ranks, "fit_strategy": None}
    try:
        # prompt 组装同在 try 内：ctx.augment_affinity 等数据形状跑偏时
        # 取值路径会抛 AttributeError，漏到引擎层只剩一行 WARN，评级
        # 精修静默失败（烧掉一次预算占位）——与 system2.generate 同口径收编。
        aff = "\n".join(f"- {a.get('name')}（bias={a.get('bias')}，{a.get('note', '')}）"
                        for a in ctx.augment_affinity[:12])
        current_augments = set(augments_taken or []) | set(card_names or [])
        relevant_sts, _ = _relevant_strategies(ctx, current_augments)
        strat_block = _fmt_fit_strategies(ctx, current_augments)
        tiers = augment_tiers or {}
        taken_disp = "、".join(
            f"【{tiers[n]}】{n}" if tiers.get(n) else n
            for n in (augments_taken or [])) or "无"
        head = (f"英雄：{hero}；已拿海克斯：{taken_disp}；"
                f"身上装备：{'、'.join(my_items) or '无'}；威胁：{threat_summary or '未知'}")
        if enemy:
            head += f"；敌方：{'、'.join(enemy)}"
        parts = [
            head,
            f"《该英雄海克斯亲和（ChampionContext）》\n{aff}",
        ]
        # 队友装备摘要段（快照直出，有才加）
        if allies:
            parts.append("《队友装备摘要（快照直出）》\n" + "\n".join(allies))
        brief = _briefing_line(ctx)
        if brief:
            parts.append(brief)
        # 套路参考段（套路接入案 20261130，有才加）：贴合判断归模型，
        # 加在《本轮卡片描述》之前
        if strat_block:
            parts.append(strat_block)
        # 卡片描述段（有才加）：事实直出，冲突时压过压缩结论。来源实况：
        # 卡面 OCR 直出优先，没读到时 app 侧用库内描述兜底（OCR 共识或
        # 套路源官方目录）
        desc_lines = [f"- {r['name']}：{descriptions[r['name']]}"
                      for r in rule_ranks if descriptions.get(r["name"])] \
            if descriptions else []
        if desc_lines:
            parts.append("《本轮卡片描述（卡面 OCR 直出优先，没读到时用库内"
                         "描述：OCR 共识或官方目录；与亲和标签冲突时以描述"
                         "为准——标签可能过时或误标）》\n" + "\n".join(desc_lines))
        if strat_block:
            fmt = ("结合当前局面微调档位与理由。套路只是可选补充：仅当已拿"
                   "海克斯/身上装备/本轮卡片明显对上某套时才输出其原名；"
                   "一般相关或需要硬拐才成立时填空字符串，不得为了凑套路"
                   "覆盖卡面事实与主档位。只输出 JSON："
                   '{"grades":[{"name":"卡片原名","grade":"S|A|B|C","reason":"<=20字"}],'
                   '"fit_strategy":"明显贴合的套路原名，逐字照抄；否则填空字符串"}')
        else:
            fmt = ("结合当前局面微调档位与理由。只输出 JSON："
                   '{"grades":[{"name":"卡片原名","grade":"S|A|B|C","reason":"<=20字"}]}')
        parts += [
            "《本轮三张卡片（含规则基准档）》\n" + "\n".join(
                f"- {r['name']}：基准 {r['grade']}（{r['reason']}）" for r in rule_ranks),
            fmt,
        ]
        user = "\n\n".join(parts)
        # 有套路块多一段 fit_strategy 输出，max_tokens 260→320
        text, _ = client.chat(SYSTEM_PROMPT, user,
                              max_tokens=320 if strat_block else 260,
                              purpose="ranks")
        data = parse_json(text)
        valid = {r["name"] for r in rule_ranks}
        by_name = {r["name"]: r for r in rule_ranks}
        out = []
        # 模型把 grades 返回成字典而非数组时，迭代出的是键（字符串），
        # (g or {}).get 会抛 AttributeError——同样必须走降级而非外抛。
        for g in (data.get("grades") or []):
            name = (g or {}).get("name")
            if name in valid:
                base = by_name[name]
                grade = str((g or {}).get("grade") or base["grade"]).upper()[:1]
                if grade not in ("S", "A", "B", "C"):
                    grade = base["grade"]
                out.append({"name": name, "grade": grade,
                            "reason": str((g or {}).get("reason") or base["reason"])[:22]})
        # 未被模型覆盖的卡片保留规则基准
        named = {g["name"] for g in out}
        out += [r for r in rule_ranks if r["name"] not in named]
        # fit_strategy 逐字白名单（套路接入案 20261130）：对不上 ctx.strategies
        # 里任何 name 一律置 None（防模型转述/变体名混进展示层）
        fit_raw = str(data.get("fit_strategy") or "").strip()
        strat_names = {st.get("name") for st in relevant_sts}
        fit_strategy = fit_raw if fit_raw and fit_raw in strat_names else None
        return {"grades": out, "fit_strategy": fit_strategy}
    except (LLMError, AttributeError, TypeError) as e:
        print(f"[WARN] System1 海克斯评级降级规则版: {e}")
        return {"grades": rule_ranks, "fit_strategy": None}
