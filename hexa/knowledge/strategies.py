"""第三方「套路」数据只读加载器（海克斯大乱斗一图流公开接口的本地缓存）

合规姿态（不可放宽）：
- 数据源为第三方小程序「海克斯大乱斗一图流」的公开接口，经
  scripts/fetch_strategies.py 取数解密后落 data/cache/strategies/；
- 仅本地缓存，产物不进仓库（data/cache/ 已被 .gitignore 排除）；
- 抓取侧绝不读取广告门槛的 analysis 块，本加载器同样不碰；
- 定位是**模型上下文**（喂给 System2/System1 的人工撰写套路参考），
  不进规则层兜底，不做任何推荐决策的事实锚。

只读、缺数据即空：目录/文件缺失、JSON 损坏一律返回空值不抛异常
（纯可选数据源，坏了不能影响主链）。

依赖方向：本模块**不依赖 kb**——需要白名单校验（valid_augment）的
接口一律由调用方显式传入 kb 实例（主链实例在 app.py 创建，冒烟各建
带临时目录的实例；本层自建实例会重复加载两万行 CSV 且与调用方对象
脱钩）。kb 反向 import 本模块不成环（官方描述回退用）。
"""
import json
import threading
from pathlib import Path

from hexa.config import DATA_DIR

# 与 kb 同根：<data>/cache/strategies（产物契约见 scripts/fetch_strategies.py）
DEFAULT_DIR = DATA_DIR / "cache" / "strategies"

# 上游占位名前缀（占位名案：hextechs 表实测混入
# "GoH_PentakillAug_Generic_BlankName" 一类内部占位名，非真实海克斯名，
# enabled 名单必须剔除——防其混进模型上下文当真名消费）
GOH_PLACEHOLDER_PREFIX = "GoH_"

_lock = threading.Lock()
_dir = DEFAULT_DIR
_cache = {}          # "index"/"hextechs"/"associations"/hero_cn → 解析结果


def set_dir(path):
    """切换数据目录并清缓存（测试注入临时目录用）"""
    global _dir
    with _lock:
        _dir = Path(path)
        _cache.clear()


def reset():
    """恢复默认目录并清空缓存（测试收尾用）"""
    global _dir
    with _lock:
        _dir = DEFAULT_DIR
        _cache.clear()


def clear_cache():
    """只清解析缓存、保留当前目录（20261130 数据健壮性案）：数据刷新线程
    结束后调用——fetch_strategies 子进程已重写盘上 JSON，不清缓存则本
    进程后续读到的仍是启动时的旧解析结果；与 set_dir/reset 不同，不动
    _dir，不改变运行中的目录指向。"""
    with _lock:
        _cache.clear()


def _load(name):
    """读缓存目录下一个 JSON 文件；缺失/损坏 → None（可选源，静默降级）。

    缓存读写全程持锁：局内 System2 后台线程与选卡评级线程会并发调用，
    dict 读写本身原子，但「查缓存→读盘→写缓存」序列不加锁会重复读盘
    且 set_dir/reset 的清缓存可能与半途写入交错。"""
    with _lock:
        if name in _cache:
            return _cache[name]
        path = _dir / f"{name}.json"
        data = None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001 —— 缺目录/缺文件/坏 JSON 都当无数据
            data = None
        _cache[name] = data
        return data


def available() -> bool:
    """套路缓存是否可用（index.json 可读且含英雄表）"""
    idx = _load("index")
    return bool(idx and isinstance(idx.get("heroes"), dict) and idx["heroes"])


def release() -> str:
    """缓存对应的上游 release 号；无数据返回空串"""
    idx = _load("index")
    return str((idx or {}).get("release") or "")


def for_hero(hero_cn: str, kb) -> list:
    """英雄的归一化套路列表（保持源顺序）。

    kb：调用方的 KnowledgeBase 实例（valid_augment 白名单校验用）。
    augment_groups[].augments 只保留 kb.valid_augment 为真的名字
    （防幻觉边界：上游名也要过本库白名单），过滤后为空的组剔除；
    英雄不存在/无数据 → []。

    release 一致性（20261130 数据健壮性案）：英雄文件与 index 的
    release 不一致时拒消费——刷新中途失败的典型形态就是新 index 配
    旧英雄文件，半新半旧宁缺勿错；index 无 release（损坏但 heroes
    在场的极端形态）无从比对，按宽容处理不拒。
    """
    idx = _load("index")
    heroes = (idx or {}).get("heroes") or {}
    hero_id = heroes.get(hero_cn)
    if hero_id is None:
        return []
    doc = _load(str(hero_id))
    if not doc:
        return []
    idx_release = str((idx or {}).get("release") or "")
    if idx_release and str(doc.get("release") or "") != idx_release:
        return []
    out = []
    for st in doc.get("strategies") or []:
        groups = []
        for g in st.get("augment_groups") or []:
            names = [n for n in (g.get("augments") or []) if kb.valid_augment(n)]
            if names:
                groups.append({"title": g.get("title") or "",
                               "augments": names})
        out.append({
            "id": st.get("id") or "",
            "name": st.get("name") or "",
            "rating": st.get("rating") or "",
            "augment_groups": groups,
            "augment_note": st.get("augment_note") or "",
            "tips": st.get("tips") or "",
            "notes": list(st.get("notes") or []),
            "skill_order": st.get("skill_order") or "",
            "summoner_spells": list(st.get("summoner_spells") or []),
        })
    return out


def hero_augment_notes(hero_cn: str, kb) -> list:
    """英雄 × 海克斯联动备注（供模型上下文）：linkages 在前、associations
    在后，名字经调用方 kb 实例的 valid_augment 过白名单。

    release 一致性判定口径同 for_hero：英雄文件/associations.json 与
    index 的 release 不一致时拒消费对应来源（半新半旧宁缺勿错）。"""
    out = []
    doc = None
    idx = _load("index")
    idx_release = str((idx or {}).get("release") or "")
    hero_id = ((idx or {}).get("heroes") or {}).get(hero_cn)
    if hero_id is not None:
        doc = _load(str(hero_id))
        if doc and idx_release and str(doc.get("release") or "") != idx_release:
            doc = None
    for link in (doc or {}).get("linkages") or []:
        for name in link.get("augments") or []:
            if kb.valid_augment(name):
                out.append({"name": name,
                            "rating": link.get("rating") or "",
                            "remark": link.get("remark") or "",
                            "source": "linkage"})
    assoc = _load("associations") or {}
    if idx_release and str(assoc.get("release") or "") != idx_release:
        assoc = {}
    for ent in (assoc.get("hero_ratings") or {}).get(hero_cn) or []:
        if kb.valid_augment(ent.get("name") or ""):
            out.append({"name": ent.get("name") or "",
                        "rating": ent.get("rating") or "",
                        "remark": ent.get("remark") or "",
                        "source": "association"})
    return out


def augment_meta(name: str):
    """hextechs 表中该名字的条目（id/rarity/status/tooltip/描述纯文等）"""
    table = (_load("hextechs") or {}).get("hextechs") or {}
    ent = table.get(name)
    return dict(ent) if isinstance(ent, dict) else None


def enabled_augment_names() -> list:
    """status == enabled 的海克斯名（剔除 GoH_ 占位名，见模块头占位名案）。

    名字 strip 后判空/前缀（20261130 数据健壮性案）：带首尾空白的脏键
    不能当真名消费；前缀比对也在 strip 后做，防 "␣GoH_…" 靠原样比对
    漏网。"""
    table = (_load("hextechs") or {}).get("hextechs") or {}
    out = []
    for raw, e in table.items():
        if not (isinstance(e, dict) and e.get("status") == "enabled"):
            continue
        name = raw.strip()
        if not name or name.startswith(GOH_PLACEHOLDER_PREFIX):
            continue
        out.append(name)
    return sorted(out)
