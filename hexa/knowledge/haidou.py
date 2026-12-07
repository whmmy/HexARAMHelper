"""第三方「海斗数据站」出装事实只读加载器（海斗电脑版本地缓存的归一化读出）

定位（海斗为主案 20261207，用户拍板口径，不可放宽）：
- 出装事实主数据源从 OP.GG 切到海斗本地缓存（scripts/fetch_haidou.py 产出
  data/cache/haidou/，仅本地缓存不入仓库）：某英雄在海斗 ≥2 套流派、或有
  特殊玩法页 → 视为「海斗为主」，知识库出装取数返回海斗事实；单流派且无
  特玩 = 默认数据（信息量不比 OP.GG 多），回退 OP.GG（is_primary 口径）。
- 本模块只读：目录/文件缺失、JSON 损坏、字段缺失或类型不对一律按「无数据 /
  跳过该流派 / 该玩法」处理，绝不抛异常（纯可选数据源，坏了不能影响主链）。
- 归一化结果形状是 OP.GG data/builds/{slug}.json 的超集，知识库现有取数
  方法（build_for/core_item_pool/core_build_line/starter_combos/
  boots_options/skill_advice）不改即可读；「核心池越靠前越高频」由
  core_builds 按样本量降序保证。
- 合规红线：胜率、选取率一律不进归一化结果（不显示胜率数字，也不进
  prompt）——winRate/pickRate/flowDelta 等键装载即剥离，只带 sample_count
  与排序。

依赖方向：本模块**不依赖 kb**——装备/海克斯白名单校验（valid_item/
valid_augment）由调用方显式传入回调（防幻觉边界永不放宽：白名单在 kb，
装载端逐字校验）。kb 反向 import 本模块不成环。

知识库只在构造时读一次：本模块无解析缓存、无锁（区别于 strategies.py 的
懒加载缓存——运行时反复查询才需要）；set_dir/reset 仅供测试注入。
"""
import json
from pathlib import Path

from hexa.config import DATA_DIR

# 与 kb 同根：<data>/cache/haidou（目录布局契约见模块头与任务书：
# index.json / special_plays/ / heroes/ / resources/augments.json）
DEFAULT_DIR = DATA_DIR / "cache" / "haidou"

_dir = DEFAULT_DIR

# 名字校验丢弃计数（20261207 装载日志口径）：build_facts 剥离非法装备/
# 海克斯名时累计，kb._load_haidou 遍历前 reset_stats、结束后
# validation_stats 读出打印「因名字校验被丢弃的装备/海克斯数」。
# id 查不到名字（无名字可校验）不计入——只数真正被名字校验拒绝的名。
_stats = {"items": 0, "augments": 0}


def set_dir(path):
    """切换数据目录（测试注入临时目录用）"""
    global _dir
    _dir = Path(path)


def reset():
    """恢复默认目录（测试收尾用；冒烟请切回基线目录而非 reset——那会回到
    真实缓存目录，重新引入机器差异，同 strategies.py 口径）"""
    global _dir
    _dir = DEFAULT_DIR


def _read(relpath: str):
    """读缓存目录下一个 JSON 文件；缺失/损坏/非 dict → None（静默降级）"""
    try:
        data = json.loads((_dir / relpath).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001 —— 缺目录/缺文件/坏 JSON 都当无数据
        return None
    return data if isinstance(data, dict) else None


def reset_stats():
    """清零名字校验丢弃计数（kb 装载遍历前调用；测试隔离用）"""
    _stats["items"] = 0
    _stats["augments"] = 0


def validation_stats() -> dict:
    """自上次 reset_stats 以来被名字校验拒绝的装备/海克斯名计数（拷贝）"""
    return dict(_stats)


def available() -> bool:
    """海斗缓存是否可用（index.json 可解析且 guides 非空）"""
    idx = _read("index.json")
    return bool(isinstance(idx, dict) and idx.get("guides"))


def version() -> dict:
    """缓存对应的站点版本信息：{"version", "data_date", "fetched_at"}。

    site.version = 游戏版本（归一化事实的 patch）；site.dataDate = 数据
    统计日期（归一化事实的 fetched_at）；顶层 _fetched_at = 抓取日期
    （fetch 侧落盘时加盖）。index 缺失/损坏拿不到 → {}。"""
    idx = _read("index.json")
    if not isinstance(idx, dict) or not isinstance(idx.get("site"), dict):
        return {}
    site = idx["site"]
    out = {
        "version": str(site.get("version") or ""),
        "data_date": str(site.get("dataDate") or ""),
        "fetched_at": str(idx.get("_fetched_at") or ""),
    }
    return out if (out["version"] or out["data_date"]) else {}


def guides() -> list:
    """index 的 guides 列表（保持站点顺序；kb 遍历做 slug→hero_cn 匹配用）。

    返回浅拷贝 dict 列表（调用方只读消费）；index 缺失/损坏 → []。"""
    idx = _read("index.json")
    out = []
    for g in (idx or {}).get("guides") or []:
        if isinstance(g, dict):
            out.append(dict(g))
    return out


def special_play_slugs() -> set:
    """有特殊玩法页的英雄 slug 集合（special_plays/index.json entries[].slug）"""
    idx = _read("special_plays/index.json")
    entries = (idx or {}).get("entries") if isinstance(idx, dict) else None
    out = set()
    for e in entries or []:
        if isinstance(e, dict) and e.get("slug"):
            out.add(str(e["slug"]))
    return out


def is_primary(hero_doc, has_special_plays) -> bool:
    """「海斗为主」判定（用户拍板口径，20261207 海斗为主案）：

    流派数 ≥2，或有特殊玩法页 → 海斗数据有独立信息量，为主源；单流派且
    无特玩 = 默认数据（与 OP.GG 相比没有增量），回退 OP.GG。"""
    builds = (hero_doc or {}).get("builds") or []
    return len(builds) >= 2 or bool(has_special_plays)


def build_facts(slug, valid_item, valid_augment):
    """slug → 归一化出装事实 dict | None（键是 OP.GG builds 形状的超集）。

    - slug 不在 index / 英雄文件缺失或损坏 / 不是「海斗为主」（is_primary
      为假）/ 没有任何合法流派 → None；
    - 任何字段缺失或类型不对按「跳过该流派 / 该玩法」处理，绝不抛异常；
    - 所有装备名过 valid_item、海克斯名过 valid_augment（回调由调用方
      传入），过不了的剔除并计入 validation_stats；核心有效名不足 3 件的
      流派整套丢弃；
    - flow.augments 取 augmentScores.{rarity} 按 rank 升序前 4 个，id →
      名字查 resources/augments.json，查不到名字或过不了白名单的跳过；
    - 合规红线：winRate/pickRate 等一律不进结果（只带 sample_count 与排序）。

    归一化键：source/hero_cn/slug/patch/fetched_at/core_builds/
    starter_items/starter_sources/boots/skill_priority/skill_orders/
    skill_names/flows/special_plays（字段说明见任务书与模块头）。
    """
    slug = str(slug or "").strip()
    if not slug:
        return None
    idx = _read("index.json")
    if not isinstance(idx, dict):
        return None
    guide = None
    for g in idx.get("guides") or []:
        if isinstance(g, dict) and str(g.get("slug") or "") == slug:
            guide = g
            break
    if guide is None:
        return None
    site = idx.get("site") if isinstance(idx.get("site"), dict) else {}
    doc = _read(f"heroes/{slug}.json")
    if not isinstance(doc, dict):
        return None
    hero_doc = doc.get("hero") if isinstance(doc.get("hero"), dict) else {}
    raw_builds = [b for b in doc.get("builds") or [] if isinstance(b, dict)]
    has_sp = slug in special_play_slugs()
    if not is_primary({"builds": raw_builds}, has_sp):
        return None
    aug_table = _read("resources/augments.json")
    aug_table = aug_table if isinstance(aug_table, dict) else {}

    def _reject(kind, name):
        # 非空字符串名被校验拒绝才计数（id 查不到名字＝无名字可校验，不算）
        if isinstance(name, str) and name.strip():
            _stats[kind] += 1

    def _pick_name(entry):
        # 条目形状容错：契约是 {"name": …}（站点出装）与裸字符串（特玩清单）
        return entry.get("name") if isinstance(entry, dict) else entry

    def valid_item_name(name):
        ok = isinstance(name, str) and bool(name.strip()) and bool(valid_item(name))
        if not ok:
            _reject("items", name)
        return ok

    def valid_augment_name(name):
        ok = isinstance(name, str) and bool(name.strip()) and bool(valid_augment(name))
        if not ok:
            _reject("augments", name)
        return ok

    def as_int(v):
        return int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else 0

    def item_entries(entry_list):
        """[{"name", "source"?}] → 合法 name 列表 + (name, source) 对列表"""
        names, pairs = [], []
        for e in entry_list or []:
            name = _pick_name(e)
            if valid_item_name(name):
                source = e.get("source") if isinstance(e, dict) else ""
                names.append(str(name))
                pairs.append((str(name), str(source or "")))
        return names, pairs

    def flow_augments(scores):
        out = {}
        for rarity in ("prismatic", "gold", "silver"):
            entries = scores.get(rarity) if isinstance(scores, dict) else None
            rows = []
            for e in entries or []:
                if isinstance(e, dict):
                    rank = e.get("rank")
                    rows.append((rank if isinstance(rank, (int, float))
                                 and not isinstance(rank, bool) else float("inf"), e))
            rows.sort(key=lambda kv: kv[0])
            names = []
            for _rank, e in rows[:4]:
                ent = aug_table.get(str(e.get("id")))
                name = ent.get("name") if isinstance(ent, dict) else None
                if valid_augment_name(name):
                    names.append(str(name))
            out[rarity] = names
        return out

    # ── 流派归一化（先核后全：核心有效名不足 3 件整套丢弃，不再消费其余栏）──
    flows = []
    for b in raw_builds:
        items = b.get("items") if isinstance(b.get("items"), dict) else {}
        core, _ = item_entries(items.get("core"))
        if len(core) < 3:
            continue
        starter, _ = item_entries(items.get("starter"))
        rec_names, rec_pairs = item_entries(items.get("recommended"))
        flows.append(({
            "key": str(b.get("key") or ""),
            "name": str(b.get("name") or ""),
            "sample_count": as_int(b.get("sampleCount")),
            "estimated": bool(b.get("estimated")),
            "core": core,
            "items": rec_names,
            "starter": starter,
            "skill_order": str(b.get("skillOrder") or ""),
            "augments": flow_augments(b.get("augmentScores")),
        }, rec_pairs))
    if not flows:
        return None
    # 按 sampleCount 降序（稳定排序：同量保持站点序）——core_builds 的
    # 「越靠前越高频」语义、出门装/鞋子的去重序都跟随这一顺序
    flows.sort(key=lambda pair: -pair[0]["sample_count"])

    core_builds, starter_items, starter_sources, boots = [], [], [], []
    seen_starters, seen_boots = set(), set()
    for f, rec_pairs in flows:
        core_builds.append(f["core"])
        starter = tuple(f["starter"])
        if starter and starter not in seen_starters:
            seen_starters.add(starter)
            starter_items.append(list(starter))
            starter_sources.append(f["name"])
        for name, source in rec_pairs:
            if source == "routeBoots" and name not in seen_boots:
                seen_boots.add(name)
                boots.append([name])

    # ── 特殊玩法（保持站点顺序；名字过白名单，常配海克斯吃满 8 个上限）──
    special_plays = []
    if has_sp:
        sp_doc = _read(f"special_plays/{slug}.json")
        cats = sp_doc.get("categories") if isinstance(sp_doc, dict) else None
        for cat in cats or []:
            if not isinstance(cat, dict):
                continue
            for m in cat.get("methods") or []:
                if not isinstance(m, dict):
                    continue
                req, prio, rec = [], [], []
                for n in m.get("requiredAugments") or []:
                    name = _pick_name(n)
                    if valid_augment_name(name):
                        req.append(str(name))
                for n in m.get("priorityAugments") or []:
                    name = _pick_name(n)
                    if valid_augment_name(name):
                        prio.append(str(name))
                for n in m.get("recommendedItems") or []:
                    name = _pick_name(n)
                    if valid_item_name(name):
                        rec.append(str(name))
                special_plays.append({
                    "name": str(m.get("name") or ""),
                    "summary": str(m.get("summary") or ""),
                    "required_augments": req,
                    "priority_augments": prio[:8],
                    "recommended_items": rec,
                })

    # ── 加点：默认流派（defaultBuildKey 对应，缺则第一套）的 skillOrder ──
    default_build = None
    for b in raw_builds:
        if b.get("key") == doc.get("defaultBuildKey"):
            default_build = b
            break
    if default_build is None and raw_builds:
        default_build = raw_builds[0]
    letters = []
    for ch in str((default_build or {}).get("skillOrder") or ""):
        if ch.isalpha():
            u = ch.upper()
            if u not in letters:
                letters.append(u)
    skill_priority = (f"主{letters[0]}副{letters[1]}"
                      if len(letters) >= 2 else "")

    skill_names = {}
    for a in hero_doc.get("abilities") or []:
        if isinstance(a, dict) and a.get("key") and a.get("name"):
            skill_names[str(a["key"])] = str(a["name"])

    return {
        "source": "haidou",
        "hero_cn": str(hero_doc.get("title") or hero_doc.get("name") or ""),
        "slug": slug,
        "patch": str(site.get("version") or ""),
        "fetched_at": str(site.get("dataDate") or ""),
        "core_builds": core_builds,
        "starter_items": starter_items,
        "starter_sources": starter_sources,
        "boots": boots,
        "skill_priority": skill_priority,
        "skill_orders": [],
        "skill_names": skill_names,
        "flows": [f for f, _ in flows],
        "special_plays": special_plays,
    }
