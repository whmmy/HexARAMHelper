#!/usr/bin/env python
"""套路数据抓取（第三方「海克斯大乱斗一图流」公开接口 → data/cache/strategies/）

背景（T1 数据层）：接入第三方小程序「海克斯大乱斗一图流」的公开 OSS 静态
JSON——每个英雄多套人工撰写的「套路」（分组推荐海克斯 + 玩法说明）。
全量接入、数据只喂模型（AI 层接入属后续任务）、解密产物不进仓库
（data/cache/ 已 gitignore）、绝不读取广告门槛的 analysis 块。

数据链（Base https://hex.ldmoce.top/v4，均 GET、无鉴权、无 query）：
  1) config/runtime_config_v2.json            → cachePolicy.release
  2) public/core/releases/{release}.json      → heroes[]/hextechs[]/hextechAssociations[]
  3) public/hero-payloads/{hero_id}.json      → 响应体为带引号 Base64 串
     解码后 "Salted__"+salt+AES-256-CBC(PKCS7)，key/iv 用 EVP_BytesToKey
     （MD5 单次迭代）派生——即 CryptoJS.AES.decrypt(密文, 口令) 默认行为；
     口令从环境变量 STRATEGY_PAYLOAD_KEY 读（.env 由 hexa.config 自动加载）
  4) public/hextech-associations/{hid}.json   → 每个关联详情只取 heroRatings

产物（schema 见 hexa/knowledge/strategies.py 模块头契约注释）：
  {hero_id}.json  每英雄归一化套路（原子替换）
  hextechs.json   海克斯目录（description 去标签存纯文，不存 rank_stats/胜率）
  associations.json  海克斯×英雄评级备注（heroRatings）
  index.json      发布索引（成功英雄数 ≥ 156 才写，否则不发布退出码 1）

安全语义：口令只进内存，任何日志/异常/repr 不出现；解密失败计该英雄
失败，保留旧文件（宁旧勿坏）。断点续爬：同 release 已有产物文件的英雄
直接跳过。

口令分级行为（T2）：明文部分（hextechs.json 海克斯目录 /
associations.json 关联点评）**任何情况下都更新**——不配口令的用户也
要拿到官方描述与最新白名单素材；套路正文（hero-payloads 解密）需口令，
未配置则跳过且不动旧缓存，若存在旧 release 的 index 会提示停留版本。

用法:
    uv run python scripts/fetch_strategies.py              # 全量刷新
    uv run python scripts/fetch_strategies.py --hero 157   # 只跑一个英雄
    uv run python scripts/fetch_strategies.py --force      # 忽略同 release 跳过
"""
import argparse
import base64
import datetime
import hashlib
import html
import json
import os
import re
import sys
import time
from pathlib import Path

import requests
from Crypto.Cipher import AES

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from hexa.config import DATA_DIR

BASE = "https://hex.ldmoce.top/v4"
SOURCE_TAG = "hex.ldmoce.top/v4"
CONFIG_URL = f"{BASE}/config/runtime_config_v2.json"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
HEADERS = {"User-Agent": UA, "Accept": "application/json"}
TIMEOUT = 30
RETRIES = 3
SLEEP = 0.2             # OSS 静态文件，礼貌间隔（173 payload + 73 关联）
KEY_ENV = "STRATEGY_PAYLOAD_KEY"
MIN_HEROES_PUBLISH = 156  # 173 英雄留余量：低于此视为半截数据，不发布
# 关联点评发布门阈值（20261130 数据健壮性案）：失败占比超过此值视为上游
# 半残，中止发布且不覆盖 hextechs/associations——否则坏文件与目录一起
# 被判"新鲜"，从此永远不再刷新关联点评
ASSOC_FAIL_ABORT_RATIO = 0.2
OUT_DIR = DATA_DIR / "cache" / "strategies"


# ── 解密（CryptoJS 口令格式兼容） ─────────────────────────────────

def evp_bytes_to_key(password: bytes, salt: bytes, key_len: int = 32,
                     iv_len: int = 16):
    """OpenSSL EVP_BytesToKey（MD5，1 次迭代）：派生 AES-256 key+iv。
    与 CryptoJS.AES.decrypt(密文, 口令字符串) 的默认密钥派生一致。"""
    d, prev = b"", b""
    while len(d) < key_len + iv_len:
        prev = hashlib.md5(prev + password + salt).digest()
        d += prev
    return d[:key_len], d[key_len:key_len + iv_len]


def decrypt_payload(b64text: str, passphrase: str) -> bytes:
    """带引号 Base64 串 → 明文 bytes。口令/密文问题统一抛 ValueError，
    异常文本不含口令（口令绝不进日志）。"""
    try:
        raw = base64.b64decode(b64text.strip().strip('"'))
    except Exception as e:  # noqa: BLE001
        raise ValueError(f"payload 非 Base64: {e}") from e
    if raw[:8] != b"Salted__":
        raise ValueError("payload 缺少 Salted__ 前缀（非口令加密格式）")
    salt, body = raw[8:16], raw[16:]
    key, iv = evp_bytes_to_key(passphrase.encode("utf-8"), salt)
    try:
        pt = AES.new(key, AES.MODE_CBC, iv).decrypt(body)
    except Exception as e:  # noqa: BLE001
        raise ValueError(f"AES 解密失败: {e}") from e
    pad = pt[-1] if pt else 0
    if not 1 <= pad <= 16 or pt[-pad:] != bytes([pad]) * pad:
        raise ValueError("PKCS7 去填充失败（口令不匹配或密文损坏）")
    return pt[:-pad]


# ── 文本归一 ─────────────────────────────────────────────────────

def strip_bold(text: str) -> str:
    """去 **粗体** 标记并 trim（heroTips/equipment.note/note.content 用）"""
    if not isinstance(text, str):
        return ""
    return text.replace("**", "").strip()


def html_to_plain(text: str) -> str:
    """富文本 → 纯文：去全部 <...> 标签、<br> 转换行、实体还原、合并空白。
    实体还原可能变出新的标签字面量（&lt;b&gt; → <b>），还原后再剥一次。"""
    if not isinstance(text, str):
        return ""
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    text = re.sub(r"<[^>]+>", "", text)
    return re.sub(r"\s+", " ", text).strip()


# ── 归一（纯变换，烟测直接单测） ─────────────────────────────────

def _to_int(v):
    """宽松 int 转换：上游脏值（"12a"/None 等）返回 None，由调用方逐条跳过"""
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def assoc_publish_ok(total: int, failed: int,
                     ratio: float = ASSOC_FAIL_ABORT_RATIO) -> bool:
    """关联点评发布门（纯函数，可单测）：失败占比超过 ratio → 不发布。
    total<=0（上游没发关联列表）恒通过——没有可失败的就不构成失败。"""
    if total <= 0:
        return True
    return failed / total <= ratio


def _resolve_ids(ids, id2name: dict, dropped: set) -> list:
    """海克斯 id 列表 → 名字列表；解析不到的进 dropped 统计，
    非数字/坏值（如 "12a"）逐条跳过不中断整组"""
    names = []
    for i in ids or []:
        if not isinstance(i, (int, str)) or isinstance(i, bool):
            continue
        key = _to_int(i)
        if key is None:
            continue
        name = id2name.get(key)
        if name:
            names.append(name)
        else:
            dropped.add(key)
    return names


def normalize_payload(payload: dict, id2name: dict) -> dict:
    """hero-payloads 明文 → {"strategies","linkages","dropped_augment_ids"}。

    只读契约字段；绝不触碰 payload["analysis"]（广告门槛内容，构造全新
    dict 即天然隔离）。名字链：header.customName || title || name，全空
    的套路整条丢弃。"""
    dropped = set()
    strategies = []
    for st in payload.get("strategies") or []:
        if not isinstance(st, dict):
            continue
        modules = ((st.get("content") or {}).get("modules")) or []
        header = next((m.get("data") or {} for m in modules
                       if isinstance(m, dict) and m.get("type") == "header"), {})
        # 海克斯推荐：模块可整段缺省（无海克斯的套路保留，groups=[]）
        groups, note = [], ""
        for m in modules:
            if not (isinstance(m, dict) and m.get("type") == "hextech_recommendation"):
                continue
            data = m.get("data") or {}
            if not note:
                note = strip_bold(data.get("note") or "")
            for g in data.get("groups") or []:
                names = _resolve_ids(
                    [it.get("id") for it in (g.get("items") or [])
                     if isinstance(it, dict)],
                    id2name, dropped)
                if names:
                    groups.append({"title": strip_bold(g.get("title") or ""),
                                   "augments": names})
        # 玩法说明 notes：依模块顺序收 equipment.note 与 note 模块 content
        notes = []
        for m in modules:
            if not isinstance(m, dict):
                continue
            data = m.get("data") or {}
            if m.get("type") == "equipment":
                notes.append(strip_bold(data.get("note") or ""))
            elif m.get("type") == "note":
                notes.append(strip_bold(data.get("content") or ""))
        notes = [n for n in notes if n]
        name = strip_bold(header.get("customName") or "") \
            or strip_bold(st.get("title") or "") \
            or strip_bold(st.get("name") or "")
        if not name:
            continue    # 无名套路整条丢弃（id 也一并丢弃）
        strategies.append({
            "id": str(st.get("id") or ""),   # 缺 id 落空串，不能落 "None"
            "name": name,
            "rating": str(st.get("rating") or ""),
            "augment_groups": groups,
            "augment_note": note,
            "tips": strip_bold(st.get("heroTips") or ""),
            "notes": notes,
            "skill_order": strip_bold(header.get("skillOrder") or ""),
            "summoner_spells": list(header.get("summonerSpells") or []),
        })
    linkages = []
    for lk in payload.get("linkages") or []:
        if not isinstance(lk, dict):
            continue
        names = _resolve_ids(lk.get("hextechIds"), id2name, dropped)
        if names:   # 一个都解析不出名的条目丢弃
            linkages.append({"augments": names,
                             "rating": str(lk.get("rating") or ""),
                             "remark": strip_bold(lk.get("remark") or "")})
    return {"strategies": strategies, "linkages": linkages,
            "dropped_augment_ids": sorted(dropped)}


# ── IO 辅助 ──────────────────────────────────────────────────────

def get_json(sess: requests.Session, url: str):
    """GET + 重试退避；响应体均为 JSON（payload 是 JSON 字符串字面量）"""
    last = None
    for attempt in range(RETRIES):
        try:
            r = sess.get(url, timeout=TIMEOUT)
            r.raise_for_status()
            return r.json()
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"抓取失败 {url}: {last}")


def atomic_write_json(obj, path: Path):
    """先写临时文件再原子替换（宁旧勿坏）"""
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    tmp.replace(path)


def _stored_release(path: Path) -> str:
    """产物文件里记录的 release；缺失/损坏当不新鲜（模块级：新鲜度判定
    与发布索引提示两处共用）"""
    try:
        return str(json.loads(path.read_text(encoding="utf-8"))
                   .get("release") or "")
    except Exception:  # noqa: BLE001
        return ""


def _fetch_one_hero(sess, passphrase, hero_id, hero_cn, id2name, release, out_path):
    """单英雄取数解密归一化落盘；成功返回 True（失败只告警不抛）。

    归一化与写盘也纳入 try（20261130 数据健壮性案）：任何一步异常都按
    该英雄失败处理，旧文件保留（宁旧勿坏）——半截产物不得覆盖可用缓存。"""
    try:
        body = get_json(sess, f"{BASE}/public/hero-payloads/{hero_id}.json")
        if not isinstance(body, str):
            raise ValueError("响应体不是带引号 Base64 串")
        plaintext = decrypt_payload(body, passphrase)
        payload = json.loads(plaintext.decode("utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("明文不是 JSON 对象")
        doc = {"schema": 1, "release": release,
               "fetched_at": datetime.date.today().isoformat(),
               "hero_id": int(hero_id), "hero_cn": hero_cn}
        doc.update(normalize_payload(payload, id2name))
        atomic_write_json(doc, out_path)
    except Exception as e:  # noqa: BLE001 —— 异常文本不含口令
        print(f"[STRATEGY] [FAIL] hero {hero_id}: {e}", flush=True)
        return False
    return True


def main():
    ap = argparse.ArgumentParser(description="抓取第三方套路数据（海克斯大乱斗一图流公开接口）")
    ap.add_argument("--hero", type=int, metavar="KEY",
                    help="只跑一个英雄（Riot champion key），打印摘要")
    ap.add_argument("--force", action="store_true",
                    help="忽略同 release 跳过，强制重抓")
    args = ap.parse_args()

    sess = requests.Session()
    sess.headers.update(HEADERS)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    index_path = OUT_DIR / "index.json"

    release = ""
    try:
        cfg = get_json(sess, CONFIG_URL)
        release = str(((cfg or {}).get("cachePolicy") or {}).get("release") or "")
    except Exception as e:  # noqa: BLE001
        print(f"[STRATEGY] [ABORT] runtime_config 抓取失败: {e}")
        sys.exit(1)
    if not release:
        print("[STRATEGY] [ABORT] runtime_config 无 cachePolicy.release（疑似改版）")
        sys.exit(1)

    # ── 新鲜度双状态（明文部分与套路正文分开判断；未 --force 才算新鲜） ──
    # 明文新鲜 = hextechs 与 associations 两文件 release 都匹配（20261130
    # 数据健壮性案：只看单文件时，associations 损坏/缺席而目录尚新会被
    # 判"新鲜"，关联点评从此不再刷新）
    public_fresh = (_stored_release(OUT_DIR / "hextechs.json") == release
                    and _stored_release(OUT_DIR / "associations.json") == release)
    full_fresh = _stored_release(index_path) == release
    passphrase = (os.environ.get(KEY_ENV) or "").strip()

    # 同 release 已是最新：无口令只看明文部分；有口令两者都齐才退。
    # --hero 单英雄调试不走此短路（要按 core 索引现抓，不受全局新鲜度影响）
    if args.hero is None and not args.force and public_fresh \
            and (full_fresh or not passphrase):
        if passphrase:
            print(f"[STRATEGY] 已是最新（release {release}），跳过刷新")
        else:
            print("[STRATEGY] 已是最新（明文部分）")
        return

    # core：heroes/hextechs/hextechAssociations
    try:
        core = get_json(sess, f"{BASE}/public/core/releases/{release}.json")
        data = (core or {}).get("data") or {}
        heroes = data.get("heroes") or []
        hextechs = data.get("hextechs") or []
        assoc_list = data.get("hextechAssociations") or []
    except Exception as e:  # noqa: BLE001
        print(f"[STRATEGY] [ABORT] core 抓取失败: {e}")
        sys.exit(1)
    if not heroes or not hextechs:
        print("[STRATEGY] [ABORT] core 缺 heroes/hextechs（疑似改版）")
        sys.exit(1)

    # 索引表：id 转换逐条安全（上游脏值只丢该条不崩整轮）；空英雄名不入
    # id2cn——它同时是 payload 落盘的 hero_cn 与发布索引 heroes 的键，
    # 空串键会让下游 lookup 与 index 出现幽灵条目
    id2name = {}
    for h in hextechs:
        if not (isinstance(h, dict) and h.get("name")):
            continue
        hid = _to_int(h.get("id"))
        name = str(h["name"]).strip()
        if hid is not None and name:
            id2name.setdefault(hid, name)
    id2cn = {}
    for h in heroes:
        if not isinstance(h, dict):
            continue
        hid = _to_int(h.get("hero_id"))
        cn = str(h.get("name") or "").strip()
        if hid is not None and cn:
            id2cn[hid] = cn

    today = datetime.date.today().isoformat()

    # ── --hero：单英雄调试路径，只取该英雄 payload 并打印摘要 ──
    if args.hero is not None:
        if not passphrase:
            print(f"[STRATEGY] 未配置 {KEY_ENV}，跳过套路数据刷新（纯可选数据源）")
            return
        if args.hero not in id2cn:
            print(f"[STRATEGY] [ABORT] hero {args.hero} 不在 core heroes")
            sys.exit(1)
        ok = _fetch_one_hero(sess, passphrase, args.hero, id2cn[args.hero],
                             id2name, release, OUT_DIR / f"{args.hero}.json")
        if not ok:
            sys.exit(1)
        doc = json.loads((OUT_DIR / f"{args.hero}.json").read_text(encoding="utf-8"))
        print(f"[STRATEGY] [OK] 英雄 {args.hero} {id2cn[args.hero]}: "
              f"{len(doc['strategies'])} 套路 / {len(doc['linkages'])} 联动 / "
              f"解析不到名 {len(doc['dropped_augment_ids'])} 个")
        return

    # ── 明文部分（任何情况下都更新：官方描述 + 关联点评不依赖口令，
    #    不配口令的用户也要拿到最新海克斯目录 → 白名单重生成可用） ──
    # 73 个关联详情：只取 heroRatings（其余字段一律不读）。
    # attempted/failed 计数喂发布门（阈值见 ASSOC_FAIL_ABORT_RATIO）
    hero_ratings = {}
    assoc_attempted = assoc_failed = 0
    for j, ent in enumerate(assoc_list, 1):
        if not isinstance(ent, dict):
            continue
        hid = _to_int(ent.get("hid"))
        hex_name = id2name.get(hid) if hid is not None else None
        if not hex_name:
            continue
        assoc_attempted += 1
        try:
            detail = get_json(sess, f"{BASE}/public/hextech-associations/{hid}.json")
            time.sleep(SLEEP)
        except Exception as e:  # noqa: BLE001 —— 单个关联失败只告警计数
            assoc_failed += 1
            print(f"[STRATEGY] [WARN] 关联 {hid} 抓取失败: {e}", flush=True)
            continue
        for r in (detail or {}).get("heroRatings") or []:
            rid = _to_int(r.get("heroId")) if isinstance(r, dict) else None
            cn = id2cn.get(rid) if rid is not None else None
            if not cn:
                continue
            hero_ratings.setdefault(cn, []).append({
                "name": hex_name,
                "rating": str(r.get("rating") or ""),
                "remark": strip_bold(r.get("remark") or ""),
            })
        if j % 20 == 0 or j == len(assoc_list):
            print(f"[STRATEGY] 关联详情 [{j}/{len(assoc_list)}]", flush=True)

    # 发布门：失败率超阈值视为上游半残，中止发布——hextechs/associations
    # 都不覆盖（宁旧勿坏，稍后重跑）
    if not assoc_publish_ok(assoc_attempted, assoc_failed):
        print(f"[STRATEGY] [ABORT] 关联点评失败 {assoc_failed}/{assoc_attempted}"
              f" 超过阈值 {ASSOC_FAIL_ABORT_RATIO:.0%}，中止发布（保留旧缓存）")
        sys.exit(1)

    # ── hextechs.json：目录表（不存 rank_stats/胜率字段） ──
    # role_groups/effect_groups ← core 的 roleGroupCodes/effectGroupCodes
    # （camelCase→snake_case 直转；缺省条目上游就没有这两个键，落空列表）
    table = {}
    for h in hextechs:
        if not (isinstance(h, dict) and h.get("name")):
            continue
        hid = _to_int(h.get("id"))
        if hid is None:
            continue
        name = str(h["name"]).strip()
        if not name or name in table:
            continue
        # tooltip 也走 html_to_plain（20261130 数据健壮性案）：官方描述回退
        # 会拿 tooltip 兜底，富文本标签不清洗会原样进模型上下文
        table[name] = {"id": hid,
                       "rarity": h.get("rarity"),
                       "status": str(h.get("status") or ""),
                       "tooltip": html_to_plain(h.get("tooltip") or ""),
                       "description_plain": html_to_plain(h.get("description") or ""),
                       "role_groups": list(h.get("roleGroupCodes") or []),
                       "effect_groups": list(h.get("effectGroupCodes") or [])}
    atomic_write_json({"schema": 1, "release": release, "fetched_at": today,
                       "hextechs": table}, OUT_DIR / "hextechs.json")
    atomic_write_json({"schema": 1, "release": release, "fetched_at": today,
                       "hero_ratings": hero_ratings},
                      OUT_DIR / "associations.json")

    # 无口令：明文部分已更新完毕，套路正文（需解密）跳过且不动旧缓存
    if not passphrase:
        print(f"[STRATEGY] 未配置 {KEY_ENV}：明文部分（海克斯目录/关联点评）"
              f"已更新，套路正文跳过")
        if index_path.exists():
            stale = _stored_release(index_path)
            if stale != release:
                print(f"[STRATEGY] 套路缓存停留在 release {stale or '未知'}，"
                      f"配置口令后可更新")
        return

    # ── 全量：逐英雄取 payload（有口令才走；同 release 已有文件的英雄跳过，
    # 断点续爬）。done_ids 只记「本 release 确认成功」的英雄——旧 release
    # 残留文件不得混进发布索引（契约：index 只含本次成功拿到 payload 的英雄） ──
    success, failed, done_ids = 0, [], set()
    for i, hero_id in enumerate(sorted(id2cn), 1):
        out_path = OUT_DIR / f"{hero_id}.json"
        if not args.force and out_path.exists():
            try:
                old = json.loads(out_path.read_text(encoding="utf-8"))
                if str(old.get("release")) == release:
                    success += 1
                    done_ids.add(hero_id)
                    continue
            except Exception:  # noqa: BLE001 —— 坏文件当没有，重抓
                pass
        if _fetch_one_hero(sess, passphrase, hero_id, id2cn[hero_id],
                           id2name, release, out_path):
            success += 1
            done_ids.add(hero_id)
            time.sleep(SLEEP)
        else:
            failed.append(hero_id)
        if i % 20 == 0 or i == len(id2cn):
            print(f"[STRATEGY] [{i}/{len(id2cn)}] 成功 {success} / 失败 {len(failed)}",
                  flush=True)

    # ── 发布门：成功英雄数不足则不写 index（不发布），退出码 1 ──
    print(f"\n[STRATEGY] 校验: {success}/{len(id2cn)} 英雄 / "
          f"{len(table)} 海克斯 / {len(assoc_list)} 关联 / "
          f"失败 {[h for h in failed][:8]}"
          + (f" 等 {len(failed)} 个" if len(failed) > 8 else ""))
    if success < MIN_HEROES_PUBLISH:
        print(f"[STRATEGY] [ABORT] 成功英雄 {success} < {MIN_HEROES_PUBLISH}，"
              f"不发布 index（保留旧缓存，稍后重跑续爬）")
        sys.exit(1)
    atomic_write_json({"schema": 1, "release": release, "fetched_at": today,
                       "source": SOURCE_TAG,
                       "heroes": {id2cn[hid]: hid
                                  for hid in sorted(done_ids)}},
                      index_path)
    print(f"[STRATEGY] [OK] 已发布 {index_path}（release {release}）")


if __name__ == "__main__":
    main()
