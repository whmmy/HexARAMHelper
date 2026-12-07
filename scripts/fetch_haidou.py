#!/usr/bin/env python
"""海斗数据站全量出装事实抓取（版本出装事实主数据源：OP.GG → 海斗一图流）

上游（实测 2026-12-07，站点 version 16.23 / dataDate 2026-12-02）：
  base = https://haidou.zhishitft.cn ，纯静态明文 JSON，无 gzip，带 ETag/Last-Modified。
  只允许对该域名发普通 GET（不跟随重定向，3xx 按失败处理）；禁止访问
  license.zhishitft.cn；浏览器 UA；请求间隔 ≥0.3s；超时 30s；
  单请求最多重试 3 次（线性退避 2s/4s/6s）。

数据链（5 类路径 → 本地缓存，供运行时知识库加载器读取）：
  data/index.json                  173 英雄 index（schemaVersion/site/guides）
  data/special-plays/index.json    特殊玩法 index（entries[].slug，约 109）
  data/resources/augments.json     海克斯目录 {id: {id,name,rarity,icon}}，约 256
  data/heroes/{slug}.json          每英雄全量出装事实（builds 1~7 套，98KB~400KB）
  data/special-plays/{slug}.json   每英雄特殊玩法

缓存布局契约（加载器按此读取；文件内容一律存上游原文字节，不重新格式化；UTF-8。
唯一例外 index.json：顶层附加 "_fetched_at": "YYYY-MM-DD"（最近一次全量抓取
日期，跨天即触发全量重抓），需重序列化）：
  data/cache/haidou/index.json                 ← data/index.json 原样 + _fetched_at
  data/cache/haidou/special_plays/index.json   ← data/special-plays/index.json 原样
  data/cache/haidou/special_plays/{slug}.json  ← data/special-plays/{slug}.json 原样
  data/cache/haidou/heroes/{slug}.json         ← data/heroes/{slug}.json 原样
  data/cache/haidou/resources/augments.json    ← data/resources/augments.json 原样

行为（宁旧勿坏）：
  - 增量（与 fetch_opgg_builds「当日已有即跳过」同口径）：site.version +
    site.dataDate 都与远端一致、且本地 _fetched_at 是今天，三者齐备（且未给
    --force / --dry-run）→ 打印「已是最新」，1 个请求退出，不写任何盘。
    每天第一次运行全量，当天后续运行只发 1 个请求。站方对特殊玩法等内容的
    人工维护没有独立时间戳，只能按「跨天必全量」兜住（否则版本号/数据日期
    不变的日子里增量短路会永不更新）。--force / --dry-run 仍强制全量。
  - 全量：先全部下载进 data/cache/haidou.staging/，全部通过校验后才换入
    （旧目录 → haidou.bak/，暂存 → haidou/，确认就位后删 .bak；换入任一步
    失败都保证旧缓存可用）。任何英雄/玩法文件重试后仍失败、或校验不过 →
    整体失败非零退出，旧缓存原样保留，暂存清掉。

校验门槛（不过即整体失败）：index.guides ≥160；英雄文件成功 ≥160 且每个
hero.slug 与请求 slug 一致；special-plays entries ≥50；augments ≥200。

「海斗为主」口径（与加载器同口径，见 is_primary）：该英雄 builds ≥2 套，
或出现在 special-plays index 的 entries 里；否则「默认数据、回退 OP.GG」。

安全语义：下载数据是不可信输入——只解析 JSON（json.loads），绝不执行其中
任何内容；slug 过白名单正则防路径穿越；--base 指向别处时同样只当文本下载。

用法:
    uv run python scripts/fetch_haidou.py                # 增量/全量抓取 → data/cache/haidou
    uv run python scripts/fetch_haidou.py --force        # 忽略增量跳过，强制全量
    uv run python scripts/fetch_haidou.py --dry-run      # 全量下载+校验，不换入
    uv run python scripts/fetch_haidou.py --out <dir> --base <url>   # 测试用
"""
import argparse
import datetime
import json
import re
import shutil
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from hexa.config import DATA_DIR

BASE = "https://haidou.zhishitft.cn"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
HEADERS = {"User-Agent": UA, "Accept": "application/json"}
TIMEOUT = 30            # 单请求超时（秒）
MAX_RETRIES = 3         # 单请求最多重试 3 次（首次 + 3 次重试 = 4 次尝试）
BACKOFF = 2.0           # 线性退避：第 n 次失败等 BACKOFF×n 秒（2s/4s/6s）
MIN_INTERVAL = 0.3      # 请求间隔下限（秒）
FORBIDDEN_HOSTS = {"license.zhishitft.cn"}   # 上游红线：绝不访问
SLUG_RE = re.compile(r"^[A-Za-z0-9_-]+$")    # slug 白名单：防 index 注入路径穿越

# 校验门槛（宁旧勿坏——不过门槛不换入；当前实况 173/109/256，门槛留余量）
MIN_GUIDES = 160        # index.guides 条数下限
MIN_HERO_DOCS = 160     # 英雄文件成功数下限
MIN_SP_ENTRIES = 50     # special-plays entries 条数下限
MIN_AUGMENTS = 200      # augments 条数下限


# ── 纯逻辑（不联网、不读盘，便于离线断言）──────────────────────────────

def needs_full_refresh(local_index, remote_index, today: str) -> bool:
    """增量判断（纯函数；与 fetch_opgg_builds「当日已有即跳过」同口径）：
    只有「远端与本地 site.version 一致 + site.dataDate 一致 + 本地
    _fetched_at（最近一次全量抓取日期）== today」三者同时成立才 False
    （跳过全量，只发 1 个请求）；其余一律 True。
    _fetched_at != today 这一刀兜住站方人工维护的更新：特殊玩法没有独立
    时间戳，版本号/数据日期不变的日子里只有「跨天必全量」能追上它。
    本地为 None / 解析残缺 / 远端 site 字段缺失 → True（防 None==None 误判）。"""
    if not isinstance(local_index, dict) or not isinstance(remote_index, dict):
        return True
    lsite = local_index.get("site")
    rsite = remote_index.get("site")
    if not isinstance(lsite, dict) or not isinstance(rsite, dict):
        return True
    ver, ddate = rsite.get("version"), rsite.get("dataDate")
    if not ver or not ddate:
        return True
    if local_index.get("_fetched_at") != today:
        return True
    return not (lsite.get("version") == ver and lsite.get("dataDate") == ddate)


def is_primary(hero_doc, has_special_plays) -> bool:
    """「海斗为主」判断（与加载器同口径，改一处必须同步另一处）：
    该英雄 builds ≥2 套流派（海斗自成多方案主源），或该英雄出现在
    special-plays index 的 entries 里（有特殊玩法收录）→ 海斗为主；
    否则该英雄在海斗只有单套默认数据 → 「默认数据、回退 OP.GG」。"""
    builds = (hero_doc or {}).get("builds")
    n = len(builds) if isinstance(builds, list) else 0
    return n >= 2 or bool(has_special_plays)


def validate_snapshot(index, sp_index, hero_docs, augments) -> list:
    """校验门槛（纯函数）：返回错误列表，空列表 = 通过。
    hero_docs: [(请求的 slug, 解析后的英雄 doc), ...]"""
    errors = []
    guides = index.get("guides") if isinstance(index, dict) else None
    n_guides = len(guides) if isinstance(guides, list) else 0
    if n_guides < MIN_GUIDES:
        errors.append(f"index.guides 仅 {n_guides} 条（要求 ≥{MIN_GUIDES}），疑似上游改版")
    entries = sp_index.get("entries") if isinstance(sp_index, dict) else None
    n_entries = len(entries) if isinstance(entries, list) else 0
    if n_entries < MIN_SP_ENTRIES:
        errors.append(f"special-plays entries 仅 {n_entries} 条（要求 ≥{MIN_SP_ENTRIES}）")
    n_augs = len(augments) if isinstance(augments, dict) else 0
    if n_augs < MIN_AUGMENTS:
        errors.append(f"augments 仅 {n_augs} 条（要求 ≥{MIN_AUGMENTS}）")
    if len(hero_docs) < MIN_HERO_DOCS:
        errors.append(f"英雄文件成功 {len(hero_docs)} 个（要求 ≥{MIN_HERO_DOCS}）")
    for slug, doc in hero_docs:
        got = ((doc or {}).get("hero") or {}).get("slug")
        if got != slug:
            errors.append(f"hero.slug 不一致: 请求 {slug!r}，文档 {got!r}")
    return errors


# ── 网络层（只发普通 GET）─────────────────────────────────────────────

class Fetcher:
    """域名白名单 + 浏览器 UA + ≥0.3s 间隔 + 重试退避 + 请求计数。"""

    def __init__(self, base: str):
        self.base = base.rstrip("/")
        self.host = urlparse(self.base).netloc
        if not self.host:
            raise ValueError(f"--base 非法: {base}")
        self.sess = requests.Session()
        self.sess.headers.update(HEADERS)
        self.count = 0
        self._last = 0.0

    def _url(self, path: str) -> str:
        url = f"{self.base}/{path.lstrip('/')}"
        p = urlparse(url)
        if p.scheme not in ("http", "https") or p.netloc != self.host:
            raise ValueError(f"URL 越界（只允许 {self.host}）: {url}")
        if p.netloc.lower() in FORBIDDEN_HOSTS:
            raise ValueError(f"禁访域名: {url}")
        return url

    def get(self, path: str) -> bytes:
        """GET 一条路径，返回响应原始字节（存缓存 = 上游原文）；失败重试退避。
        不跟随重定向（allow_redirects=False）：跟随 30x 会绕过 _url 的域名
        白名单（红线），因此 3xx 按失败处理且不重试——重定向是确定性响应，
        重试只会得到同一个 Location。"""
        url = self._url(path)
        last = None
        for attempt in range(MAX_RETRIES + 1):   # 首次 + 最多重试 3 次
            if self.count:                       # 请求间隔 ≥0.3s（扣除已耗时间）
                wait = MIN_INTERVAL - (time.monotonic() - self._last)
                if wait > 0:
                    time.sleep(wait)
            self.count += 1
            self._last = time.monotonic()
            try:
                r = self.sess.get(url, timeout=TIMEOUT, allow_redirects=False)
            except Exception as e:  # noqa: BLE001 —— 网络/超时类失败：退避重试
                last = e
                if attempt < MAX_RETRIES:
                    delay = BACKOFF * (attempt + 1)
                    print(f"[RETRY] {path} 第 {attempt + 1} 次失败: {e}，"
                          f"{delay:.0f}s 后重试", flush=True)
                    time.sleep(delay)
                continue
            if 300 <= r.status_code < 400:
                raise RuntimeError(f"意外的重定向 {r.status_code} → "
                                   f"{r.headers.get('Location')}（不跟随不重试）: {url}")
            try:
                r.raise_for_status()
            except Exception as e:  # noqa: BLE001 —— 4xx/5xx：退避重试
                last = e
                if attempt < MAX_RETRIES:
                    delay = BACKOFF * (attempt + 1)
                    print(f"[RETRY] {path} 第 {attempt + 1} 次失败: {e}，"
                          f"{delay:.0f}s 后重试", flush=True)
                    time.sleep(delay)
                continue
            return r.content
        raise RuntimeError(f"抓取失败（已重试 {MAX_RETRIES} 次）{url}: {last}")


# ── 磁盘层 ────────────────────────────────────────────────────────────

def write_stamped_index(index: dict, path: Path, today: str):
    """缓存 index = 上游原文 + 顶层 _fetched_at（YYYY-MM-DD，语义 =「最近一次
    全量抓取日期」，是当天增量短路的前提之一，只在全量落盘时写）。
    json.loads 保留键序，重序列化后其余内容与上游顺序一致；仅此文件需重序列化。"""
    stamped = dict(index)
    stamped["_fetched_at"] = today
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(stamped, ensure_ascii=False, indent=1),
                    encoding="utf-8")


def swap_in(out_dir: Path, staging: Path):
    """换入：旧目录 → .bak，暂存 → 正式，确认就位后删 .bak。
    换入任何一步失败都要保证旧缓存仍可用（尽力回滚，回滚不了就把旧数据留在
    .bak 并如实上报路径）。"""
    bak = Path(str(out_dir) + ".bak")
    if bak.exists():
        shutil.rmtree(bak)      # 上次换入中断的残留；当前正式目录才是活缓存
    had_old = out_dir.exists()
    if had_old:
        out_dir.rename(bak)
    try:
        staging.rename(out_dir)
        for probe in ("index.json", "heroes", "special_plays/index.json",
                      "resources/augments.json"):
            if not (out_dir / probe).exists():
                raise RuntimeError(f"换入后缺失 {probe}")
    except Exception as e:  # noqa: BLE001
        if out_dir.exists():
            shutil.rmtree(out_dir, ignore_errors=True)   # 撤掉不完整的换入
        if had_old and bak.exists() and not out_dir.exists():
            bak.rename(out_dir)  # 旧缓存复位
            print(f"[ROLLBACK] 已恢复旧缓存 {out_dir}", flush=True)
        elif bak.exists():
            print(f"[ROLLBACK] 旧缓存保留在 {bak}（请手动移回 {out_dir}）",
                  flush=True)
        raise
    shutil.rmtree(bak, ignore_errors=True)


# ── 主流程 ────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(
        description="海斗数据站出装事实抓取 → data/cache/haidou（布局契约见模块 docstring）")
    ap.add_argument("--force", action="store_true", help="忽略增量跳过，强制全量")
    ap.add_argument("--dry-run", action="store_true",
                    help="强制全量下载+校验，打印摘要后删暂存，不换入")
    ap.add_argument("--out", default=str(DATA_DIR / "cache" / "haidou"),
                    help="缓存目录（默认 data/cache/haidou，测试用）")
    ap.add_argument("--base", default=BASE, help="站点根（默认正式站，测试用）")
    args = ap.parse_args()
    out_dir = Path(args.out)
    today = datetime.date.today().isoformat()
    index_path = out_dir / "index.json"
    staging = Path(str(out_dir) + ".staging")

    fetcher = Fetcher(args.base)

    # ① 远端 index：增量的唯一探针。失败即整体失败——此时没动过任何目录。
    try:
        remote_raw = fetcher.get("data/index.json")
        remote_index = json.loads(remote_raw.decode("utf-8"))
    except Exception as e:  # noqa: BLE001
        print(f"[ABORT] data/index.json 拉取/解析失败: {e}", flush=True)
        print(f"共 {fetcher.count} 个请求")
        sys.exit(1)

    # ② 增量短路：版本+数据日期一致且今日已全量 → 1 个请求退出，不写盘
    local_index = None
    if index_path.exists():
        try:
            local_index = json.loads(index_path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            print("[WARN] 本地 index.json 损坏/不可解析，走全量重抓", flush=True)
    if (not args.force and not args.dry_run
            and not needs_full_refresh(local_index, remote_index, today)):
        # 新口径下走到这里意味着本地 _fetched_at 必然已是今天（今天刚全量过），
        # 无任何内容需要写——活缓存一个字节都不碰（避免盘满/中断留下截断的
        # index，加载器判为无缓存导致全部英雄静默回退 OP.GG）。
        rsite = remote_index.get("site", {})
        print(f"[OK] 已是最新（版本 {rsite.get('version')} / "
              f"数据日期 {rsite.get('dataDate')}，今日已全量）")
        print(f"共 {fetcher.count} 个请求")
        return

    # ③ 全量：先入暂存目录（成功拉到 index 之后才建，失败时一个目录都不留）
    if staging.exists():
        shutil.rmtree(staging)   # 上次中断残留
    staging.mkdir(parents=True)

    def fail(msg: str):
        print(f"[FAIL] {msg}", flush=True)
        failures.append(msg)

    failures = []

    # index 本体（带 _fetched_at）先入暂存
    write_stamped_index(remote_index, staging / "index.json", today)

    # ④ 结构性前置：special-plays index + augments。两者是校验门槛的输入，
    #   任一失败必然整体失败——立即放弃，不再白跑 173 个英雄。
    sp_index, sp_slugs = {}, []
    try:
        raw = fetcher.get("data/special-plays/index.json")
        sp_index = json.loads(raw.decode("utf-8"))
        (staging / "special_plays").mkdir(parents=True, exist_ok=True)
        (staging / "special_plays" / "index.json").write_bytes(raw)
        sp_slugs = [e["slug"] for e in (sp_index.get("entries") or [])
                    if isinstance(e, dict) and isinstance(e.get("slug"), str)]
    except Exception as e:  # noqa: BLE001
        fail(f"special-plays/index: {e}")
    augments = {}
    try:
        raw = fetcher.get("data/resources/augments.json")
        augments = json.loads(raw.decode("utf-8"))
        (staging / "resources").mkdir(parents=True, exist_ok=True)
        (staging / "resources" / "augments.json").write_bytes(raw)
    except Exception as e:  # noqa: BLE001
        fail(f"resources/augments.json: {e}")
    if failures:
        print(f"[ABORT] 结构性前置失败 {len(failures)} 项 "
              f"（special-plays index / augments）—— 立即放弃，不再下载英雄，"
              f"旧缓存原样保留，清理暂存")
        shutil.rmtree(staging, ignore_errors=True)
        print(f"共 {fetcher.count} 个请求")
        sys.exit(1)

    # ⑤ 英雄全量：下载 → json 解析 → 写入暂存（原文字节）；失败记账不中断，
    #   结束统一整体失败（宁旧勿坏）。每 20 个英雄打一行进度。
    guides = remote_index.get("guides") if isinstance(remote_index, dict) else []
    slugs = [g["slug"] for g in (guides or [])
             if isinstance(g, dict) and isinstance(g.get("slug"), str)]
    heroes_dir = staging / "heroes"
    heroes_dir.mkdir(parents=True, exist_ok=True)
    hero_docs = []
    for i, slug in enumerate(slugs, 1):
        if not SLUG_RE.match(slug):
            fail(f"heroes: slug 非法（防路径穿越）: {slug!r}")
            continue
        try:
            raw = fetcher.get(f"data/heroes/{slug}.json")
            doc = json.loads(raw.decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            fail(f"heroes/{slug}: {e}")
            continue
        (heroes_dir / f"{slug}.json").write_bytes(raw)
        hero_docs.append((slug, doc))
        if i % 20 == 0 or i == len(slugs):
            print(f"[{i}/{len(slugs)}] 英雄已下载 {len(hero_docs)} / 失败 {len(failures)}",
                  flush=True)

    # ⑥ 特殊玩法逐英雄文件（只需原样落盘；解析失败不拦——校验门槛不要求它可解析）
    sp_dir = staging / "special_plays"
    sp_dir.mkdir(parents=True, exist_ok=True)
    for i, slug in enumerate(sp_slugs, 1):
        if not SLUG_RE.match(slug):
            fail(f"special-plays: slug 非法（防路径穿越）: {slug!r}")
            continue
        try:
            raw = fetcher.get(f"data/special-plays/{slug}.json")
        except Exception as e:  # noqa: BLE001
            fail(f"special-plays/{slug}: {e}")
            continue
        (sp_dir / f"{slug}.json").write_bytes(raw)
        if i % 20 == 0 or i == len(sp_slugs):
            print(f"[{i}/{len(sp_slugs)}] 特殊玩法已下载 {i} / 失败 {len(failures)}",
                  flush=True)

    # ⑦ 校验门槛：不过即整体失败，旧缓存原样保留，暂存清掉
    errors = validate_snapshot(remote_index, sp_index, hero_docs, augments)
    if failures or errors:
        for e in errors:
            print(f"[GATE] {e}", flush=True)
        print(f"[ABORT] 下载/解析失败 {len(failures)} 项 + 校验不过 {len(errors)} 条"
              f" —— 本次整体失败，旧缓存原样保留，清理暂存")
        shutil.rmtree(staging, ignore_errors=True)
        print(f"共 {fetcher.count} 个请求")
        sys.exit(1)

    # ⑧ 摘要（主源/回退口径见 is_primary）
    sp_slug_set = set(sp_slugs)
    primary = sum(1 for slug, doc in hero_docs if is_primary(doc, slug in sp_slug_set))
    fallback = len(hero_docs) - primary
    rsite = remote_index.get("site", {})
    print("\n── 摘要 ──")
    print(f"版本: {rsite.get('version')} / 数据日期: {rsite.get('dataDate')}")
    print(f"英雄: {len(hero_docs)} / 特殊玩法英雄: {len(sp_slug_set)}")
    print(f"海斗为主: {primary} / 默认数据回退 OP.GG: {fallback}")

    # ⑨ 落盘：dry-run 删暂存不换入；否则换入（任一步失败保旧缓存）
    if args.dry_run:
        print("[DRY-RUN] 校验通过，不换入，删除暂存目录")
        shutil.rmtree(staging, ignore_errors=True)
        print(f"共 {fetcher.count} 个请求")
        return
    try:
        swap_in(out_dir, staging)
    except Exception as e:  # noqa: BLE001
        print(f"[ABORT] 换入失败: {e}", flush=True)
        print(f"共 {fetcher.count} 个请求")
        sys.exit(1)
    print(f"[OK] 缓存就位: {out_dir}")
    print(f"共 {fetcher.count} 个请求")


if __name__ == "__main__":
    main()
