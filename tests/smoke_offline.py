"""离线冒烟测试：mock 驱动 P0~P2 全链路（无 LCU / 无游戏 / 无网络）

覆盖：
1. KnowledgeBase 加载与查询（含 173 英雄 OP.GG builds / 语义标签接口）
2. RulesEngine：current_path / OP.GG 出门装+联动 / OP.GG 高频下一件候选 /
   小件合成 / 海克斯时刻评级
3. GameSession 全生命周期：选人→加载→对局→出门装状态机→死亡触发→
   敌方关键装/KDA 触发→结束重置（含秒退重开）+ AI 精修 serial 防旧覆新
   + 满六神装替换建议（卖X换Y差价 / 替换预告 / AI 候选对选优）
   + 军师提示滚动列表（阵容缺口/敌方缺口反向/顺逆风/攒钱/替换提醒，
   去重节流+保留上限）+ 攒钱决策（攒大件 vs 买小件阈值分支）
   + 成型度对比（playerlist 六神装进度 x/6+装备估值/敌我分组/深拷贝/
   无快照占位）+ F9 撤销最近记账（revoke_latest_augment）
4. PhaseMachine 状态转换（含 dodge_requeue 与断连事件）
5. DetectorCore 迟滞状态机 + Layout 坐标 + 鼠标落点映射
6. AI 引擎（FakeClient）：System2 生成/幻觉过滤/规则降级/预算与间隔守门/
   System1 防幻觉/复盘日志
10. 点击链丢弃诊断（rect_miss/no_hex_evidence/reroll_no_evidence 限频上
    报+timeline 留痕）+ LogRedirector tee 文件留档（2026-09-29 台账复发案）
11. 点击链黑匣子：clicks 终点记录随复盘落盘（环形上限/纯点击局 flush 门）
    + 定格截图 capture_sink 落库 + 补扫 crop 透传（2026-09-29 二阶段）
12. 轮次记账闸门：成功记账登记 round_id，同轮后续点击=游玩点击不入台账
    （20261012 赏金猎人案：选卡后窗口期幻影记账）
13. 描述自举：卡面原文描述 OCR 写回知识库（持久化/覆写取新）+ 进评级
    prompt 且声明冲突时以描述为准（20261013 大法师误标案）
14. 稳定性批修：is_elevated 恒 False（wt NameError）/Live 轮询单帧异常
    不杀线程/overlay 刷新链防断/settings 原子写+损坏备份/DEFAULTS 漂移键/
    kb 损坏 JSON 不崩启动/OCR 失败可重试/钩子回调零 print/C1 描述贯通
    System2/C2 刷新数据按钮（20261013 盘点案）
15. runes 落库探针（§6 复核）：extract_players 有/无 runes 字段与
    id>100000 启发式/JSONL 落盘字段齐+局号递增/探针炸不影响 _poll_once
    快照主链/summarize 脚本对样例 exit 0
16. 选人期 System2 预派发（ctx 提前案）：阵容锁定即预生成/开局同键复用
    零新增调用/键归一（ally 含我口径）/骰子换人失效重派/开局未就绪照旧
    派发或在途等待/reset 重排不串局/纯规则模式零调用/预生成计入预算
17. 升级型海克斯局内联动（升级联动案 20261013）：is_upgrade+前缀双保险
    判定/升级型记账恰好一次事件式刷新（event 绕开 periodic min_interval）/
    军师纯事实提示/非升级型零触发/同轮防重复/撤销后台账与状态一致/
    出门装在屏不覆盖/AI 模式 System1 派发+serial 回写
18. 提示语优化（20261013 开局定调案）：识别等待态纠错指引单源 theme
    （UI 契约 6b）/评级理由带先验位次（kb 统计直出非语义表）/
    ChampionContext.briefing 开局定调（AI 生成+校验截断+降级威胁/缺口
    事实句+KIND_CTX 推送同 key 去重+System1 prompt 消费）
19. 上局回顾面板（20261013 回顾面板案）：复盘 JSON 局终落盘早已存在但
    玩家看不到——数据准备纯函数对完整/缺字段/类型异常样例不炸且字段
    映射正确/latest_review_path 按 mtime 选最新/load_review 坏 JSON 安全
    None/真局落盘读回渲染吻合（落盘格式零改动）/主窗口 card_frame 接线
20. P3 杂项（20261013）：启动延迟 60s 自动刷新可被取消（挂起中取消不
    执行/重复 schedule 不叠加/退出 finally 与手动入口取消挂起，手动按
    钮行为不变）+ 起飞提示计数进 ui_state（触发 1/2→2/2 封顶→换局归
    零）+ 主窗口 AI 仪表区渲染接线
21. 海克斯先验数据流水线（N6 断链修复案 20261020）：上游抓取脚本
    纯逻辑离线断言（目录解析/rank 稠密自检/等级内序号/校验门槛/原子
    写 BOM+CRLF）+ 刷新任务体入链且派生在其后 + 设置面板数据面板
    纳入先验抓取日期黄标监控
22. 海克斯阶级全链路（N1 20261019）：卡框色环 HSV 探针三档+垃圾画面
    拒判（合成定标 fixture，阈值定标自真机 41 点击帧+48 激活整帧）/
    记账链 tier_src 来源标注（ocr/prior）+round_id 入账/kb.augment_tier
    直查查空稳/台账行先验标注+轮序号 round_id 直读/System1 上下文
    「已选【棱彩】」数据直出（快照行+评级头行+引擎透传）/app 记账链接线
23. 复盘结果维度+本局账本（N4 20261019）：eog 终局块双 schema 容错解析
    （身份不命中/坏包 None）/KDA·召唤师名·累计金钱·装备变更时刻随快照
    采集落盘（官方终局块优先）/拿不到结果复盘照常落盘且不落键（data_
    stall·秒退跳过获取）/账本对账纯函数（出门装听劝/海克斯同轮基准+
    精修合并/出装窗口采纳/分均经济）+旧文件缺新键占位不炸/主窗口
    『上局账本』卡接线
24. overlay/轮询工程债（N8 20261020）：内容签名涵盖全部可见面（漏加=
    隐性冻结，逐字段敏感度断言）/ui_state 无关键不触发重绘/500ms 轮询
    走签名跳过+keepalive 接线源级守卫/PhaseMachine 失败两路径（进程不
    在·连着取不到 phase）共用指数退避梯且复位/LCU _io_lock 互斥（可重
    入+并发 _request 串行化探针）
25. 修复批回归（20261020）：海克斯白名单=榜单∪标签库并集（默认+兜底
    双装载路径吃进并集全集、差集名过校验/路线票/防放宽）/替换精修守卫
    比对改写前快照（M2）/
    去重帧不占号在屏号回包仍认领（L10）/官方终局块后台回填线程
    （M6：立即返回·join 后断言·不回流会话态·文件被删放弃）/账本
    窗口锚与末条 opening（M3/M5）/nearest_recorded 读取端复用（L8）/
    浮窗签名提交时序+台账轮次直出+主窗卡片滚动画布（源级）
26. 海斗出装主源（海斗为主案 20261207）：海斗出装事实只读加载器
    （index/guides 归一化 / is_primary 单流派且无特玩回退 OP.GG 口径 /
    胜率选取率装载剥离 / 名字校验丢弃计数）+ kb 叠加装载与来源接口
    （无缓存行为与现状一致，builds_patch/fetched 仍只反映 OP.GG）+
    冒烟海斗隔离基线（先于模块级 kb 构造 set_dir）+ System2 接入（[31]
    《海斗出装事实》块 / 铁律 1/2/6 措辞与铁律 7 联动规则按源拼接 /
    核心三件锚门放行特玩推荐出装 / rule_context 海斗流派分支与特玩联动 /
    同源同参）+ 规则引擎来源标注文案（海斗/OP.GG 按 build_source_label
    标注，OP.GG 英雄产出逐字节不变）
27. 刷新链接海斗 + 双源新鲜度展示（海斗为主案 20261207）：刷新任务体
    jobs 首位入链 fetch_haidou.py + 启动日志海斗段 + 主窗出装磁贴改
    「出装数据」且明细双源文案 + 设置面板海斗出装行 + data_freshness
    海斗新键与双龄口径（无缓存缺省 / 夹具全量 / 黄标盯本地抓取日期，
    与站点数据日期展示口径互斥）
28. 海斗抓取脚本离线断言（海斗为主案 20261207）：fetch_haidou.py 纯逻辑
    与守卫层零网络咬住（needs_full_refresh 增量三分量 / is_primary 与
    加载器 8 组合同口径 / validate_snapshot 门槛与 slug 一致 / 禁访域名
    ·重定向不跟随·4xx 重试 4 次·slug 白名单（Session.get 打桩） /
    盖章写盘+swap_in 换入与回滚 / .gitignore 缓存目录守卫）

运行: uv run python tests/smoke_offline.py   （全绿 exit 0）
"""
import sys
import time
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hexa.ai.client import UsageStats
from hexa.ai.engine import (AIDecisionEngine, KIND_CTX, KIND_NEXT,
                            KIND_OPENING, KIND_RANKS, RuleDecisionEngine)
from hexa.core.game_state import GameSession
from hexa.core.live_api import LivePoller, LiveSnapshot, PlayerInfo
from hexa.core.lcu import PhaseMachine
from hexa.core.mouse_ledger import CardLedger, MouseLedger
from hexa.core.rules_engine import (RulesEngine, SwapCandidate, ThreatProfile,
                                    is_full_build)
from hexa.core.screen_detect import (DEFAULT_LAYOUT_169, DetectorCore, Layout,
                                     card_tier_from_crop, capture_region,
                                     is_fullscreen_cover, point_in_rect)
from hexa.knowledge.kb import KnowledgeBase

# 复盘日志隔离：GameSession 局终落盘按 BASE_DIR 定位 log/games/，
# 测试进程统一指到临时目录（测试结束自动清理），不再污染真实日志。
# 两处都要改：落盘读 game_state 的模块副本，[6b] 断言读 hexa.config。
import atexit
import shutil
import tempfile

import hexa.config as _config
import hexa.core.game_state as _game_state

_SMOKE_BASE = Path(tempfile.mkdtemp(prefix="hexaram_smoke_"))
_config.BASE_DIR = _SMOKE_BASE
_game_state.BASE_DIR = _SMOKE_BASE
atexit.register(shutil.rmtree, _SMOKE_BASE, ignore_errors=True)

# 套路数据隔离基线（套路接入案 20261130）：开发机可能带着真实
# data/cache/strategies/ 缓存（官方目录描述/联动备注），而 T2 起官方描述
# 回退、T3 起《套路参考》块都读这份缓存——若不隔离，凡走 _fmt_augments/
# 《套路参考》的既有测试结果将取决于「本机有没有缓存」，冒烟失去可复现
# 性。这里建一个空临时目录作为全部既有测试的默认套路数据目录：runner
# 第一行 set_dir 切入；需要套路 fixture 的测试自行 set_dir 注入自己的
# 临时目录，finally 切回本基线（不是 reset()——那会回到真实缓存目录，
# 重新引入机器差异）。目录本体内不放任何 fixture 文件。
_SMOKE_STRAT_DIR = Path(tempfile.mkdtemp(prefix="hexaram_smoke_strat_base_"))
atexit.register(shutil.rmtree, _SMOKE_STRAT_DIR, ignore_errors=True)

# 海斗数据隔离基线（海斗为主案 20261207）：并行开发正往真实 data/cache/
# haidou/ 写缓存，开发机也可能带着它——而海斗与套路不同：知识库是**构造时
# 一次性读入**海斗出装事实（套路懒加载、可在 runner 第一行再切，海斗不行），
# 凡「本机有没有缓存」都会改变 kb 的出装事实与 [OK] 行计数，冒烟失去可复
# 现性。因此必须在本文件模块级 kb = KnowledgeBase() 之前建空临时目录并
# set_dir：模块级 kb 与各测试构造的 KnowledgeBase() 默认都指向空基线；第
# 26 节需要的海斗夹具自行 set_dir 注入自己的临时目录，finally 切回本基线
# （不是 reset()——那会回到真实缓存目录，重新引入机器差异）。runner 入口
# 第一行再 set_dir 一次（防前一个测试泄漏）。目录本体内不放任何文件。
_SMOKE_HAIDOU_DIR = Path(tempfile.mkdtemp(prefix="hexaram_smoke_haidou_base_"))
atexit.register(shutil.rmtree, _SMOKE_HAIDOU_DIR, ignore_errors=True)

from hexa.knowledge import haidou as _haidou_base
_haidou_base.set_dir(_SMOKE_HAIDOU_DIR)

PASS, FAIL = [], []


def check(name, cond, detail=""):
    if cond:
        PASS.append(name)
        print(f"  ✅ {name}")
    else:
        FAIL.append(name)
        print(f"  ❌ {name} {detail}")


# ── 测试用公共对象 ────────────────────────────────────────────────

kb = KnowledgeBase()
rules = RulesEngine(kb)

# 用真实存在的海克斯名做台账测试（"心之刚"是计划示例名，不在当前名单，
# 联动逻辑单独用直调测试覆盖）
REAL_AUG = sorted(kb.augment_names)[0]


def make_snap(my_hero_en="Annie", my_items=None, dead=False, enemy_items=None,
              enemy_kda=(0, 0, 0), my_team="ORDER", my_gold=0,
              my_kda=None, summoner="", total_gold=0.0):
    """my_kda/summoner/total_gold（N4 复盘结果维度 20261019）：快照侧
    me 条目直出字段的测试注入口；缺省 (2,0,3)/""/0 与旧调用行为一致。"""
    k0, d0, a0 = my_kda if my_kda is not None else (2, 0, 3)
    snap = LiveSnapshot(ts=time.time(), ok=True)
    snap.my_champion_en = my_hero_en
    snap.my_champion = kb.champion_cn(my_hero_en) or my_hero_en
    snap.my_is_dead = dead
    snap.my_current_gold = my_gold
    snap.my_total_gold = total_gold
    snap.my_kills, snap.my_deaths, snap.my_assists = k0, d0, a0
    snap.my_summoner = summoner
    snap.my_items = [{"name": n, "count": 1} for n in (my_items or [])]
    snap.players.append(PlayerInfo(
        champion=snap.my_champion, champion_en=my_hero_en, team=my_team,
        items=snap.my_items, kills=k0, deaths=d0, assists=a0))
    snap.players.append(PlayerInfo(
        champion="盲僧", champion_en="LeeSin", team="CHAOS",
        items=[{"name": n, "count": 1} for n in (enemy_items or [])],
        kills=enemy_kda[0], deaths=enemy_kda[1], assists=enemy_kda[2]))
    for cn in ("黑暗之女", "九尾妖狐", "皎月女神"):  # 3 个 AP 英雄做威胁画像
        snap.players.append(PlayerInfo(champion=cn, champion_en="", team="CHAOS"))
    return snap


def full_snap(my_hero_en, my_rows, foe_rows, my_items=None, my_gold=0):
    """5v5 快照构造器（军师/顺逆风测试用）。

    my_rows: [(中文名, k, d, a), ...] 我方 5 人（首位=我，配 my_items）
    foe_rows: [(中文名, k, d, a, [装备名]), ...] 敌方 5 人
    """
    snap = LiveSnapshot(ts=time.time(), ok=True)
    snap.my_champion_en = my_hero_en
    snap.my_champion = kb.champion_cn(my_hero_en) or my_hero_en
    snap.my_current_gold = my_gold
    snap.my_items = [{"name": n, "count": 1} for n in (my_items or [])]
    cn0, k0, d0, a0 = my_rows[0]
    snap.players.append(PlayerInfo(
        champion=snap.my_champion, champion_en=my_hero_en, team="ORDER",
        items=snap.my_items, kills=k0, deaths=d0, assists=a0))
    for cn, k, d, a in my_rows[1:]:
        snap.players.append(PlayerInfo(champion=cn, champion_en="",
                                       team="ORDER", kills=k, deaths=d,
                                       assists=a))
    for cn, k, d, a, items in foe_rows:
        snap.players.append(PlayerInfo(
            champion=cn, champion_en="", team="CHAOS",
            items=[{"name": n, "count": 1} for n in (items or [])],
            kills=k, deaths=d, assists=a))
    return snap


# ── 1. KnowledgeBase ─────────────────────────────────────────────

def test_kb():
    print("\n[1] KnowledgeBase")
    check("173 英雄先验", len(kb.hero_augments) == 173, f"got {len(kb.hero_augments)}")
    # 数量随上游版本池走（20261020 N6 数据刷新案：上游 aramgg.com 16.20 池
    # 每英雄 126 条、唯一名 211；旧资产 2026-09-25 为 228）。断言口径：
    # 上量级 + 无占位名，不锚死具体数字。
    check("海克斯名单（剔除 ？？？ 占位后 200+，N6 刷新案）",
          len(kb.augment_names) >= 200 and len(kb.augment_names) < 300
          and "？？？" not in kb.augment_names,
          f"got {len(kb.augment_names)}")
    # ---- 白名单并集语义（20261020 海克斯白名单案）：gen_augment_names
    #      取「榜单(CSV) ∪ 标签库(augments.json 键)」并集——CSV 是英雄×
    #      海克斯胜率榜，只收录有胜率统计的条目，新海克斯/低出场率条目
    #      长期缺席；标签库键才是库内全集事实源。校验机制（逐字精确
    #      匹配）不变，防放宽断言同组在列。
    import csv as _csv
    import json as _json_kb
    import tempfile as _tmpmod
    root_kb = Path(__file__).resolve().parent.parent
    tags = _json_kb.loads(
        (root_kb / "hexa" / "knowledge" / "augments.json")
        .read_text(encoding="utf-8")).get("augments", {})
    csv_names = set()
    with open(root_kb / "data" / "hero_augments.csv",
              encoding="utf-8-sig") as f:
        reader = _csv.reader(f)
        next(reader, None)   # 表头（与 gen_champ_profile 同口径）
        for row in reader:
            if len(row) >= 6 and row[5].strip():
                csv_names.add(row[5].strip())
    union = {k.strip() for k in tags if k.strip()} | csv_names
    asset = _json_kb.loads(
        (root_kb / "hexa" / "knowledge" / "augment_names.json")
        .read_text(encoding="utf-8"))
    check("白名单资产⊇榜单∪标签库并集（T2 增套路源后只增不删：真实海克斯名不被挤出）",
          set(asset.get("names", [])) >= union
          and asset.get("count") == len(asset.get("names", [])),
          f"asset={len(asset.get('names', []))} union={len(union)}")
    # 严格等式（套路接入案 20261130 收紧回等式断言）：运行时白名单 =
    # (CSV ∪ 标签库) ∪ 资产文件名单，而资产名单 ⊇ CSV ∪ 标签库（上一
    # 断言），故运行时白名单恰好等于资产文件名单 = 并集 ∪ 套路源启用名
    # （hextechs.json status==enabled 且非 GoH_ 占位名，占位名案同口径）。
    # 套路源缓存缺席（本机未跑 fetch_strategies）时此等式无事实可对，
    # 按通过处理并注明跳过——资产本身不依赖套路源存在。
    ht_path = root_kb / "data" / "cache" / "strategies" / "hextechs.json"
    if ht_path.exists():
        ht = _json_kb.loads(ht_path.read_text(encoding="utf-8")).get(
            "hextechs") or {}
        enabled = {n for n, e in ht.items()
                   if isinstance(e, dict) and e.get("status") == "enabled"
                   and not n.startswith("GoH_")}
        check("白名单资产==并集∪套路启用名（严格等式，套路接入案 20261130）",
              set(asset.get("names", [])) == union | enabled,
              f"asset独有={sorted(set(asset.get('names', [])) - (union | enabled))[:5]} "
              f"等式右侧独有={sorted((union | enabled) - set(asset.get('names', [])))[:5]}")
    else:
        check("白名单资产==并集∪套路启用名（严格等式，套路接入案 20261130）",
              True, "无套路源缓存，跳过")
    # 兜底装载路径（CSV 缺席 → augment_names.json 兜底）：运行时白名单
    # = 标签库 ∪ 资产文件名单，两环都 ⊆ 资产名单（等式成立的原因见上），
    # 故用严格等式咬死装载端——上一轮曾放松成 ⊇ 超集，装载端漏并集照样
    # 绿（超集断言失去「只改资产不落装载端时默认路径即红」的拦截力）
    nocsv_dir = Path(_tmpmod.mkdtemp(prefix="hexaram_smoke_nocsv_"))
    atexit.register(shutil.rmtree, nocsv_dir, ignore_errors=True)
    kb_nocsv = KnowledgeBase(data_dir=nocsv_dir)
    diff_sample = ["虚空冲刺", "升级：雪球", "魄罗之王的弹跳", "坚若磐石",
                   "坚韧"]
    check("兜底装载==资产名单（严格等式）且差集样例全过 valid_augment",
          kb_nocsv.augment_names == set(asset.get("names", []))
          and all(kb_nocsv.valid_augment(n) for n in union),
          f"nocsv={len(kb_nocsv.augment_names)} "
          f"asset={len(asset.get('names', []))}")
    check("差集样例逐名 valid（虚空冲刺/升级：雪球/魄罗之王的弹跳/"
          "坚若磐石/坚韧）",
          all(kb_nocsv.valid_augment(n) for n in diff_sample),
          str([n for n in diff_sample if not kb_nocsv.valid_augment(n)]))
    # 默认装载路径（CSV 在场 = app 唯一运行形态）同样严格等于资产名单——
    # kb 装载端生效点（_load_augment_tags 尾部并入标签库键 + T2 套路源
    # 产物并集）由此咬死：只改资产不落装载端时，本断言即红（H1 返工案
    # 20261020，曾因只有兜底路径断言而 839 全绿漏网；套路接入案
    # 20261130 收回被放松的超集断言，理由同上）
    check("默认装载（CSV 在场）==资产名单（严格等式）且差集样例全过 valid_augment",
          kb.augment_names == set(asset.get("names", []))
          and all(kb.valid_augment(n) for n in diff_sample),
          f"default={len(kb.augment_names)} "
          f"asset={len(asset.get('names', []))} "
          f"diff_fail={[n for n in diff_sample if not kb.valid_augment(n)]}")
    check("校验边界不放宽：陌生名拒绝/占位符不入集（默认与兜底双路径）",
          not kb_nocsv.valid_augment("不存在的海克斯XYZ")
          and "？？？" not in kb_nocsv.augment_names
          and not kb.valid_augment("不存在的海克斯XYZ")
          and "？？？" not in kb.augment_names)
    check("装备库加载", len(kb.items) > 250, f"got {len(kb.items)}")
    check("DD 版本号", kb.dd_version.startswith("16."), kb.dd_version)
    # 峡谷/大乱斗商店买不到的模式专属件不入库（推荐出去 = 幻觉）
    check("竞技场专属装备已剔除",
          all(n not in kb.items for n in
              ("飞升护符", "黑洞护手", "兰德里的苦楚", "传说级战士装备")),
          str([n for n in ("飞升护符", "黑洞护手", "兰德里的苦楚")
               if n in kb.items]))
    check("乱斗同名条目不压峡谷价",
          kb.items.get("放血者的诅咒", {}).get("gold") == 2900,
          str(kb.items.get("放血者的诅咒", {}).get("gold")))
    # 按图可买性（"11"=峡谷 / "12"=大乱斗；KIWI 件(77xxx)虽被 DD 标 map12，
    # 真机商店没有 → 不入库，麦瑞德裂血手套 即此类）
    check("按图可买性接口",
          not kb.valid_item("麦瑞德裂血手套")
          and kb.item_available("无尽之刃", "11")
          and kb.item_available("无尽之刃", "12")
          and not kb.item_available("麦瑞德裂血手套", "")
          and not kb.item_available("不存在的装备", "11")
          and kb.item_available("无尽之刃", "")  # 空图=宽松兜底
          and not kb.item_available("魔切", "11"),  # 自动升级件不可直购，不推荐
          "")
    # 虚空献祭案 2026-09-29：海斗任务合成件（升级祭献/提亚马特任务等海克斯
    # 解锁，商店货架没有）——DD 标 map12 可买，守卫摘除可买地图；库内保留
    # （任务合成后会上身，台账/幻觉校验/卖价要用）。大乱斗货架真卖的专属
    # 件（救生索/幽魂弯刀/毁坏仪式，带 from 合成链）不误伤
    check("任务合成件入库但不可推荐",
          all(kb.valid_item(n) for n in
              ("虚空献祭", "终极九头蛇", "沃格勒特的巫师帽"))
          and not kb.item_available("虚空献祭", "12")
          and not kb.item_available("虚空献祭", "")
          and not kb.item_available("终极九头蛇", "12")
          and not kb.item_available("沃格勒特的巫师帽", "12"), "")
    check("大乱斗货架专属件不受任务件守卫误伤",
          all(kb.item_available(n, "12")
              for n in ("救生索", "幽魂弯刀", "毁坏仪式")), "")
    check("拼音搜索", kb.search_hero("ayjm") == (["暗裔剑魔"], True))
    check("英中转换", kb.champion_cn("Aatrox") == "暗裔剑魔")
    check("英雄校验模糊", kb.validate_hero("剑魔") == "暗裔剑魔")
    top = kb.top_augments("暗裔剑魔", 10)
    check("海克斯 top 查询", len(top) == 10 and all(kb.valid_augment(a) for a in top))

    # P1：OP.GG builds 接入
    check("173 英雄 builds", len(kb.builds) == 173, f"got {len(kb.builds)}")
    check("builds 版本", kb.builds_patch.startswith("16."), kb.builds_patch)
    pool = kb.core_item_pool("暗裔剑魔")
    check("核心装池非空", len(pool) >= 5, str(pool[:3]))
    check("核心装池全真实", all(kb.valid_item(n) for n in pool))
    combos = kb.starter_combos("暗裔剑魔")
    check("出门装组合", len(combos) >= 1 and all(kb.valid_item(n)
                                                for c in combos for n in c))
    skill = kb.skill_advice("暗裔剑魔")
    check("加点建议", bool(skill["priority"]) and len(skill["order"]) >= 10,
          str(skill["priority"]))
    boots = kb.boots_options("暗裔剑魔")
    check("鞋子选项", len(boots) >= 1 and kb.valid_item(boots[0][0]))
    # 语义标签接口（库缺失时返回空 dict 不报错）
    check("标签接口安全", isinstance(kb.augment_tag_info(REAL_AUG), dict))


# ── 2. RulesEngine ───────────────────────────────────────────────

def test_rules():
    print("\n[2] RulesEngine")
    check("空输入路线未定", rules.infer_current_path([], []) == "")
    check("AD 装备推断", rules.infer_current_path(["无尽之刃"], []) == "ad")
    check("AP 装备推断", rules.infer_current_path(["灭世者的死亡之帽", "爆裂魔杖"], []) == "ap")
    check("坦克装备推断", rules.infer_current_path(["日炎圣盾"], []) == "tank")
    check("海克斯偏移(心之刚示例)",
          rules.infer_current_path(["巨人腰带"], ["心之刚"]) == "tank")
    # 白名单并集名投路线票（20261020 白名单案）：仅标签库收录的差集名
    # 带 path_bias 照常数据直出参与投票；bias=none 的位移型不投
    check("海克斯偏移（标签库差集名 坚若磐石→tank / 虚空冲刺 bias=none 不投）",
          rules.infer_current_path([], ["坚若磐石"]) == "tank"
          and rules.infer_current_path([], ["虚空冲刺"]) == "")

    # 出门装：OP.GG starter 优先（P1 升级），手工池补足，全部真实装备
    cands = rules.opening_candidates("黑暗之女")  # Annie=ap
    check("出门装三选", len(cands) == 3, str([c.name for c in cands]))
    check("出门装 OP.GG 优先", cands[0].name ==
          kb.starter_combos("黑暗之女")[0][0], str([c.name for c in cands]))
    check("出门装全真实", all(kb.valid_item(c.name) for c in cands))
    check("出门装带价格", all(c.price > 0 for c in cands))
    # 心之刚联动（计划验收场景：拿到心之刚 → 巨人腰带，联动置顶）
    cands = rules.opening_candidates("暗裔剑魔", first_augment="心之刚")
    check("心之刚→巨人腰带联动置顶", cands[0].name == "巨人腰带",
          str([c.name for c in cands]))
    check("联动候选全部真实装备", all(kb.valid_item(c.name) for c in cands))

    # 下一件：OP.GG 高频池 + 路线约束 + 抗性放行
    threat = ThreatProfile(ap_count=3, ad_count=1)
    cands = rules.next_item_candidates(["爆裂魔杖"], "ap", threat, hero="黑暗之女")
    check("下一件三选", len(cands) == 3, str([c.name for c in cands]))
    check("下一件候选全真实", all(kb.valid_item(c.name) for c in cands))
    opgg = set(kb.core_item_pool("黑暗之女"))
    got = {c.name for c in rules.next_item_candidates(
        ["爆裂魔杖"], "ap", ThreatProfile(), hero="黑暗之女", limit=6)}
    check("AP 下一件 OP.GG 高频主导", len(got & opgg) >= 3,
          f"{sorted(got)} vs pool {sorted(opgg)[:6]}")
    # AD 路线不串 AP 主线件（抗性件除外）
    ad_cands = rules.next_item_candidates(["多兰之刃"], "ad", ThreatProfile(),
                                          hero="暗裔剑魔", limit=6)
    bad = [c.name for c in ad_cands
           if kb.item_path_bias(c.name) not in ("ad", "tank", None)]
    check("AD 候选不串 AP 主线", not bad, str(bad))
    # 抗性件语义（真机回归 20260927：AD 小丑被"对面物伤多"推护甲装）
    # 输出位（ap/ad）：候选只来自 OP.GG 池，敌方构成不再往里塞抗性件，
    # 带抗性的输出件（如中娅）理由也不挂"补护甲/补魔抗"误导文案
    tp = ThreatProfile(ap_count=3)
    cands2 = rules.next_item_candidates(["爆裂魔杖"], "ap", tp, hero="黑暗之女",
                                        limit=20)
    misleading = [c.name for c in cands2
                  if "补魔抗" in c.reason or "补护甲" in c.reason]
    check("输出位不推抗性装不挂误导文案",
          not misleading and all(kb.item_available(c.name, "12")
                                 for c in cands2), str(misleading))
    # 坦克位：敌方物伤多 → 抗性件池照常开放且加权
    opgg_pool_t = set(kb.core_item_pool("暗裔剑魔"))
    cands3 = rules.next_item_candidates(["巨人腰带"], "tank",
                                        ThreatProfile(ad_count=4),
                                        hero="暗裔剑魔", limit=10)
    check("坦克位对抗物伤推护甲",
          any("Armor" in kb.items.get(c.name, {}).get("tags", [])
              for c in cands3), str([c.name for c in cands3][:5]))

    # v4.3 核心线优先（用户验收 20260927：先出自己流派的核心三件套，
    # 敌方阵容是后续调整）。16.21 1028 重抓后小丑 AD 组合（收集者线）
    # 重新进 OP.GG 池 → ad 请求 bias 投票选回 AD 核心线，回退路径由
    # 该数据态覆盖过（此前 ad 组合消失时曾正确回退 OP.GG 首组）——
    # 与剑魔 20260929 重抓案同型：断言跟随数据，投票机制不变。
    seq = rules.build_sequence([], "ad", ThreatProfile(), hero="恶魔小丑")
    check("小丑16.21 ad线回投AD核心组",
          [c.name for c in seq] == ["收集者", "电震涡流剑", "无尽之刃"]
          and all("核心装" in c.reason for c in seq),
          str([(c.name, c.reason) for c in seq]))
    seq_ap = rules.build_sequence([], "ap", ThreatProfile(), hero="恶魔小丑")
    check("小丑AP切法系核心线",
          seq_ap and seq_ap[0].name == "黯炎火炬"
          and "兰德里的折磨" in [c.name for c in seq_ap],
          str([c.name for c in seq_ap]))
    seq_j = rules.build_sequence([], "ad", ThreatProfile(), hero="暗裔剑魔")
    # 2026-09-29 重抓后 OP.GG 剑魔第一线为 锯齿短匕·狂妄 开局（4 件全
    # ad bias，票数压过 星蚀·焚天·死亡之舞 的 3 票）
    check("剑魔爆杀流核心线", seq_j and seq_j[0].name == "锯齿短匕",
          str([c.name for c in seq_j]))
    seq2 = rules.build_sequence(["黯炎火炬"], "ap", ThreatProfile(),
                                hero="恶魔小丑")
    check("核心线跳过已拥有", seq2 and seq2[0].name == "兰德里的折磨",
          str([c.name for c in seq2]))
    # 按当前地图过滤（真机回归：峡谷局曾推出 KIWI 专属 麦瑞德裂血手套）
    tp_ad = ThreatProfile(ad_count=4)
    got11 = {c.name for c in rules.next_item_candidates(
        ["多兰之刃"], "ad", tp_ad, hero="恶魔小丑", limit=30, game_map="11")}
    got12 = {c.name for c in rules.next_item_candidates(
        ["多兰之刃"], "ad", tp_ad, hero="恶魔小丑", limit=30, game_map="12")}
    check("峡谷局不推乱斗/KIWI 专属件",
          "麦瑞德裂血手套" not in got11
          and all(kb.item_available(n, "11") for n in got11),
          str(sorted(got11)[:8]))
    check("大乱斗局不推峡谷专属件",
          all(kb.item_available(n, "12") for n in got12),
          str(sorted(got12 - got11)[:8]))
    # 虚空献祭案 2026-09-29：任务合成件混进 System2 方案池也必须被
    # item_available 拦下（真机曾把它推成主线②"还差4956"，
    # 商店里根本搜不到）
    seq_task = rules.build_sequence(
        [], "tank", ThreatProfile(), hero="曙光女神", game_map="12",
        pool=["虚空献祭", "钢铁烈阳之匣", "石像鬼石板甲"])
    check("任务合成件不进主线（方案池过滤）",
          seq_task and seq_task[0].name == "钢铁烈阳之匣"
          and "虚空献祭" not in [c.name for c in seq_task],
          str([c.name for c in seq_task]))

    # 小件合成：爆裂魔杖 → 某个 AP 传说件
    target, note = rules.component_advice(["爆裂魔杖"], "ap")
    check("小件合成建议存在", target is not None, note)
    check("合成目标路线一致", target and kb.item_path_bias(target) == "ap", str(target))

    # 回归 2026-09-27 真机：心之钢已买出、身上第二件巨人腰带——旧版按 into
    # 数据序把已拥有的心之钢又顶回推荐①位；现在目标排除已拥有且优先对齐
    # 推荐序列（腰带往正在攒的坦克核心件合）
    mine_t = ["心之钢", "巨人腰带"]
    seq_t = rules.build_sequence(mine_t, "tank", ThreatProfile(), hero="曙光女神")
    check("坦克核心线排除已拥有心之钢",
          "心之钢" not in [c.name for c in seq_t], str([c.name for c in seq_t]))
    target_t, note_t = rules.component_advice(mine_t, "tank", game_map="12",
                                              prefer=[c.name for c in seq_t])
    check("腰带不再往已拥有的心之钢合",
          target_t and target_t != "心之钢", note_t)
    # 20261015 数据刷新案：16.20 OP.GG 日女坦克线（无终恨意/荆棘之甲/败魔）
    # 合成链均不含巨人腰带，对齐分支无从命中，回落同路线腰带合成件——断言
    # 改为"命中推荐序列，或回落件确由腰带合成且路线一致"，不再钉具体件名
    in_seq = target_t in [c.name for c in seq_t]
    from_belt = "1011" in (kb.items.get(target_t, {}).get("from") or [])
    check("腰带目标对齐推荐序列（或回落同路线腰带件）",
          target_t and (in_seq or (from_belt
                                   and kb.item_path_bias(target_t) == "tank")),
          f"{target_t} in_seq={in_seq} from_belt={from_belt}")
    tgt_pre, note_pre = rules.component_advice(
        ["巨人腰带"], "tank", game_map="12", prefer=["原生质护带"])
    check("prefer 序列命中即直接置顶",
          tgt_pre == "原生质护带" and "与当前路线一致" in note_pre,
          (tgt_pre, note_pre))
    target_f, _ = rules.component_advice(mine_t, "tank", game_map="12")
    check("数据序兜底同样排除已拥有",
          target_f and target_f != "心之钢", str(target_f))

    # 防御件让位核心（真机 2026-09-29 小火龙案：长剑→饮魔刀置顶压过未成型
    # 核心三件套——"哪怕对面 AP 多也应先出核心"）。坦克/战士与核心已成型
    # 者不退让；让位时返回 (None, 提示语)，由 GameSession 降级为附注行。
    # 威胁给"魔抗优先"使防御件排到合成候选首位（双抗均衡时进攻向小件
    # 会先胜出，让位分支不触发——那是另一条正确路径）
    tp_mr = ThreatProfile(ap_count=3, ad_count=1)
    tgt_def, note_def = rules.component_advice(["长剑"], "ad",
                                               hero="炽炎雏龙", threat=tp_mr)
    check("输出英雄核心未成型：防御合成让位核心（饮魔刀）",
          tgt_def is None and "核心优先" in note_def and "饮魔刀" in note_def,
          (tgt_def, note_def))
    tgt_off, _ = rules.component_advice(["考尔菲德的战锤"], "ad",
                                        hero="炽炎雏龙", threat=tp_mr)
    check("进攻向合成不退让（照常置顶）",
          tgt_off is not None, str(tgt_off))
    tgt_tk, _ = rules.component_advice(["巨人腰带"], "tank",
                                       hero="曙光女神", threat=tp_mr)
    check("坦克防御合成不退让（防御件本就是主线）",
          tgt_tk is not None, str(tgt_tk))
    line_sm = kb.core_build_line("炽炎雏龙", "ad")
    tgt_done, _ = rules.component_advice(["长剑"] + line_sm, "ad",
                                         hero="炽炎雏龙", threat=tp_mr)
    check("核心已成型恢复防御置顶", tgt_done is not None, str(tgt_done))

    # 威胁画像：敌方英雄 + 装备扫描
    tp = rules.threat_profile(
        ["九尾妖狐", "皎月女神", "黑暗之女", "盲僧", "众星之子"],
        [PlayerInfo(champion="盲僧", items=[{"name": "荆棘之甲", "count": 1}])])
    check("AP 数统计", tp.ap_count == 4, str(tp.ap_count))
    # 4 AP = 九尾妖狐/皎月女神/黑暗之女/众星之子（皎月女神经画像特例
    # 修正为 ap，辅助按 Support 标签归 ap；盲僧物伤+荆棘之甲坦票重≥2
    # → 只计坦克，退出物伤计数）
    check("治疗识别", tp.healers == ["众星之子"])
    check("敌方关键装扫描", tp.key_items and tp.key_items[0]["item"] == "荆棘之甲")
    tp_multi = ThreatProfile(key_items=[
        {"champion": "a", "item": "荆棘之甲", "note": ""},
        {"champion": "b", "item": "中娅沙漏", "note": ""},
        {"champion": "c", "item": "莫雷洛秘典", "note": ""},
        {"champion": "d", "item": "兰顿之兆", "note": ""}])
    check("威胁摘要关键装取前3件去重（原只显示第一件）",
          "关键装:荆棘之甲/中娅沙漏/莫雷洛秘典" in tp_multi.summary(),
          tp_multi.summary())

    # 伤害类型按实际出装推断（装备覆盖英雄默认）：女枪默认 AD，出 AP 传说件按法伤计
    tp_ap = rules.threat_profile(
        ["赏金猎人"],
        [PlayerInfo(champion="赏金猎人",
                    items=[{"name": "灭世者的死亡之帽", "count": 1},
                           {"name": "虚空之杖", "count": 1}])])
    check("女枪 AP 出装按法伤计",
          tp_ap.ap_count == 1 and tp_ap.ad_count == 0, tp_ap.summary())
    # 单小件证据不足，仍按英雄默认（防早期误翻转）
    tp_early = rules.threat_profile(
        ["赏金猎人"],
        [PlayerInfo(champion="赏金猎人", items=[{"name": "增幅典籍", "count": 1}])])
    check("单小件不推翻默认路线",
          tp_early.ad_count == 1 and tp_early.ap_count == 0, tp_early.summary())

    # 坦克出装退出伤害威胁计数（真机 2026-09-28 木木局泰坦案）：泰坦底板
    # damage=ap+is_tank，全出坦装（坦克票重≥2）时只计坦克不计法伤——
    # 否则 ap_count 凑到 3 误触发"补魔抗"建议
    tp_tank = rules.threat_profile(
        ["深海泰坦", "迅捷斥候", "灰烬驱魔人"],
        [PlayerInfo(champion="深海泰坦",
                    items=[{"name": "日炎圣盾", "count": 1},
                           {"name": "荆棘之甲", "count": 1}])])
    check("坦装泰坦只计坦克不计法伤",
          tp_tank.ap_count == 2 and tp_tank.tank_count == 1, tp_tank.summary())
    # 对比：泰坦出 AP 传说件（法伤票重≥2）时仍按法伤计（底板+出装双证）
    tp_ap_naut = rules.threat_profile(
        ["深海泰坦"],
        [PlayerInfo(champion="深海泰坦",
                    items=[{"name": "灭世者的死亡之帽", "count": 1}])])
    check("泰坦出法伤装仍计法伤",
          tp_ap_naut.ap_count == 1 and tp_ap_naut.tank_count == 1,
          tp_ap_naut.summary())
    # 坦克底板无实证不计伤害（泰坦案口径推广到名字先验，2026-09-29 小火龙
    # 局祖安狂人案）：底板 ap+is_tank 早期无出装时双计 法伤+坦克，法伤×3
    # 实为×2；≥2 票重的非坦出装才允许坦克计回伤害侧
    tp_mundo = rules.threat_profile(["祖安狂人", "发条魔灵"])
    check("坦克底板无出装实证只计坦克不计法伤",
          tp_mundo.ap_count == 1 and tp_mundo.tank_count == 1,
          tp_mundo.summary())
    tp_mundo_ap = rules.threat_profile(
        ["祖安狂人"],
        [PlayerInfo(champion="祖安狂人",
                    items=[{"name": "灭世者的死亡之帽", "count": 1}])])
    check("坦克出法伤传说件仍计法伤",
          tp_mundo_ap.ap_count == 1 and tp_mundo_ap.tank_count == 1,
          tp_mundo_ap.summary())

    # 威胁加权重定向（真机 2026-09-29 剑圣案）：人数打平时按装备估值定向、
    # 死亡来源破局——被谁砍死谁才是真威胁
    tp_fed = rules.threat_profile(
        ["无极剑圣", "迅捷斥候", "深海泰坦"],
        [PlayerInfo(champion="无极剑圣",
                    items=[{"name": "破败王者之刃", "count": 1},
                           {"name": "鬼索的狂暴之刃", "count": 1},
                           {"name": "暴食胫甲", "count": 1}]),
         PlayerInfo(champion="迅捷斥候",
                    items=[{"name": "增幅典籍", "count": 1}]),
         PlayerInfo(champion="深海泰坦",
                    items=[{"name": "日炎圣盾", "count": 1},
                           {"name": "荆棘之甲", "count": 1}])])
    check("估值按最终路线累计（坦线泰坦不入两侧）",
          tp_fed.ad_value >= 5000 and 0 < tp_fed.ap_value < tp_fed.ad_value,
          f"ad={tp_fed.ad_value:.0f} ap={tp_fed.ap_value:.0f}")
    check("champ_damage 逐敌登记（坦线记空串）",
          tp_fed.champ_damage == {"无极剑圣": "ad", "迅捷斥候": "ap",
                                  "深海泰坦": ""}, str(tp_fed.champ_damage))
    check("打平+估值悬殊→护甲优先",
          ThreatProfile(ap_count=2, ad_count=2, ap_value=3000,
                        ad_value=11000).resist_advice() == "护甲优先")
    tp_even = ThreatProfile(ap_count=2, ad_count=2,
                            ap_value=22100, ad_value=23850)
    check("估值接近（真机 7.5% 差）保持双抗均衡",
          tp_even.resist_advice() == "双抗均衡", tp_even.resist_advice())
    tp_even.killer_counts = {"无极剑圣": 3}
    tp_even.champ_damage = {"无极剑圣": "ad"}
    check("死亡实证（剑圣连杀×3）破平局→护甲优先",
          tp_even.resist_advice() == "护甲优先", tp_even.resist_advice())
    check("摘要显示死亡来源", "死于:无极剑圣×3" in tp_even.summary(),
          tp_even.summary())
    check("AP 击杀者反向加票",
          ThreatProfile(ap_count=2, ad_count=2,
                        champ_damage={"九尾妖狐": "ap"},
                        killer_counts={"九尾妖狐": 2}
                        ).resist_advice() == "魔抗优先")
    check("单杀1次视为噪音",
          ThreatProfile(ap_count=2, ad_count=2, ap_value=22100,
                        ad_value=23850, champ_damage={"九尾妖狐": "ap"},
                        killer_counts={"九尾妖狐": 1}
                        ).resist_advice() == "双抗均衡")
    check("坦线击杀者不映射方向",
          ThreatProfile(ap_count=2, ad_count=2, ap_value=22100,
                        ad_value=23850, champ_damage={"深海泰坦": ""},
                        killer_counts={"深海泰坦": 4}
                        ).resist_advice() == "双抗均衡")

    # 海克斯时刻评级（S/A/B 合成评分）
    top3 = kb.top_augments("暗裔剑魔", 3)
    ranks = rules.rank_augments("暗裔剑魔", top3)
    check("评级三项", len(ranks) == 3 and all(r["grade"] in "SABC" for r in ranks))
    check("榜首 S 档", ranks[0]["grade"] == "S", str(ranks[0]))
    offmeta = sorted(kb.augment_names - set(kb.top_augments("暗裔剑魔", 40)))[0]
    check("榜内但榜外(该英雄) C 档",
          rules.rank_augments("暗裔剑魔", [offmeta])[0]["grade"] == "C", offmeta)
    check("非库名 '?' 档", rules.rank_augments(
        "暗裔剑魔", ["不存在的海克斯名"])[0]["grade"] == "?")
    check("评级名字全真实", all(kb.valid_augment(r["name"]) for r in ranks))


# ── 3. GameSession 生命周期 ──────────────────────────────────────

def test_session():
    print("\n[3] GameSession 全生命周期")
    session = GameSession(kb, rules)

    # 选人
    session.on_champ_select({"ally": ["黑暗之女"], "enemy": [], "my_hero": "黑暗之女",
                             "source": "test"})
    check("选人阶段", session.stage == "champ_select")
    check("英雄跟随", session.my_hero == "黑暗之女")

    # 骰子换人 → 重新跟随
    session.on_champ_select({"ally": ["暗裔剑魔"], "enemy": [], "my_hero": "暗裔剑魔",
                             "source": "test"})
    check("换人跟随", session.my_hero == "暗裔剑魔")

    # 加载（阵容锁定）
    teams = {"ally": ["暗裔剑魔", "九尾妖狐", "皎月女神", "盲僧", "众星之子"],
             "enemy": ["黑暗之女", "狂暴之心", "放逐之刃", "诺克萨斯之手", "琴瑟仙女"],
             "my_hero": "暗裔剑魔", "source": "test"}
    session.on_game_start(teams)
    check("阵容锁定", len(session.ally) == 5 and len(session.enemy) == 5)
    check("威胁画像生成", session.threat and session.threat.ap_count >= 2,
          session.threat.summary() if session.threat else "None")
    session.on_in_progress()
    check("对局中", session.stage == "in_game")

    # 出门装状态机分支一：首个海克斯记账时未购装备 → 出门装三选
    snap = make_snap(my_hero_en="Aatrox", my_items=[])
    session.on_snapshot(snap)
    session.record_augment(REAL_AUG, tier="棱彩")
    check("首海克斯→出门装", session.suggestion and session.suggestion.kind == "opening",
          session.suggestion.render() if session.suggestion else "None")
    check("出门装三选项", len(session.suggestion.candidates) == 3)

    # 分支二 + 定时快照 diff（v4.2）：买到装备后（无死亡）签名变化即转入出装主线
    snap = make_snap(my_hero_en="Aatrox", my_items=["多兰之刃"])
    session.on_snapshot(snap)
    check("AD 路线推断", session.current_path == "ad", session.current_path)
    check("购装备后自动转主线(无死亡)", session.suggestion.kind == "next_items"
          and session.opening_state == "bypassed", session.suggestion.kind)
    seq1 = session.suggestion
    check("主线≥2件且带价格", len(seq1.candidates) >= 2
          and all(c.price > 0 for c in seq1.candidates),
          str([(c.name, c.price) for c in seq1.candidates]))
    # 相同快照 → 不重算（防刷新）；金币档变化 → 重算
    session.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["多兰之刃"]))
    check("快照无变化不刷新", session.suggestion is seq1)
    session.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["多兰之刃"], my_gold=4000))
    check("金币变化触发重算", session.suggestion is not seq1)
    text = session.suggestion.render()
    check("金币感知渲染", "金币 4000" in text and "可购买" in text, text.split(chr(10))[0])
    # 首件若可负担，"可购买"必须标在首件（防"先算钱后插入合成线"的顺序回归）
    first = session.suggestion.candidates[0]
    if first.price <= 4000:
        check("首件可购买标注", first.afford_note == "可购买",
              f"{first.name} {first.price}G -> {first.afford_note!r}")

    # 死亡（事件触发保留）→ 立即重算主线
    session.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["多兰之刃"], dead=True))
    check("死亡→重算主线", session.suggestion.kind == "next_items",
          session.suggestion.kind)

    # 小件合成优先呈现
    session.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["十字镐"]))
    session.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["十字镐"], dead=True))
    check("小件合成判断", session.suggestion.candidates[0].reason
          and ("合成" in session.suggestion.candidates[0].reason
               or "攒钱" in session.suggestion.candidates[0].reason),
          session.suggestion.candidates[0].reason)

    # 敌方关键装备触发
    session.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["十字镐"],
                                  enemy_items=["荆棘之甲"]))
    check("敌方关键装提示", session.suggestion and session.suggestion.kind == "event_note"
          and "荆棘之甲" in session.suggestion.render(),
          session.suggestion.render() if session.suggestion else "None")

    # 敌方 KDA 起飞触发（每局限 2 次）
    session.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["十字镐"],
                                  enemy_kda=(6, 0, 4)))
    check("敌方起飞提示", session.suggestion and "起飞" in session.suggestion.render(),
          session.suggestion.render() if session.suggestion else "None")

    # 海克斯台账 + current_path 重估
    before = len(session.augments)
    check("台账防重复", session.record_augment(REAL_AUG) is False)
    check("结束前台账非空", len(session.augments) == max(before, 1))

    # ── 20261012 赏金猎人案回归：轮次记账闸门（防选卡后幻影记账）──
    # 真机实锤：选卡完成游戏内界面即关，检测器消失迟滞（5~9s）+ 10s 证据
    # 窗内，商店推荐面板/移动点击落在旧卡矩形上按残留卡名重复入账（一局
    # 台账 5 条 vs 真实 3 选）。闸门数据源：成功记账登记 round_id，app 对
    # 同轮后续卡矩形/刷新按钮点击直接丢弃（_on_click round_recorded 分支）。
    s_gate = GameSession(kb, rules)
    n_a, n_b = sorted(kb.augment_names)[2:4]
    check("轮次闸门：未记账轮放行", s_gate.round_recorded(3) is False)
    check("轮次闸门：带轮次首记",
          s_gate.record_augment(n_a, card_idx=0, round_id=3) is True)
    check("轮次闸门：记账登记本轮", s_gate.round_recorded(3) is True)
    check("轮次闸门：邻轮不受影响", s_gate.round_recorded(4) is False)
    check("轮次闸门：跨轮新名可记",
          s_gate.record_augment(n_b, card_idx=1, round_id=4) is True
          and s_gate.round_recorded(4) is True)
    s_gate.reset()
    check("轮次闸门：会话重置清登记",
          not s_gate.round_recorded(3) and not s_gate.round_recorded(4))

    # ── 20261013 描述自举：卡面原文描述知识库（写回/读取/持久化）──
    # 真机实锤：标签库离线从名字猜（大法师被标 ap/法穿/爆发，原文是技能
    # 花费返还）——原文才是事实源，OCR 写回随对局自增长，prompt 冲突时
    # 以描述为准。
    kb_desc = KnowledgeBase(data_dir=_SMOKE_BASE / "kb_desc_d",
                            know_dir=_SMOKE_BASE / "kb_desc_k")
    check("描述库初始为空", kb_desc.augment_desc("大法师") == "")
    check("描述写回可读",
          kb_desc.record_augment_desc("大法师", "施放一个技能会返还另一个随机技能的花费，数额相当于30%原技能冷却时间")
          and kb_desc.augment_desc("大法师").startswith("施放一个技能"))
    # 覆盖共识（20261015 案）：挑战文本 ≥2 次一致才覆盖——单帧 OCR 噪声
    # 赢不了已入库文本（描述在评级 prompt 冲突时压过标签，污染杀伤力大）
    _new_desc = "改版后的新描述文本，长度足够入库直出"
    check("描述覆写需共识：挑战首读不覆盖",
          kb_desc.record_augment_desc("大法师", _new_desc) is False
          and kb_desc.augment_desc("大法师").startswith("施放一个技能"))
    check("描述覆写需共识：二读一致才覆盖",
          kb_desc.record_augment_desc("大法师", _new_desc) is True
          and kb_desc.augment_desc("大法师") == _new_desc)
    check("描述同名同文跳过写盘",
          kb_desc.record_augment_desc("大法师", _new_desc) is False)
    kb_desc2 = KnowledgeBase(data_dir=_SMOKE_BASE / "kb_desc_d",
                             know_dir=_SMOKE_BASE / "kb_desc_k")
    check("描述落盘持久化", kb_desc2.augment_desc("大法师") == _new_desc)
    check("描述未收录返回空", kb_desc2.augment_desc("库外海克斯") == "")

    # 海克斯识别状态标识（overlay 状态流转数据源）
    session.on_hex_ui(True)
    st = session.ui_state()
    check("hex 界面在屏未识别", st["hex_active"] and not st["hex_recognized"]
          and st["hex_last"] == "" and st["hex_picked"] is None)
    session.rank_augment_cards([REAL_AUG] * 3)
    st = session.ui_state()
    check("hex 识别成功标记", st["hex_active"] and st["hex_recognized"]
          and len(st["card_ranks"]) == 3, str(st["hex_recognized"]))
    check("规则模式评级无等待态（基准即最终展示）",
          st["card_ranks_pending"] is False, str(st["card_ranks_pending"]))
    # AI 评级等待态契约（2026-09-30 先显卡名后放评级）：None payload =
    # 精修失败/空结果信号 → 清等待态，规则基准保留为最终展示
    session.card_ranks_pending = True
    session._on_engine_result(KIND_RANKS, None, session._card_serial)
    st = session.ui_state()
    check("评级失败信号清等待态（基准保留）",
          not st["card_ranks_pending"] and len(st["card_ranks"]) == 3,
          f"pending={st['card_ranks_pending']}")
    other = sorted(kb.augment_names)[1]
    session.record_augment(other, card_idx=1)
    st = session.ui_state()
    check("hex 点选卡标记", st["hex_picked"] == [1, other], str(st["hex_picked"]))
    session.on_hex_reroll()
    st = session.ui_state()
    check("hex reroll 回识别中", st["hex_active"] and not st["hex_recognized"]
          and st["hex_picked"] is None and st["card_ranks"])
    session.rank_augment_cards([REAL_AUG] * 3)
    session.on_hex_ui(False)
    st = session.ui_state()
    check("hex 关闭留成功摘要", not st["hex_active"] and "✓" in st["hex_last"],
          st["hex_last"])
    session.on_hex_ui(True)
    session.on_hex_ui(False)
    st = session.ui_state()
    check("hex 关闭留失败摘要", "✗" in st["hex_last"], st["hex_last"])
    session.on_hex_ui(True)   # 复位（下面 end_of_game reset 也会清）

    # 结束 → 重置
    session.on_end_of_game("EndOfGame")
    st = session.ui_state()
    check("结束重置", session.stage == "idle" and not st["augments"]
          and session.suggestion is None and session.my_hero is None)

    # ui_state 快照完整性
    check("ui_state 键齐全", {"stage", "my_hero", "my_level", "ally", "enemy",
                              "augments", "current_path", "threat", "suggestion",
                              "dd_version", "path_drift",
                              "build_progress"} <= set(st.keys()))
    fresh = session.data_freshness()
    check("新鲜度字段", "date" in fresh and fresh["dd_version"].startswith("16."))


# ── 3.5 引擎开局兜底② ────────────────────────────────────────────

def test_engine_late_start_net():
    """2026-09-29 曙光女神案：选人期已锁定英雄的局错过 GameStart 转换后，
    中途启动兜底（hero 未知分支）因 my_hero 早有值而永不触发，引擎整局
    空转（复盘 ctx_source="-"、calls=0、费用 ¥0.0000）。快照兜底②按
    "本局引擎未启动"判据补 start_game，英雄已知也救，且幂等。"""
    print("\n[3.5] 引擎开局快照兜底（选人直进对局案）")
    session = GameSession(kb, rules)

    calls = []

    class RecordingEngine:
        """记录 start_game，其余全部委托规则引擎"""

        def __init__(self, inner):
            self._inner = inner

        def start_game(self, hero, ally, enemy, game_map="", enemy_facts=None):
            calls.append((hero, tuple(ally), tuple(enemy), game_map))
            self._inner.start_game(hero, ally, enemy, game_map=game_map,
                                   enemy_facts=enemy_facts)

        def __getattr__(self, name):
            return getattr(self._inner, name)

    session.engine = RecordingEngine(session.engine)

    # 选人拿到英雄 → GameStart 被跳过 → 直接对局
    session.on_champ_select({"ally": ["暗裔剑魔"], "enemy": [],
                             "my_hero": "暗裔剑魔", "source": "test"})
    session.on_in_progress()
    check("跳过开局时引擎未启动", not calls, str(calls))

    # 首个快照：英雄已知也必须补 start_game
    session.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=[]))
    check("快照兜底补开局", len(calls) == 1 and calls[0][0] == "暗裔剑魔",
          str(calls))

    # 后续快照幂等，不重复开局（System2/预算计数不被反复清零）
    session.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["多兰之刃"]))
    check("兜底幂等不重复开局", len(calls) == 1, str(calls))

    session.on_end_of_game("EndOfGame")
    check("局终复位开局标记", not session._engine_started, session._engine_started)

    # 新局同路径再来一次（防"兜底只对第一局生效"）
    session.on_champ_select({"ally": ["黑暗之女"], "enemy": [],
                             "my_hero": "黑暗之女", "source": "test"})
    session.on_in_progress()
    session.on_snapshot(make_snap(my_hero_en="Annie", my_items=[]))
    check("新局可再开局", len(calls) == 2 and calls[1][0] == "黑暗之女",
          str(calls))




# ── 3.6 英雄锚定冲突自愈（20261013 艾希案） ───────────────────────

def test_hero_anchor_conflict():
    """2026-10-13 艾希案：国服 gameflow 的 summonerId 匹配把队友认成自己，
    game_start 锚成虚空恐惧并覆盖选人期已锁定的寒冰射手，整局不修正——
    System2 生成坦克方案、复盘 hero=虚空恐惧；14s 后 Live API 已按召唤师名
    定位出寒冰射手却因 my_hero 非空被忽略。双保险回归：
    ①开局锚冲突保留选人期锚（localPlayerCellId 身份直指本地玩家）；
    ②局内 Live API 正面识别与 my_hero 冲突时改锚并重启引擎（幂等）。"""
    print("\n[3.6] 英雄锚定冲突自愈（艾希案）")

    def recording(session):
        calls = []

        class RecordingEngine:
            def __init__(self, inner):
                self._inner = inner

            def start_game(self, hero, ally, enemy, game_map="",
                           enemy_facts=None):
                calls.append((hero, tuple(ally), tuple(enemy), game_map))
                self._inner.start_game(hero, ally, enemy, game_map=game_map,
                                       enemy_facts=enemy_facts)

            def __getattr__(self, name):
                return getattr(self._inner, name)

        session.engine = RecordingEngine(session.engine)
        return calls

    def events(session, name):
        return [d for t, e, d in session.timeline if e == name]

    # ①开局冲突：选人期锁寒冰射手，gameflow 报虚空恐惧 → 保留寒冰射手
    s = GameSession(kb, rules)
    calls = recording(s)
    s.on_champ_select({"ally": ["寒冰射手"], "enemy": [],
                       "my_hero": "寒冰射手", "source": "test"})
    s.on_game_start({"ally": ["寒冰射手", "虚空恐惧"], "enemy": [],
                     "my_hero": "虚空恐惧", "source": "test"})
    check("开局锚冲突保留选人期英雄", s.my_hero == "寒冰射手", s.my_hero)
    check("锚冲突留痕 timeline", bool(events(s, "hero_anchor_conflict")))
    check("冲突局引擎按正确英雄开局",
          bool(calls) and calls[0][0] == "寒冰射手", str(calls))

    # ②局内改锚：选人期锚缺失（国服 cellId 也没拿到），gameflow 锚错英雄
    s2 = GameSession(kb, rules)
    calls2 = recording(s2)
    s2.on_champ_select({"ally": [], "enemy": [], "my_hero": None,
                        "source": "test"})
    s2.on_game_start({"ally": ["寒冰射手", "虚空恐惧"], "enemy": [],
                      "my_hero": "虚空恐惧", "source": "test"})
    check("无选人锚时跟随 gameflow", s2.my_hero == "虚空恐惧", s2.my_hero)
    s2.on_in_progress()
    s2.on_snapshot(make_snap(my_hero_en="Ashe", my_items=[]))
    check("live 冲突改锚", s2.my_hero == "寒冰射手", s2.my_hero)
    check("改锚留痕 timeline", bool(events(s2, "hero_reanchored")))
    check("改锚重启引擎", len(calls2) == 2 and calls2[1][0] == "寒冰射手",
          str(calls2))
    s2.on_snapshot(make_snap(my_hero_en="Ashe", my_items=[]))
    check("改锚幂等不重开局", len(calls2) == 2, str(calls2))


# ── 4. PhaseMachine ──────────────────────────────────────────────

class FakeLCU:
    def __init__(self):
        self.phase_script = []
        self.teams = {"ally": ["黑暗之女"], "enemy": [], "my_hero": "黑暗之女",
                      "source": "FakeLCU"}

    def is_connected(self):
        return True

    def connect(self):
        return True

    def get_gameflow_phase(self):
        return self.phase_script.pop(0) if self.phase_script else None

    def get_both_teams(self):
        return self.teams


def test_phase_machine():
    print("\n[4] PhaseMachine 状态转换")
    lcu = FakeLCU()
    events = []
    pm = PhaseMachine(lcu, callbacks={
        "on_champ_select": lambda t: events.append(("champ_select",)),
        "on_game_start": lambda t: events.append(("game_start",)),
        "on_in_progress": lambda: events.append(("in_progress",)),
        "on_end_of_game": lambda r: events.append(("end_of_game", r)),
        "on_disconnect": lambda: events.append(("disconnect",)),
        "on_reconnect": lambda: events.append(("reconnect",)),
    })

    def run(phase):
        pm._handle(phase)

    run("Lobby")            # idle
    run("ChampSelect")      # 进入选人
    run("ChampSelect")      # 选人持续刷新（骰子跟随）
    run("GameStart")
    run("InProgress")
    run("WaitingForStats")  # 正常结束
    kinds = [e[0] for e in events]
    check("选人事件≥2（含刷新）", kinds.count("champ_select") >= 2, str(kinds))
    check("GameStart 事件", "game_start" in kinds)
    check("InProgress 事件", "in_progress" in kinds)
    check("结束事件", "end_of_game" in kinds and
          events[kinds.index("end_of_game")][1] == "WaitingForStats")

    # 回归（2026-09-25 真机丢日志）：局终前接口瞬时 None 曾把 _phase 从
    # InProgress 覆盖成 None，永久错过 InProgress→IDLE 转换 → 复盘日志不落盘
    events.clear()
    pm2 = PhaseMachine(FakeLCU(), callbacks={
        "on_in_progress": lambda: events.append(("in_progress",)),
        "on_end_of_game": lambda r: events.append(("end_of_game", r)),
    })
    pm2._handle("InProgress")
    pm2._handle(None)               # 瞬时抖动：保留上一阶段
    pm2._handle("InProgress")       # 恢复（cur==prev 不重发）
    pm2._handle("WaitingForStats")  # 局终必须照常触发
    kinds2 = [e[0] for e in events]
    check("瞬时 None 不吞局终事件",
          kinds2 == ["in_progress", "end_of_game"], str(kinds2))


# 秒退重开：InProgress → ChampSelect → end_of_game(dodge_requeue) + 新选人
    events.clear()
    run("InProgress")
    run("ChampSelect")
    kinds = [e[0] for e in events]
    check("秒退触发结束", "end_of_game" in kinds and
          events[kinds.index("end_of_game")][1] == "dodge_requeue", str(events))
    check("秒退后重新选人", kinds.count("champ_select") >= 1)

    # 回归（2026-09-28 真机）：真机 gameflow 序列 InProgress → PreEndOfGame
    # → EndOfGame → None——PreEndOfGame 不算收尾时 on_end_of_game 整局不
    # 触发（会话卡"对局中"、复盘日志不落盘）
    events.clear()
    pm3 = PhaseMachine(FakeLCU(), callbacks={
        "on_in_progress": lambda: events.append(("in_progress",)),
        "on_end_of_game": lambda r: events.append(("end_of_game", r)),
    })
    pm3._handle("InProgress")
    pm3._handle("PreEndOfGame")   # 结算画面出现（胜利/失败界面）
    pm3._handle("EndOfGame")
    pm3._handle("None")           # 回大厅
    kinds3 = [e[0] for e in events]
    check("PreEndOfGame 即局终（真机序列）",
          kinds3 == ["in_progress", "end_of_game"]
          and events[1][1] == "PreEndOfGame", str(events))

    # 回归（2026-09-29 曙光女神/战争之影案）：GameStart 阶段一闪而过被 2s
    # 轮询跳过——ChampSelect 直进 InProgress 时 on_game_start 永不触发，
    # System2 整局空转（复盘 ctx_source="-"、calls=0、¥0.0000）
    events.clear()
    pm4 = PhaseMachine(FakeLCU(), callbacks={
        "on_champ_select": lambda t: events.append(("champ_select",)),
        "on_game_start": lambda t: events.append(("game_start",)),
        "on_in_progress": lambda: events.append(("in_progress",)),
    })
    pm4._handle("ChampSelect")
    pm4._handle("InProgress")     # GameStart 被跳过
    kinds4 = [e[0] for e in events]
    check("选人直进对局补发开局",
          kinds4 == ["champ_select", "game_start", "in_progress"], str(events))

    # 启动即已在对局（首见阶段就是 InProgress）同样补发开局
    events.clear()
    pm5 = PhaseMachine(FakeLCU(), callbacks={
        "on_game_start": lambda t: events.append(("game_start",)),
        "on_in_progress": lambda: events.append(("in_progress",)),
    })
    pm5._handle("InProgress")
    check("启动即在对局补发开局",
          [e[0] for e in events] == ["game_start", "in_progress"], str(events))

    # 断连（In game 中连续取不到 phase）
    class DeadLCU(FakeLCU):
        def is_connected(self):
            return False

        def connect(self):
            return False

    pm2 = PhaseMachine(DeadLCU(), callbacks={"on_disconnect": lambda: events.append(("disconnect",))})
    pm2._phase = "InProgress"
    for _ in range(PhaseMachine.DISCONNECT_NEEDED):
        check_phase = pm2._poll_phase()
    check("断连事件", ("disconnect",) in events, str(events[-3:]))

    # ── N8 工程债（20261020）：失败两路径共用指数退避梯子 ──────────
    # 「进程不在」重连退避现状已有；新增「连着但连续取不到 phase」
    # （客户端挂起/重启窗口期）同样爬梯——此前每 2s+3s 超时硬敲半死客户端
    pm6 = PhaseMachine(FakeLCU(), callbacks={})   # phase_script 空 → 恒 None
    check("健康轮询 = 常规间隔（不退避）",
          pm6._loop_interval() == PhaseMachine.POLL_INTERVAL,
          f"{pm6._loop_interval()}")
    for _ in range(len(PhaseMachine.CONNECT_BACKOFF) + 2):
        pm6._poll_phase()
    check("连续取不到 phase 爬退避梯且封顶",
          pm6._backoff_idx == len(PhaseMachine.CONNECT_BACKOFF) - 1
          and pm6._loop_interval() == PhaseMachine.CONNECT_BACKOFF[-1],
          f"idx={pm6._backoff_idx} interval={pm6._loop_interval()}")
    pm7 = PhaseMachine(FakeLCU(), callbacks={})
    pm7.lcu.phase_script = ["Lobby"]
    pm7._backoff_idx = 3
    pm7._poll_phase()   # 拿到 phase → 退避复位
    check("取到 phase 退避复位回常规间隔",
          pm7._backoff_idx == 0
          and pm7._loop_interval() == PhaseMachine.POLL_INTERVAL,
          f"idx={pm7._backoff_idx}")

    # ── LCU 互斥（N8 20261020，竞品报告 §3.7 hex-helper 同思路）────
    # PhaseMachine 线程（phase/teams/eog）与 LivePoller 线程（summoner_
    # name 兜底）并发打同一 Session；可重入是必要属性——connect() 持锁
    # 内走 _request 建英雄映射/缓存召唤师
    from hexa.core.lcu import LCUConnector as _LCX
    lcx = _LCX(kb)
    ok_lock = isinstance(lcx._io_lock, type(threading.RLock()))
    if ok_lock:
        ok_lock = bool(lcx._io_lock.acquire()
                       and lcx._io_lock.acquire(timeout=1))
        lcx._io_lock.release()
        lcx._io_lock.release()
    check("LCU 互斥锁存在且可重入", ok_lock)
    check("LCU 未配置连接 _request 直接 None（不碰锁不碰网）",
          lcx._request('GET', '/x') is None)

    class _SlowSession:
        """假 Session：记录并发重叠峰值，验证 _io_lock 真串行化"""
        def __init__(self):
            self.cur = 0
            self.peak = 0

        def request(self, *a, **k):
            self.cur += 1
            self.peak = max(self.peak, self.cur)
            time.sleep(0.03)
            self.cur -= 1
            return None

    lcx2 = _LCX(kb)
    lcx2.base_url, lcx2.auth_token = "https://127.0.0.1:0", "tok"
    lcx2._sess = sess = _SlowSession()
    threads = [threading.Thread(target=lcx2._request, args=('GET', '/x'))
               for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    check("并发 _request 被 _io_lock 串行化（重叠峰值=1）",
          sess.peak == 1, f"peak={sess.peak}")


# ── 4.5 Live API 本地玩家定位（国服兜底） ────────────────────────

def test_live_me_match():
    print("\n[4.5] Live API 本地玩家定位（国服 activeplayer 缺字段兜底）")
    poller = LivePoller(kb)
    # 国服实测形态：activeplayer.championName=None，playerlist 中文名 + raw 英文键
    cn_pl = [
        {"championName": "曙光女神",
         "rawChampionName": "game_character_displayname_Leona",
         "summonerName": "玩家甲", "team": "ORDER",
         "items": [{"name": "圣物之盾", "count": 1}]},
        {"championName": "黑暗之女",
         "rawChampionName": "game_character_displayname_Annie",
         "summonerName": "我我我", "team": "CHAOS"},
    ]
    me, via = poller._match_me(
        {"championName": None, "currentGold": 2774.9,
         "rawChampionName": "game_character_displayname_Annie"}, cn_pl)
    check("国服 rawChampionName 定位", me is cn_pl[1] and via == "rawChampionName",
          f"via={via}")

    # 极端：raw 也缺失 → 退到 LCU 召唤师名（summonerName / riotId）
    poller2 = LivePoller(kb, summoner_name_fn=lambda: "我我我")
    me2, via2 = poller2._match_me({"championName": None}, cn_pl)
    check("召唤师名定位", me2 is cn_pl[1] and via2 == "summoner", f"via={via2}")

    # 国际服 championName 路径不回归
    intl = [{"championName": "Leona", "team": "ORDER"},
            {"championName": "Annie", "team": "CHAOS"}]
    me3, via3 = poller2._match_me({"championName": "Annie"}, intl)
    check("国际服 championName 定位", me3 is intl[1] and via3 == "championName",
          f"via={via3}")

    # 定位不到 → (None, "")，且不误配
    me4, via4 = poller2._match_me({}, [{"championName": "Leona"}])
    check("定位不到不误配", me4 is None and via4 == "", f"via={via4}")
    # playerlist 空 / championName 为 null 均安全
    check("空 playerlist 安全", poller._match_me({}, []) == (None, ""))
    check("None 防护", str(poller._norm_champ_raw(None)) == "")

    # 死亡来源（/eventdata ChampionKill → 谁在杀我）：增量去重 + 新局清零
    poller._my_event_names = {"我我我"}
    poller._name_to_champ = {"yisum": "无极剑圣", "nautsum": "深海泰坦"}
    kill_payload = {"events": [
        {"EventID": 1, "EventName": "GameStart"},
        {"EventID": 2, "EventName": "ChampionKill",
         "KillerName": "yisum", "VictimName": "我我我"},
        {"EventID": 3, "EventName": "ChampionKill",
         "KillerName": "Turret", "VictimName": "我我我"},
        {"EventID": 4, "EventName": "ChampionKill",
         "KillerName": "nautsum", "VictimName": "队友甲"},
        {"EventID": 5, "EventName": "ChampionKill",
         "KillerName": "yisum#CN1", "VictimName": "我我我#CN1"},
    ]}
    poller._process_kill_events(kill_payload, my_disp="曙光女神")
    check("击杀者计数（只认英雄+Victim=我，#tag 归一）",
          poller._kill_counts == {"无极剑圣": 2}, str(poller._kill_counts))
    poller._process_kill_events(kill_payload, my_disp="曙光女神")
    check("EventID 单调去重不重复计数",
          poller._kill_counts == {"无极剑圣": 2}, str(poller._kill_counts))
    poller._process_kill_events({"events": [
        {"EventID": 2, "EventName": "ChampionKill",
         "KillerName": "nautsum", "VictimName": "我我我"}]}, my_disp="x")
    check("新局 EventID 回退清零重计",
          poller._kill_counts == {"深海泰坦": 1}, str(poller._kill_counts))


def test_runes_probe():
    print("\n[4.6] runes 落库探针（§6 复核：runes 字段存不存在、长什么样）")
    import json as _json
    import os as _os
    import subprocess as _sp

    from hexa.core.runes_probe import RunesProbe, extract_players

    # extract_players：有/无 runes 字段、id>100000 启发式、字段缺失容错
    rows = extract_players([
        {"championName": "曙光女神", "team": "ORDER",
         "runes": {"generalRunes": [
             {"id": 8100}, {"id": 1000100}, {"id": 1000200}]}},
        {"rawChampionName": "game_character_displayname_Annie",
         "team": "CHAOS"},                                    # 无 runes 键
        {"championName": None, "team": "CHAOS",
         "runes": {"generalRunes": []}},                      # 空条目表
        "not-a-dict",                                         # 非 dict 跳过
        None,
    ])
    check("extract 有 runes 字段解析 augs（id>100000 过滤）",
          rows[0]["runes_field"] == "present" and rows[0]["total"] == 3
          and rows[0]["augs"] == [1000100, 1000200]
          and rows[0]["champion"] == "曙光女神" and rows[0]["team"] == "ORDER",
          str(rows[0]))
    check("extract 无 runes 字段 absent + raw 尾段兜底",
          rows[1]["runes_field"] == "absent" and rows[1]["total"] == 0
          and rows[1]["augs"] == [] and rows[1]["champion"] == "Annie",
          str(rows[1]))
    check("extract 空 generalRunes= present/0 条/无英雄名",
          rows[2]["runes_field"] == "present" and rows[2]["total"] == 0
          and rows[2]["champion"] == "", str(rows[2]))
    check("extract 非 dict 元素跳过", len(rows) == 3, str(len(rows)))

    # RunesProbe 落盘：JSONL 行可解析且字段齐；new_game 局号 +1；
    # on_allgamedata 整包（allPlayers 键）/裸列表均可
    probe_dir = Path(tempfile.mkdtemp(prefix="hexa_runes_probe_"))
    probe = RunesProbe(log_dir=probe_dir)
    probe.on_playerlist(
        [{"championName": "曙光女神", "team": "ORDER"}], 111.0)
    probe.new_game()
    probe.on_allgamedata(
        {"allPlayers": [{"championName": "Annie", "team": "CHAOS",
                         "runes": {"generalRunes": [{"id": 1000100}]}}]},
        222.0)
    lines = (probe_dir / "runes_probe.jsonl").read_text(
        encoding="utf-8").splitlines()
    ok = len(lines) == 2
    r1 = _json.loads(lines[0]) if ok else {}
    r2 = _json.loads(lines[1]) if ok and len(lines) > 1 else {}
    check("JSONL 追加两行且 utf-8 可解析", ok, str(lines))
    check("行字段齐（ts/session/src/players）且局号 +1",
          r1.get("ts") == 111.0 and r1.get("session") == 0
          and r1.get("src") == "playerlist"
          and isinstance(r1.get("players"), list) and r1["players"]
          and r1["players"][0].get("runes_field") == "absent"
          and r2.get("session") == 1 and r2.get("src") == "allgamedata"
          and r2["players"][0].get("augs") == [1000100],
          f"{r1} | {r2}")
    probe.on_allgamedata(
        [{"championName": "X", "team": "ORDER"}], 333.0)   # 裸列表形态
    r3 = _json.loads((probe_dir / "runes_probe.jsonl").read_text(
        encoding="utf-8").splitlines()[2])
    check("on_allgamedata 兼容裸玩家列表",
          r3.get("src") == "allgamedata"
          and r3["players"][0]["champion"] == "X", str(r3))

    # 功能性断言：探针抛异常时 _poll_once 仍正常返回快照（两路喂点都被
    # 炸过且都被吞掉——证明隔离靠 try/except，不是探针没被调）
    class _BoomProbe:
        def __init__(self):
            self.calls = []

        def on_playerlist(self, players, ts):
            self.calls.append("playerlist")
            raise RuntimeError("boom")

        def on_allgamedata(self, players, ts):
            self.calls.append("allgamedata")
            raise RuntimeError("boom")

    boom = _BoomProbe()
    poller = LivePoller(kb, runes_probe=boom)
    fake = {
        "/activeplayer": {"championName": "Annie", "currentGold": 100.0,
                          "level": 6},
        "/playerlist": [
            {"championName": "曙光女神", "team": "ORDER"},
            {"championName": "Annie", "team": "CHAOS"}],
        "/eventdata": {"events": []},
        "/allgamedata": {"allPlayers": [
            {"championName": "Annie", "team": "CHAOS"}]},
    }
    poller._get_json = lambda endpoint: fake.get(endpoint)  # monkeypatch 断网
    poller._agd_tick = 5        # 本帧即触发低频 allgamedata 路径（第 6 周期）
    snap = poller._poll_once()
    check("探针两路喂点均被调用且异常被吞", boom.calls == ["playerlist",
          "allgamedata"], str(boom.calls))
    check("探针炸不影响快照主链", snap is not None and snap.ok
          and len(snap.players) == 2 and snap.my_champion == "黑暗之女",
          f"snap={snap and (snap.ok, len(snap.players), snap.my_champion)}")
    check("allgamedata 低频计数归零重计", poller._agd_tick == 0,
          str(poller._agd_tick))

    # None 也透传（20261014 双前缀修复案）：allgamedata 404/缺键时喂 None
    # 空证据行而非静默跳过——否则"通道死"与"字段缺失"在落库里无法区分
    rec_calls = []

    class _RecProbe:
        def on_playerlist(self, players, ts):
            pass

        def on_allgamedata(self, players, ts):
            rec_calls.append(players)

    poller.runes_probe = _RecProbe()
    fake_404 = dict(fake)
    fake_404["/allgamedata"] = None   # 模拟端点 404（_get_json 返 None）
    poller._get_json = lambda endpoint: fake_404.get(endpoint)
    poller._agd_tick = 5
    poller._poll_once()
    check("allgamedata 404 也喂空证据行（None 透传不静默）",
          rec_calls == [None], str(rec_calls))

    # URL 拼接回归（20261013 真机案）：上面按 endpoint 入参键 mock 绕过了
    # BASE+endpoint 拼接，双前缀 "/liveclientdata/allgamedata" 整局 404
    # 而冒烟全绿——这里走真 _get_json，咬死最终 URL 不许出现第二段
    # /liveclientdata
    import hexa.core.live_api as _lapi

    class _FakeResp:
        def __init__(self, payload):
            self.status_code = 200 if payload is not None else 404
            self._payload = payload

        def json(self):
            return self._payload

    class _FakeSession:
        def __init__(self):
            self.urls = []

        def get(self, url, verify=False, timeout=None):
            self.urls.append(url)
            if url.endswith("/allgamedata"):
                return _FakeResp({"allPlayers": [
                    {"championName": "Annie", "team": "CHAOS"}]})
            if url.endswith("/activeplayer"):
                return _FakeResp({"championName": "Annie"})
            if url.endswith("/playerlist"):
                return _FakeResp([{"championName": "Annie",
                                   "team": "CHAOS"}])
            if url.endswith("/eventdata"):
                return _FakeResp({"events": []})
            return _FakeResp(None)

    rec2_calls = []

    class _RecProbe2:
        def on_playerlist(self, players, ts):
            pass

        def on_allgamedata(self, players, ts):
            rec2_calls.append(players)

    sess = _FakeSession()
    orig_session = _lapi._SESSION
    _lapi._SESSION = sess
    try:
        poller2 = LivePoller(kb, runes_probe=_RecProbe2())
        poller2._agd_tick = 5
        poller2._poll_once()
    finally:
        _lapi._SESSION = orig_session
    check("allgamedata 最终 URL 无双前缀（走真 _get_json 拼接）",
          _lapi.BASE + "/allgamedata" in sess.urls
          and not any(u.count("/liveclientdata") > 1 for u in sess.urls),
          str(sess.urls))
    check("真链路下探针收到 allgamedata 整包（整包透传）",
          rec2_calls == [{"allPlayers": [
              {"championName": "Annie", "team": "CHAOS"}]}],
          str(rec2_calls))

    # summarize 脚本对样例 JSONL exit 0（纯 stdlib，无网络）
    script = (Path(__file__).resolve().parent.parent / "experiments"
              / "summarize_runes_probe.py")
    proc = _sp.run(
        [sys.executable, str(script), str(probe_dir / "runes_probe.jsonl")],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        env={**_os.environ, "PYTHONIOENCODING": "utf-8"})
    check("summarize 对样例 JSONL exit 0",
          proc.returncode == 0 and "playerlist" in (proc.stdout or "")
          and "allgamedata" in (proc.stdout or ""),
          f"rc={proc.returncode} out={(proc.stdout or '')[:200]} "
          f"err={(proc.stderr or '')[:200]}")


# ── 4.7 Live 免费事实入上下文与 UI（等级/召唤师技能/队友出装/敌方实战
#      事实/台账品质） ──
# 案由（20261013）：Live API 已返回但没进 ui_state/模型上下文的四件免费事实。
# 全部数据直出、不做代码侧预消化结论（判断归模型，AGENTS.md §1/§4）；
# 解析一律防御式——真机无 fixtures 样本，字段缺失/脏值不许炸快照线程。
# N5 敌方画像模型化（20261019）并入本节：敌方等级/KDA/装备/死亡实证
# 直出 System1 全任务 prompt 与 System2 重派 prompt（断言看 FakeClient
# 与提示词台账同源的全量 user 原文）。

def test_live_facts_context():
    print("\n[4.7] Live 免费事实：等级/敌方召唤师技能/队友出装/台账品质")
    import json as _json

    # ---- ① 等级 + ② 召唤师技能：poller 解析层（monkeypatch 断网） ----
    fake = {
        "/activeplayer": {"championName": "Annie", "currentGold": 100.0,
                          "level": 7},
        "/playerlist": [
            {"championName": "曙光女神", "team": "ORDER", "level": 9,
             "summonerSpells": {"summonerSpell1": {"displayName": "闪现"},
                                "summonerSpell2": {"displayName": "点燃"}},
             "items": [{"displayName": "圣物之盾", "count": 1}]},
            {"championName": "Annie", "team": "CHAOS", "level": 7,
             "summonerSpells": {"summonerSpell1": {"displayName": "闪现"},
                                "summonerSpell2": {"displayName": "屏障"}}},
            # 防御式对照：level 脏值 / displayName=null / 两个键都缺
            {"championName": "盲僧", "team": "CHAOS", "level": "abc",
             "summonerSpells": {"summonerSpell1": {"displayName": None}}},
            {"championName": "MonkeyKing", "team": "ORDER"},
        ],
        "/eventdata": {"events": []},
    }
    poller = LivePoller(kb)
    poller._get_json = lambda endpoint: fake.get(endpoint)
    snap = poller._poll_once()
    by_champ = {p.champion or p.champion_en: p for p in snap.players}
    mk = snap.players[3]   # MonkeyKing（英文经 KB 转 中文名，按位置取）
    check("等级解析：playerlist level 直出",
          by_champ["曙光女神"].level == 9 and by_champ["黑暗之女"].level == 7,
          str({k: p.level for k, p in by_champ.items()}))
    check("等级解析：脏值/缺字段归 0 不炸",
          by_champ["盲僧"].level == 0 and mk.level == 0,
          str([p.level for p in snap.players]))
    check("召唤师技能 displayName 直出（两技能保序）",
          by_champ["曙光女神"].spells == ["闪现", "点燃"]
          and by_champ["黑暗之女"].spells == ["闪现", "屏障"],
          str({k: p.spells for k, p in by_champ.items()}))
    check("召唤师技能缺失/None 安全跳过",
          by_champ["盲僧"].spells == [] and mk.spells == [],
          str([p.spells for p in snap.players]))
    check("我的等级：activeplayer 优先",
          snap.my_level == 7, str(snap.my_level))

    # 我的等级兜底：activeplayer 缺 level（国服字段缺失同 championName）
    fake2 = dict(fake)
    fake2["/activeplayer"] = {"championName": "Annie", "currentGold": 100.0}
    poller2 = LivePoller(kb)
    poller2._get_json = lambda endpoint: fake2.get(endpoint)
    snap2 = poller2._poll_once()
    check("我的等级：activeplayer 缺失回退 playerlist 匹配条",
          snap2.my_level == 7, str(snap2.my_level))

    # ---- 快照进会话：ui_state.my_level + 引擎挂载（enemy_spells/
    #      ally_builds/enemy_builds 敌方实战事实） ----
    session = GameSession(kb, rules)
    session.on_game_start({"ally": ["黑暗之女", "牛头酋长"],
                           "enemy": ["盲僧"],
                           "my_hero": "黑暗之女", "source": "test"})
    session.on_in_progress()
    snap3 = LiveSnapshot(ts=time.time(), ok=True)
    snap3.my_champion_en = "Annie"
    snap3.my_champion = "黑暗之女"
    snap3.my_level = 8
    snap3.players = [
        PlayerInfo(champion="黑暗之女", champion_en="Annie", team="ORDER",
                   level=8, items=[{"name": "多兰之刃", "count": 1}]),
        PlayerInfo(champion="牛头酋长", team="ORDER", level=6),   # 无装备
        # N5 20261019：敌方带 KDA 实证（deaths=2 不触发 enemy_kda 起飞告警，
        # 防测试串味）
        PlayerInfo(champion="盲僧", team="CHAOS", level=9,
                   spells=["闪现", "点燃"], kills=5, deaths=2, assists=8,
                   items=[{"name": "长剑", "count": 1}]),
        PlayerInfo(champion="放逐之刃", team="CHAOS", level=4),   # 无技能
    ]
    session.on_snapshot(snap3)
    st = session.ui_state()
    check("ui_state 增 my_level（快照直出）", st["my_level"] == 8,
          str(st["my_level"]))
    check("敌方召唤师技能进引擎（英雄名映射，整表替换）",
          getattr(session.engine, "enemy_spells", {}).get("盲僧")
          == ["闪现", "点燃"]
          and "放逐之刃" not in session.engine.enemy_spells,
          str(getattr(session.engine, "enemy_spells", {})))
    ally_rows = list(getattr(session.engine, "ally_builds", []))
    check("队友出装摘要逐人行（含我，装备顿号连接）",
          "黑暗之女: 多兰之刃" in ally_rows, str(ally_rows))
    check("队友出装摘要：无装备标「无」不空串",
          "牛头酋长: 无" in ally_rows, str(ally_rows))
    # N5 20261019 敌方画像模型化：敌方等级/KDA/装备实战事实挂载（快照直出）
    eb = getattr(session.engine, "enemy_builds", {})
    check("敌方实战事实挂载（等级/KDA/装备原样直出）",
          eb.get("盲僧") == {"level": 9, "kda": (5, 2, 8), "items": ["长剑"]}
          and eb.get("放逐之刃", {}).get("items") == [],
          str(eb))
    # 会话重置清等级（UI 侧无数据即省略 Lv.，不得残留上一局数值）
    session.reset()
    check("会话重置清 my_level", session.ui_state()["my_level"] == 0,
          str(session.ui_state()["my_level"]))

    # ---- ②③ 进 System1 prompt（FakeClient，不联网） ----
    hero = "暗裔剑魔"
    top = kb.top_augments(hero, 8)
    pool = kb.core_item_pool(hero) or ["长剑"]
    ctx_json = {
        "augment_affinity": [{"name": n, "bias": "ad", "note": "t"} for n in top],
        "opening_items": [{"combo": pool[:1], "when": "标准"},
                          {"combo": ["多兰之刃"], "when": "进攻"},
                          {"combo": ["红水晶"], "when": "防守"}],
        "builds": [{"name": "爆杀流", "path": "ad", "items": pool[:3],
                    "note": "主线"}],
        "skill_order": "主Q副E",
        "augment_item_links": []}
    eng, c1, _c2 = build_ai_engine(script_s2=[_json.dumps(ctx_json)])
    results = []
    eng.bind(lambda kind, payload, serial: results.append((kind, payload, serial)))
    eng.start_game(hero, [], ["黑暗之女"])
    deadline = time.time() + 6
    while eng.cache.get() is None and time.time() < deadline:
        time.sleep(0.02)
    check("测试前置：ctx 就绪", eng.cache.get() is not None)
    # 引擎挂载直填（GameSession.on_snapshot 写入点的等效形态）
    eng.enemy_spells = {"黑暗之女": ["闪现", "屏障"]}
    eng.ally_builds = ["牛头酋长: 圣物之盾", "黑暗之女: 多兰之刃"]
    det = eng._enemy_detail()
    check("engine 敌方明细带召唤师技能（displayName 原文直出）",
          det == ["黑暗之女(ap,Mage/Support) 召唤师技能:闪现+屏障"], str(det))
    eng.enemy_builds = {"黑暗之女": {"level": 9, "kda": (5, 2, 8),
                                     "items": ["莫雷洛秘典", "法穿鞋"]}}
    det_f = eng._enemy_detail({"黑暗之女": 2})
    check("engine 敌方明细带实战事实（等级/KDA/装备/击杀我，段序稳定）",
          det_f == ["黑暗之女(ap,Mage/Support) Lv9 KDA 5/2/8 "
                    "装备:莫雷洛秘典、法穿鞋 击杀我×2 召唤师技能:闪现+屏障"],
          str(det_f))
    # 挂载清空 → 装备/等级/KDA 段消失；死亡实证独立成段（threat 透传，
    # 不依赖快照挂载）；无实据则整行退回 名单+画像+召唤师技能，不炸
    eng.enemy_builds = {}
    check("engine 敌方明细：挂载空时仅死亡实证成段（开局快照未回流的形态）",
          eng._enemy_detail({"黑暗之女": 2})
          == ["黑暗之女(ap,Mage/Support) 击杀我×2 召唤师技能:闪现+屏障"]
          and eng._enemy_detail() == det,
          str(eng._enemy_detail({"黑暗之女": 2})))
    eng.enemy_builds = {"黑暗之女": {"level": "abc", "kda": None,
                                     "items": [None, ""]}}
    check("engine 敌方明细：脏字段归零省略（防御式）",
          eng._enemy_detail() == det, str(det))
    eng.enemy_builds = {"黑暗之女": {"level": 9, "kda": (5, 2, 8),
                                     "items": ["莫雷洛秘典", "法穿鞋"]}}
    check("engine 队友摘要透传截断（≤5 行）",
          eng._ally_detail() == ["牛头酋长: 圣物之盾", "黑暗之女: 多兰之刃"],
          str(eng._ally_detail()))
    # 新局开局清空跨局残留（早退路径 hero 空 也必须清）
    eng_stale, _, _ = build_ai_engine()
    eng_stale.enemy_spells = {"旧敌": ["闪现"]}
    eng_stale.ally_builds = ["旧友: 旧装"]
    eng_stale.enemy_builds = {"旧敌": {"level": 9, "kda": (5, 2, 8),
                                       "items": ["长剑"]}}
    eng_stale.start_game("", [], [])
    check("新局开局清空 Live 事实挂载（防跨局残留，含敌方实战事实）",
          eng_stale.enemy_spells == {} and eng_stale.ally_builds == []
          and eng_stale.enemy_builds == {},
          f"{eng_stale.enemy_spells} {eng_stale.ally_builds} "
          f"{eng_stale.enemy_builds}")

    # 下一件精修 prompt：队友摘要段 + 敌方召唤师技能行 + 敌方实战事实
    from hexa.ai.engine import KIND_NEXT as _KN
    threat = ThreatProfile(ap_count=1, killer_counts={"黑暗之女": 2})
    c1.script.append(_json.dumps({"picks": [
        {"name": pool[0], "reason": "r1"},
        {"name": pool[1] if len(pool) > 1 else "焚天", "reason": "r2"}]}))
    eng.next_candidates(["多兰之刃"], 0, "ad", threat, serial=31,
                        reason="event")
    deadline = time.time() + 6
    while not any(k == _KN for k, _p, _s in results) and time.time() < deadline:
        time.sleep(0.02)
    check("下一件 prompt 带《队友装备摘要》段",
          "《队友装备摘要（快照直出）》" in c1.calls[-1]
          and "牛头酋长: 圣物之盾" in c1.calls[-1], c1.calls[-1][:150])
    check("下一件 prompt 敌方行带召唤师技能",
          "召唤师技能:闪现+屏障" in c1.calls[-1], c1.calls[-1][:150])
    check("下一件 prompt 敌方实战明细直出（KDA/装备/击杀我，N5 断言）",
          "敌方实战明细" in c1.calls[-1] and "KDA 5/2/8" in c1.calls[-1]
          and "装备:莫雷洛秘典" in c1.calls[-1]
          and "击杀我×2" in c1.calls[-1], c1.calls[-1][:300])

    # 海克斯时刻评级 prompt：同吃队友摘要（参考 enemy 参数模式）
    from hexa.ai.engine import KIND_RANKS as _KR
    c1.script.append(_json.dumps({"grades": [
        {"name": top[0], "grade": "S", "reason": "r"}]}))
    eng.rank_cards(hero, top[:3], [], [], threat, serial=32)
    deadline = time.time() + 6
    while not any(k == _KR for k, _p, _s in results) and time.time() < deadline:
        time.sleep(0.02)
    check("评级 prompt 带队友出装摘要",
          "牛头酋长: 圣物之盾" in c1.calls[-1], c1.calls[-1][:150])
    check("评级 prompt 带敌方实战事实（死亡实证随 threat 透传）",
          "装备:莫雷洛秘典" in c1.calls[-1] and "击杀我×2" in c1.calls[-1],
          c1.calls[-1][:300])

    # ---- ③′ System2 敌方实战事实并入（N5 20261019）：改锚/中途启动重派。
    # System2 一局一发，这些重派时点才有快照回流，实参直传（start_game
    # 清挂载也不丢本帧数据）；常规开局派发彼时无快照，prompt 不带事实段
    # （宁缺勿编造）
    eng_f, _c1f, c2f = build_ai_engine(script_s2=[_json.dumps(ctx_json)])
    eng_f.start_game(hero, [], ["黑暗之女"],
                     enemy_facts={"黑暗之女": {"level": 9, "kda": (5, 2, 8),
                                              "items": ["莫雷洛秘典",
                                                        "法穿鞋"]}})
    deadline = time.time() + 6
    while not c2f.calls and time.time() < deadline:
        time.sleep(0.02)
    check("System2 prompt 带敌方快照事实（出装/KDA 直出，判断归模型）",
          bool(c2f.calls) and "敌方快照" in c2f.calls[0]
          and "KDA 5/2/8" in c2f.calls[0]
          and "装备:莫雷洛秘典、法穿鞋" in c2f.calls[0],
          c2f.calls[0][:220] if c2f.calls else "no call")
    eng_n2, _c1n, c2n = build_ai_engine(script_s2=[_json.dumps(ctx_json)])
    eng_n2.start_game(hero, [], ["黑暗之女"])
    deadline = time.time() + 6
    while not c2n.calls and time.time() < deadline:
        time.sleep(0.02)
    check("常规开局 System2 无快照事实段（无数据不编造）",
          bool(c2n.calls) and "敌方快照" not in c2n.calls[0],
          c2n.calls[0][:150] if c2n.calls else "no call")

    # ---- ④ 台账品质：ui_state 带 tier + ledger_line 渲染单源 ----
    s_tier = GameSession(kb, rules)
    other = sorted(kb.augment_names)[1]
    s_tier.record_augment(REAL_AUG, tier="棱彩")
    s_tier.record_augment(other)                       # 未带 tier（OCR 缺品质）
    entries = s_tier.ui_state()["augments"]
    # N1 20261019：条目扩展 tier_src（ocr/prior 来源）+ round_id（检测器
    # 轮次），缺省直出空串/None——UI 先验标「先验」、轮序号直读
    check("台账条目带品质（name+tier 直出）",
          entries == [{"name": REAL_AUG, "tier": "棱彩", "tier_src": "",
                       "round_id": None},
                      {"name": other, "tier": "", "tier_src": "",
                       "round_id": None}], str(entries))

    from hexa.ui import theme as _theme
    check("台账行渲染：轮序+品质『① 贪欲束缚（棱彩）』",
          _theme.ledger_line(0, "贪欲束缚", "棱彩") == "① 贪欲束缚（棱彩）",
          _theme.ledger_line(0, "贪欲束缚", "棱彩"))
    check("台账行渲染：tier 缺省省略括号",
          _theme.ledger_line(0, "贪欲束缚", "") == "① 贪欲束缚"
          and _theme.ledger_line(2, "秘术射击", None) == "③ 秘术射击",
          f"{_theme.ledger_line(0, '贪欲束缚', '')!r}")
    check("台账行渲染：脏 tier（纯空白）省略括号",
          _theme.ledger_line(1, "x", "  ") == "② x",
          _theme.ledger_line(1, "x", "  "))
    check("台账行渲染：超带圈数字表回退 N. 不炸",
          _theme.ledger_line(10, "x", "y") == "11. x（y）"
          and _theme.ledger_line(-1, "x", "") == "0. x",
          _theme.ledger_line(10, "x", "y"))
    check("带圈轮序过 emoji 清洗（渲染边界不误伤）",
          _theme.strip_emoji("① 贪欲束缚（棱彩）") == "① 贪欲束缚（棱彩）")

    # UI 消费点接线守卫（防 tier 进 ui_state 后漏接某个面板）
    ui_dir = Path(__file__).resolve().parent.parent / "hexa" / "ui"
    ov_src = (ui_dir / "overlay.py").read_text(encoding="utf-8")
    mw_src = (ui_dir / "main_window.py").read_text(encoding="utf-8")
    check("台账渲染单源接线（overlay/main_window 均走 theme.ledger_line）",
          "ledger_line(" in ov_src and "ledger_line(" in mw_src)
    check("overlay 英雄行接 my_level（Lv. 直出）",
          "my_level" in ov_src and "Lv." in ov_src)


# ── 5. 画面检测状态机 / 坐标 / 记账映射（纯逻辑，离线） ──────────

def test_detect_and_layout():
    print("\n[5] DetectorCore / Layout / CardLedger")
    core = DetectorCore()
    check("初始未激活", core.state == "inactive")
    core.feed_titles(2)
    check("单帧命中不激活（迟滞）", core.state == "inactive")
    core.feed_titles(3)
    check("连续 2 帧命中激活", core.state == "active" and core.round_id == 1)
    core.feed_cards(["贪欲束缚", None, "秘术射击"])
    check("单帧内容不稳定", core.stable_cards is None)
    core.feed_cards(["贪欲束缚", None, "秘术射击"])
    check("稳定 2 帧出结果", core.stable_cards == ["贪欲束缚", None, "秘术射击"])
    core.consume_cards()
    # reroll：内容变化 → 重新等待稳定
    core.feed_cards(["秘术射击", "贪欲束缚", None])
    check("内容变化重置", core.stable_cards is None)
    core.feed_cards(["秘术射击", "贪欲束缚", None])
    check("重扫后稳定", core.stable_cards == ["秘术射击", "贪欲束缚", None])
    # 瞬时漏读容忍（真机 2026-09-27 复盘：流光动画下整帧/部分漏读逐帧交替
    # → 内容永不稳定 → last_cards 空 → 点击记账被静默丢弃、台账空白）
    core3 = DetectorCore()
    core3.feed_titles(2)
    core3.feed_titles(2)
    core3.feed_cards(["贪欲束缚", None, "秘术射击"])
    core3.feed_cards([None, None, None])   # 整帧漏读 = 上帧"子集"
    check("整帧漏读不重置稳定", core3.stable_cards == ["贪欲束缚", None, "秘术射击"])
    core3.consume_cards()
    core3.feed_cards([None, None, None])
    check("漏读帧不重发（闩锁保持）", core3.stable_cards is None)
    check("last_content 含补齐读数", core3.last_content
          == ("贪欲束缚", None, "秘术射击"))
    core3.feed_cards(["秘术射击", "贪欲束缚", None])   # 有槽位读出不同名 = 真变化
    check("真变化不被补齐吞掉", core3.stable_cards is None
          and core3.last_content == ("秘术射击", "贪欲束缚", None))
    core3.feed_cards(["秘术射击", "贪欲束缚", None])
    check("真变化后重新稳定", core3.stable_cards == ["秘术射击", "贪欲束缚", None])
    # 消失迟滞：连续 3 帧无命中
    core.feed_titles(0)
    check("1 帧无命中仍活跃", core.state == "active")
    core.feed_titles(0)
    core.feed_titles(0)
    check("连续 3 帧无命中消失", core.state == "inactive")
    # 再出现 → 轮次 +1
    core.feed_titles(2)
    core.feed_titles(2)
    check("再出现轮次递增", core.state == "active" and core.round_id == 2)

    # Layout：默认 16:9 → 像素；21:9 中心锚定
    lay = Layout()
    px = lay.to_pixels(1920, 1080)
    cards = px["cards"]
    check("卡片像素在屏内", all(0 <= r[0] and r[0] + r[2] <= 1920 and
                                0 <= r[1] and r[1] + r[3] <= 1080 for r in cards))
    check("三卡片水平有序", cards[0][0] < cards[1][0] < cards[2][0])
    # 默认布局卡片必须覆盖卡名行（真值 y≈0.398~0.427H）——历史缺陷：cards
    # 从名行下方开始导致游戏内永不识别
    check("卡片含名行带", all(r[1] <= 0.396 * 1080 and r[1] + r[3] >= 0.43 * 1080
                              for r in cards), str(cards))
    # rerolls ×3：默认布局 3 个刷新按钮，屏内、有序、且在卡片下方（不交叠）
    rrs = px["rerolls"]
    check("rerolls 三个且屏内", len(rrs) == 3 and
          all(0 <= r[0] and r[0] + r[2] <= 1920 and r[1] + r[3] <= 1080
              for r in rrs), str(rrs))
    check("rerolls 有序且低于卡片", rrs[0][0] < rrs[1][0] < rrs[2][0]
          and all(r[1] >= c[1] + c[3] for r, c in zip(rrs, cards)))
    wide = lay.to_pixels(3440, 1440)  # 21:9
    wcx = wide["cards"][1][0] + wide["cards"][1][2] / 2
    check("21:9 中心锚定", abs(wcx - 3440 / 2) < 120, f"cx={wcx}")
    # 往返一致性（H 单位换算无损）
    lay2 = Layout(lay.as_169())
    check("Layout 往返一致", lay2.title_bands == lay.title_bands
          and lay2.cards == lay.cards and lay2.rerolls == lay.rerolls)

    # 旧标定兼容：单 reroll 文件可读取（复制三份），其余区域照常
    legacy = {"units": "h",
              "title_bands": lay.title_bands, "cards": lay.cards,
              "reroll": lay.rerolls[0]}
    lay_old = Layout(legacy)
    check("旧单 reroll 兼容读取", len(lay_old.rerolls) == 3
          and all(r == lay.rerolls[0] for r in lay_old.rerolls))

    # _regions_valid：卡片交叠的垃圾推导必须被拒（默认布局须通过）
    from hexa.core.screen_detect import ScreenDetector
    det_v = ScreenDetector(kb, type("StubOcr", (), {"available": True})())
    check("默认布局过区域校验", det_v._regions_valid(lay.as_169()))
    overlapping = {"title_bands": lay.as_169()["title_bands"],
                   "cards": [[0.20, 0.18, 0.20, 0.49],
                             [0.35, 0.18, 0.20, 0.49],
                             [0.60, 0.18, 0.20, 0.49]],
                   "rerolls": lay.as_169()["rerolls"]}
    check("卡片交叠拒绝落盘", not det_v._regions_valid(overlapping))

    # 回归：活跃期自愈标定分支曾误写 self.MIN_TITLE_HITS（常量定义在
    # DetectorCore 上），每帧 AttributeError 被线程兜底吞掉 → 活跃期卡片
    # 识别整体失效且日志刷屏。桩掉截屏/OCR 后跑两帧全帧识别，on_cards 必须触发
    import numpy as _np
    det_a = ScreenDetector(kb, type("StubOcr", (), {"available": True})(),
                           layout=Layout(lay.as_169()))
    det_a._screen_size = lambda: (1920, 1080)
    det_a._grab = lambda: _np.zeros((1080, 1920, 3), dtype=_np.uint8)
    _cards3 = ["有始有终", "黎明使者的坚决", "鲨鱼诱饵"]
    det_a._ocr_title_strips = lambda strips: (3, list(_cards3))
    det_a._ocr_cards = lambda frame, rects, prev_texts=None: (list(_cards3), True)
    det_a._auto_calibrate_frame = lambda frame: None
    det_a.core.state = "active"
    _got = []
    det_a.on_cards = lambda cards, rid: _got.append((list(cards), rid))
    _aerr = ""
    try:
        det_a._tick()
        det_a._tick()
    except Exception as e:  # noqa: BLE001
        _aerr = repr(e)
    check("活跃期全帧识别不抛 MIN_TITLE_HITS",
          bool(_got) and _got[0][0] == _cards3, _aerr)

    # 点击时刻补扫：识别未稳定时的记账兜底（真机 2026-09-28 复盘：
    # 界面刚出现的窗口期点击被静默丢弃 → 台账缺记录）。补扫必须直接
    # 消费 recognize 原文——经 _ocr_cards@72 预过滤时库外文本早被置
    # None，留痕恒 raw=None（2026-09-29 核验实锤后改直连）
    ch0 = cards[0][3] or 1
    _raw_hit = [("「有始有终」", [8, int(0.45 * ch0), 120, 40], 0.95)]
    _raw_miss = [("无漆安途", [8, int(0.45 * ch0), 120, 40], 0.95)]

    class _SyncOcr:
        available = True
        out = _raw_hit

        @staticmethod
        def recognize(image):
            return list(_SyncOcr.out)

        @staticmethod
        def match_augment(text, threshold=72):
            # 镜像真实引擎：先清洗标点（ocr_engine.py:77-80）再匹配；
            # 库名恒命中；库外文本低于任意正阈值，仅 threshold=0
            # （模糊兜底）返回最低分候选
            cleaned = "".join(
                ch for ch in text
                if ch.isalnum() or "\u4e00" <= ch <= "\u9fff")
            if cleaned in _cards3:
                return (cleaned, 99)
            return None if threshold > 0 else (cleaned or text, 0)

    det_a.ocr = _SyncOcr()
    got_raw = det_a.sync_ocr_card_raw(0)
    check("点击补扫命中：raw=装饰原文（非归一化名）",
          got_raw == (_cards3[0], "「有始有终」"), str(got_raw))
    check("薄壳 sync_ocr_card 返回库名", det_a.sync_ocr_card(0) == _cards3[0])
    _SyncOcr.out = _raw_miss
    got_miss = det_a.sync_ocr_card_raw(1)
    check("点击补扫库外名：raw 留原文（不再恒 None）",
          got_miss == (None, "无漆安途"), str(got_miss))
    check("补扫越界安全", det_a.sync_ocr_card(9) is None)

    # 点击证据黑匣子（2026-09-29 台账复发案）：定格帧经 capture_sink
    # 落盘（IO 策略在 app 侧，核心层只回调）；补扫 crop 透传复用同一
    # 张——截图与识别消费同一像素；sink 抛异常不影响返回 crop
    _sunk = []

    def _sink(idx, crop, tag):
        _sunk.append((idx, tag))
        return f"{tag}_stub_card{idx + 1}.png"

    det_a.capture_sink = _sink
    crop_e, img_e = det_a.capture_click_evidence(1, tag="click")
    check("capture_click_evidence：sink 回调并返回文件名",
          crop_e is not None and img_e == "click_stub_card2.png"
          and _sunk == [(1, "click")], str(_sunk))
    det_a.capture_sink = lambda *a: (_ for _ in ()).throw(RuntimeError("x"))
    crop_x, img_x = det_a.capture_click_evidence(0)
    check("sink 抛异常不崩：返回 (crop, None)", crop_x is not None
          and img_x is None)
    det_a.capture_sink = None
    crop_n, img_n = det_a.capture_click_evidence(0)
    check("sink 未接（None）：返回 (crop, None)", crop_n is not None
          and img_n is None)

    _grab_seen = []
    det_a._grab_card_crop = lambda i: _grab_seen.append(i) or None
    _SyncOcr.out = _raw_hit      # 前面用例切到了 miss mock，恢复命中口径
    thru = det_a.sync_ocr_card_raw(2, crop=crop_e)
    check("补扫 crop 透传：外部定格帧直接分析、不再内部抓帧",
          _grab_seen == [] and thru == (_cards3[0], "「有始有终」"),
          f"grabs={_grab_seen} thru={thru}")
    del det_a._grab_card_crop

    # 记账描述补录（升级：无尽之刃案 20261014）：快选时 on_cards 稳定门
    # 未及触发，该轮描述 OCR 从未跑过——已选海克斯卡面原文从此缺库。
    # async_ocr_card_desc 消费点击定格帧的描述带：短行(<6)滤掉、按 y 排
    # 序拼接、OCR 异常回调 None（不入账不炸）。
    class _DescOcr:
        available = True
        out = [("暴击时造成随机额外暴击伤害", [0, 130, 200, 30], 0.9),
               ("名行", [0, 40, 60, 20], 0.9),
               ("你的无尽之刃获得升级", [0, 100, 200, 30], 0.9)]

        @staticmethod
        def recognize(image):
            return list(_DescOcr.out)

    det_a.ocr = _DescOcr()
    import numpy as _np2
    _card_crop = _np2.zeros((300, 200, 3), dtype=_np2.uint8)
    _desc_got = []
    det_a.async_ocr_card_desc(_card_crop,
                              lambda t: _desc_got.append(t))
    deadline = time.time() + 6
    while time.time() < deadline and not _desc_got:
        time.sleep(0.02)
    check("记账描述补录：短行滤掉+按 y 拼接",
          _desc_got == ["你的无尽之刃获得升级暴击时造成随机额外暴击伤害"],
          str(_desc_got))

    class _BoomOcr:
        available = True

        @staticmethod
        def recognize(image):
            raise RuntimeError("ocr boom")

    det_a.ocr = _BoomOcr()
    _desc_got2 = []
    det_a.async_ocr_card_desc(_card_crop,
                              lambda t: _desc_got2.append(t))
    deadline = time.time() + 6
    while time.time() < deadline and not _desc_got2:
        time.sleep(0.02)
    check("记账描述补录：OCR 异常回调 None（降级不入账）",
          _desc_got2 == [None], str(_desc_got2))
    det_a.ocr = _SyncOcr()

    # save_layout 并发原子性（检测线程自愈 × 手动标定线程两写者回归）：
    # 交错写后文件必须仍是完整 JSON，且无 .tmp 残留
    import tempfile as _tempfile
    import threading as _threading
    from pathlib import Path as _Path
    import json as _json
    from hexa.core import screen_detect as _sd
    regions_ok = lay.as_169()
    with _tempfile.TemporaryDirectory() as td:
        old_dir, _sd.CALIB_DIR = _sd.CALIB_DIR, _Path(td)
        try:
            errs = []

            def _writer(tag):
                try:
                    for _ in range(30):
                        _sd.save_layout(1234, 567, regions_ok, 0.9)
                except Exception as e:  # noqa: BLE001
                    errs.append(e)
            ts = [_threading.Thread(target=_writer, args=(i,)) for i in range(2)]
            for t in ts:
                t.start()
            for t in ts:
                t.join()
            doc = _json.loads((_Path(td) / "1234x567.json").read_text(
                encoding="utf-8"))
            leftovers = list(_Path(td).glob("*.tmp"))
        finally:
            _sd.CALIB_DIR = old_dir
        check("并发 save_layout 不损坏", not errs and
              doc["regions"]["cards"] == regions_ok["cards"], str(errs))
        check("并发写无 .tmp 残留", not leftovers, str(leftovers))

    # 窗口化/副屏适配：窗口矩形 → 截屏区域/坐标换算（纯函数，不依赖真窗口）
    check("客户区→mss截屏区域参数", capture_region(100, 50, 1600, 900) ==
          {"left": 100, "top": 50, "width": 1600, "height": 900}
          and capture_region(-1920, 200, 1280, 720)["left"] == -1920)
    check("整屏覆盖判定", is_fullscreen_cover((0, 0, 1920, 1080), 1920, 1080)
          and not is_fullscreen_cover((8, 31, 1912, 1049), 1920, 1080)
          and not is_fullscreen_cover((0, 0, 1600, 900), 1920, 1080))
    # Layout 绑定窗口：默认输出屏幕坐标（+原点偏移，鼠标落点记账直读），
    # canvas=True 输出画布坐标（截屏帧裁剪）；旧调用方的过期入参被覆盖
    lay_w = Layout()
    lay_w.bind_window((100, 50, 1600, 900))
    px_win = lay_w.to_pixels(1920, 1080)             # 过期的整屏入参
    px_cvs = lay_w.to_pixels(1920, 1080, canvas=True)
    w0, c0 = px_win["cards"][0], px_cvs["cards"][0]
    check("绑定窗口输出屏幕坐标",
          w0[:2] == [100 + c0[0], 50 + c0[1]] and w0[2:] == c0[2:],
          str((w0, c0)))
    check("画布坐标按客户区尺寸换算",
          all(0 <= r[0] and r[0] + r[2] <= 1600 and 0 <= r[1]
              and r[1] + r[3] <= 900 for r in px_cvs["cards"] + px_cvs["rerolls"]),
          str(px_cvs["cards"] + px_cvs["rerolls"]))
    lay_w.bind_window(None)
    check("解绑恢复整屏坐标", lay_w.to_pixels(1920, 1080) ==
          Layout().to_pixels(1920, 1080))

    # 鼠标落点 → 卡片序号
    rects = [tuple(r) for r in px["cards"]]
    cl = CardLedger(rects_provider=lambda: rects)
    inside = (rects[1][0] + 5, rects[1][1] + 5)
    check("落点映射卡片2", cl.card_at(*inside) == 1)
    check("空白处无映射", cl.card_at(5, 5) is None)
    check("point_in_rect", point_in_rect(10, 10, [5, 5, 10, 10])
          and not point_in_rect(16, 10, [5, 5, 10, 10]))

    # MouseLedger 矩形归一化：单矩形/列表/None
    from hexa.core.mouse_ledger import MouseLedger
    check("归一化单矩形", MouseLedger._as_rect_list([1, 2, 3, 4]) == [[1, 2, 3, 4]])
    check("归一化矩形列表", MouseLedger._as_rect_list(
        [[1, 2, 3, 4], [5, 6, 7, 8]]) == [[1, 2, 3, 4], [5, 6, 7, 8]])
    check("归一化空值", MouseLedger._as_rect_list(None) == []
          and MouseLedger._as_rect_list([]) == [])

    # 点击记账证据门：迟滞窗口内的点击也要能记账（台账空白根因回归）
    check("无证据默认不记账", det_v.recent_hex_activity() is False)
    det_v.core.state = "active"
    check("活跃期允许记账", det_v.recent_hex_activity() is True)
    det_v.core.state = "inactive"

    # on_cards 发射门：≥2 个有效库名才上报（复用上面 det_v 实例）
    check("发射门：全有效名 3", det_v.count_valid_cards(
        [REAL_AUG, REAL_AUG, REAL_AUG]) == 3)
    check("发射门：单名+垃圾 1（拒发）", det_v.count_valid_cards(
        [REAL_AUG, "幻觉卡名文本", None]) == 1)
    check("发射门：两个真名过门", det_v.count_valid_cards(
        ["贪欲束缚", REAL_AUG, None]) >= 2)


# ── 6. AI 引擎（FakeClient，不联网） ─────────────────────────────

class FakeSettings:
    """Settings 协议子集（get/set），预置 AI 开 + 两槽位已配置"""

    def __init__(self, budget=0, min_interval=0.0):   # 默认随产品：0 = 不限
        self._d = {
            "ai": {"enabled": True, "budget_per_game": budget,
                   "min_interval": min_interval},
            "system1": {"model": "fake-flash", "price_in": 0.8, "price_out": 2.7},
            "system2": {"model": "fake-max", "price_in": 2.4, "price_out": 9.6},
            "triggers": {},
        }

    def get(self, *keys, default=None):
        node = self._d
        for k in keys:
            if not isinstance(node, dict) or k not in node:
                return default
            node = node[k]
        return node

    def get_float(self, *keys, default):
        try:
            return float(self.get(*keys, default=default))
        except (TypeError, ValueError):
            return default

    def resolve_api_key(self, slot):
        # Settings.resolve_api_key 的明文分支（冒烟不依赖环境变量兜底）
        return str(self.get(slot, "api_key", default="") or "").strip()

    def set(self, *keys_and_value):
        *keys, value = keys_and_value
        node = self._d
        for k in keys[:-1]:
            node = node.setdefault(k, {})
        node[keys[-1]] = value


class FakeClient:
    """LLMClient 协议子集：按脚本依次返回 canned 文本；记录调用"""

    def __init__(self, script):
        self.script = list(script)   # 每次调用弹出一个（耗尽则返回 "{}"）
        self.calls = []
        self.usage = UsageStats()
        self.slot = "fake"

    @property
    def configured(self):
        return True

    def chat(self, system, user, max_tokens=None, json_mode=True,
                 purpose=""):
        self.calls.append(user)   # 存完整 user（重试带因等断言要看尾部）
        text = self.script.pop(0) if self.script else "{}"
        self.usage.add(100, 50)
        return text, {"model": "fake", "latency": 0.01,
                      "tokens_in": 100, "tokens_out": 50}


def build_ai_engine(script_s2=(), script_s1=(), budget=0, min_interval=0.0):
    st = FakeSettings(budget=budget, min_interval=min_interval)
    delegate = RuleDecisionEngine(kb, rules)
    c2 = FakeClient(list(script_s2))
    c1 = FakeClient(list(script_s1))
    from hexa.ai import system1, system2
    eng = AIDecisionEngine(delegate, st, c2, c1, system2, system1)
    return eng, c1, c2


def test_ai_engine():
    print("\n[6] AI 引擎（FakeClient）")
    hero = "暗裔剑魔"
    # ---- System2 正常生成（canned 合法 JSON，全部真实名字） ----
    top = kb.top_augments(hero, 10)
    pool = kb.core_item_pool(hero)
    ctx_json = {
        "briefing": "敌方坦克偏多，优先破甲开局",
        "augment_affinity": [{"name": n, "bias": "ad", "note": "测试"} for n in top],
        "opening_items": [{"combo": pool[:1] or ["长剑"], "when": "标准"},
                          {"combo": ["多兰之刃"], "when": "进攻"},
                          {"combo": ["红水晶"], "when": "防守"}],
        "builds": [{"name": "爆杀流", "path": "ad", "items": pool[:4],
                    "note": "主线"}],
        "skill_order": "主E副W",  # 狂厄蔷薇案：模型偏离 OP.GG 事实（剑魔真值 主Q副E）
        "component_rules": [{"item": "考尔菲德的战锤",
                             "upgrade_to": pool[0] if pool else "星蚀",
                             "hold_when": "钱不够先留"}],
        "augment_item_links": [{"augment": top[0], "shift": "偏 ad",
                                "reason": "测试联动"}],
    }
    import json as _json
    eng, c1, c2 = build_ai_engine(script_s2=[_json.dumps(ctx_json)])
    results = []
    eng.bind(lambda kind, payload, serial: results.append((kind, payload, serial)))
    eng.start_game(hero, ["暗裔剑魔"], ["黑暗之女"])
    deadline = time.time() + 5
    while eng.cache.get() is None and time.time() < deadline:
        time.sleep(0.02)
    ctx = eng.cache.get()
    check("System2 上下文生成", ctx is not None and ctx.source == "ai")
    check("亲和表有效", ctx and len(ctx.augment_affinity) == 10)
    check("开局定调随 ctx 生成（briefing 字段贯通）",
          ctx and ctx.briefing == "敌方坦克偏多，优先破甲开局",
          str(ctx.briefing if ctx else None))
    check("加点数据优先（模型输出不覆盖 OP.GG 事实）",
          kb.skill_advice(hero)["priority"] == "主Q副E"
          and eng.skill_order(hero) == "主Q副E",
          f"ctx说 主E副W / 引擎回 {eng.skill_order(hero)}")
    check("规则模式无 ctx 时加点", RuleDecisionEngine(kb, rules)
          .skill_order(hero) == "主Q副E")
    check("方案池查询（pool_for 首方案序）",
          ctx and ctx.pool_for("ad") == pool[:4],
          str(ctx.pool_for("ad") if ctx else None))
    # ---- Prompt 强化回归：敌方明细管道 / 幽灵字段清除 / 语义标签 ----
    check("engine 敌方明细（名+伤害+Role 画像数据直出）",
          eng._enemy_detail() == ["黑暗之女(ap,Mage/Support)"],
          str(eng._enemy_detail()))
    check("engine 适配池查询（ctx 就绪；路线无匹配→None 回落）",
          eng.pool_for("ad") == pool[:4] and eng.pool_for("tank") is None)
    from hexa.ai import system2 as _s2
    check("System2 无幽灵字段指令（is_upgrade/置信度指向不存在的 schema 字段）",
          "is_upgrade 标记" not in _s2.SYSTEM_PROMPT
          and "标注置信度" not in _s2.SYSTEM_PROMPT)
    aug_line = _s2._fmt_augments(kb, hero)
    check("海克斯名单带 KB 语义标签（bias 等，防零先验考幻觉）",
          "bias=" in aug_line, aug_line[:80])
    comp_line = _s2._fmt_enemy_comp(kb, ["九尾妖狐", "暗裔剑魔", "牛头酋长"])
    # 画像原样直出（damage+Role），治疗/坦克识别交给模型判断
    check("敌方构成行（画像数据直出，零语义加工）",
          "九尾妖狐(ap,Mage/Assassin)" in comp_line
          and "暗裔剑魔(ad,Fighter)" in comp_line
          and "牛头酋长(ap,Tank/Support)" in comp_line, comp_line)
    cleaned = _s2.validate_and_clean(_json.loads(_json.dumps(ctx_json)),
                                     kb, hero)
    check("component_rules 已移除（零消费输出不再生成；旧输入键被忽略）",
          "component_rules" not in cleaned)
    # ---- builds 方案校验（防幻觉/碎件/坏 path/杂项守卫/去重） ----
    bad_builds = _s2.validate_and_clean({
        "augment_affinity": [{"name": n, "bias": "ad", "note": "t"}
                             for n in top],
        "opening_items": [{"combo": ["长剑"], "when": "标准"},
                          {"combo": ["多兰之刃"], "when": "进攻"},
                          {"combo": ["红水晶"], "when": "防守"}],
        "builds": [
            {"name": "杂项流", "path": "ad",
             "items": ["属性加成", "锯齿短匕", "焚天", "星蚀"], "note": "x"},
            {"name": "碎件流", "path": "ad", "items": ["长剑"], "note": "x"},
            {"name": "坏path流", "path": "apx",
             "items": ["长剑", "焚天", "星蚀"], "note": "x"},
            {"name": "幻觉流", "path": "ad",
             "items": ["不存在的装备", "长剑", "焚天"], "note": "x"},
            {"name": "越界锚流", "path": "ad",
             "items": ["长剑", "焚天", "星蚀"], "note": "x"},
        ],
        "skill_order": "主Q副E",
        "augment_item_links": []}, kb, hero)
    got_b = bad_builds["builds"]
    check("builds 校验：杂项守卫/碎件剔除/坏path剔除/幻觉名过滤/越界锚剔除",
          len(got_b) == 1 and got_b[0]["name"] == "杂项流"
          and got_b[0]["items"] == ["锯齿短匕", "焚天", "星蚀"], str(got_b))
    # ---- System1 出门装精修（异步回调） ----
    threat = ThreatProfile(ap_count=2)
    base = eng.opening_candidates(top[0], threat, serial=1)
    check("出门装同步规则底线", len(base) == 3)
    order = [p["name"] for p in _json.dumps({}) and []]  # noqa: F841（占位说明）
    c1.script.append(_json.dumps({"picks": [
        {"name": "红水晶", "reason": "对面法伤多"},
        {"name": "多兰之刃", "reason": "标准"},
        {"name": "幻觉装备名", "reason": "应被过滤"}]}))
    eng.opening_candidates(top[0], threat, serial=2)
    deadline = time.time() + 5
    while not any(r[0] == KIND_OPENING for r in results) and time.time() < deadline:
        time.sleep(0.02)
    opening_payloads = [p for k, p, _s in results if k == KIND_OPENING]
    check("出门装 AI 精修回调", bool(opening_payloads))
    if opening_payloads:
        names = [c.name for c in opening_payloads[-1]]
        check("AI 精修防幻觉过滤", "幻觉装备名" not in names and len(names) == 3,
              str(names))
    # ---- System1 下一件 + 守门 ----
    c1.script.append(_json.dumps({"picks": [
        {"name": pool[0], "reason": "版本答案"},
        {"name": pool[1] if len(pool) > 1 else "焚天", "reason": "次选"}]}))
    eng.next_candidates(["多兰之刃"], 3000, "ad", threat, serial=3, reason="event")
    deadline = time.time() + 5
    while not any(r[0] == KIND_NEXT for r in results) and time.time() < deadline:
        time.sleep(0.02)
    next_payloads = [p for k, p, _s in results if k == KIND_NEXT]
    check("下一件 AI 精修回调", bool(next_payloads))
    if next_payloads:
        check("精修保持候选内",
              all(kb.valid_item(c.name) for c in next_payloads[-1]))
    # ---- 海克斯时刻评级精修 ----
    c1.script.append(_json.dumps({"grades": [
        {"name": top[0], "grade": "S", "reason": "版本亲和第一"}]}))
    ret = eng.rank_cards(hero, top[:3], [], [], threat, serial=4)
    check("评级 AI 在途标记（先显卡名后放评级）",
          isinstance(ret, tuple) and len(ret[0]) == 3 and ret[1] is True,
          str(ret[1] if isinstance(ret, tuple) else ret))
    eng_nosub, _c1x, _c2x = build_ai_engine()   # 未 start_game：ctx 未就绪
    check("ctx 未就绪不进评级等待态（基准直显）",
          eng_nosub.rank_cards(hero, top[:3], [], [], None, 1)[1] is False)
    check("规则引擎评级无等待态（基准直显）",
          RuleDecisionEngine(kb, rules)
          .rank_cards(hero, top[:3], [], [], None, 1)[1] is False)
    deadline = time.time() + 5
    got_ranks = None
    while time.time() < deadline:
        got_ranks = getattr(eng, "_last_rank_result", None)
        r0 = [p for k, p, _s in results if k == "augment_ranks"]
        if r0:
            got_ranks = r0[-1]
            break
        time.sleep(0.02)
    # 评级回包新口径是 {"ranks","fit"} dict（套路接入案 20261130），断言
    # 前取 ranks；旧口径 list 原样透传（防串局窗口内两类回包并存）
    got_ranks = (got_ranks.get("ranks")
                 if isinstance(got_ranks, dict) else got_ranks)
    check("评级 AI 精修回调", got_ranks is not None and got_ranks[0]["grade"] == "S",
          str(got_ranks[:1] if got_ranks else None))

    # ---- 描述自举：卡面原文进评级 prompt（20261013 大法师案）----
    # 真机实锤：标签库把 大法师 标成 ap/法穿/爆发，原文是技能花费返还——
    # 描述（事实直出）必须进 prompt 且声明冲突时以描述为准
    c1.script.append(_json.dumps({"grades": [
        {"name": top[0], "grade": "A", "reason": "描述实锤跟随"}]}))
    ret = eng.rank_cards(hero, top[:3], [], [], threat, serial=5,
                         desc_fetcher=lambda: {
                             top[0]: "施放一个技能会返还另一个随机技能的花费，数额相当于30%原技能冷却时间。"})
    check("评级描述自举在途标记", isinstance(ret, tuple) and ret[1] is True,
          str(ret[1] if isinstance(ret, tuple) else ret))
    deadline = time.time() + 5

    def _ranks_of(p):
        return (p.get("ranks") if isinstance(p, dict) else p) or []

    while time.time() < deadline and not any(
            k == "augment_ranks" and _ranks_of(p)
            and _ranks_of(p)[0]["grade"] == "A"
            for k, p, _s in results):
        time.sleep(0.02)
    check("评级 prompt 带卡面原文描述", "返还另一个随机技能" in c1.calls[-1],
          c1.calls[-1][:120])
    check("评级 prompt 声明描述优先", "以描述为准" in c1.calls[-1])
    check("规则引擎接受描述参数不派发",
          RuleDecisionEngine(kb, rules)
          .rank_cards(hero, top[:3], [], [], None, 1,
                      desc_fetcher=lambda: None)[1] is False)

    # ---- 预算守门：budget=2 时第 3 次 periodic 不发调用 ----
    eng_b, c1b, _c2b = build_ai_engine(
        script_s2=[_json.dumps(ctx_json)], budget=2)
    eng_b.bind(lambda *a: None)
    eng_b.start_game(hero, ["暗裔剑魔"], ["黑暗之女"])
    deadline = time.time() + 5
    while eng_b.cache.get() is None and time.time() < deadline:
        time.sleep(0.02)
    eng_b.opening_candidates(top[0], threat, serial=11)   # 1 次
    time.sleep(0.3)
    eng_b.next_candidates(["多兰之刃"], 0, "ad", threat, serial=12,
                          reason="event")                 # 2 次
    time.sleep(0.3)
    calls_after_budget = len(c1b.calls)
    eng_b.next_candidates(["多兰之刃"], 0, "ad", threat, serial=13,
                          reason="event")                 # 超预算，不调用
    time.sleep(0.3)
    check("预算守门生效", len(c1b.calls) == calls_after_budget == 2,
          f"calls={len(c1b.calls)}")

    # ---- 预算 0 = 不限次（2026-09-30 默认）：连续占用远超旧上限仍放行 ----
    eng_u, _c1u, _c2u = build_ai_engine(budget=0)
    ok_unl = all(eng_u._try_reserve() for _ in range(30)) \
        and eng_u._calls == 30
    check("预算 0 = 不限次", ok_unl, f"calls={eng_u._calls}")

    # ---- 间隔守门：min_interval 很大时 periodic 被压制，event 不受限 ----
    eng_i, c1i, _ = build_ai_engine(script_s2=[_json.dumps(ctx_json)],
                                    min_interval=3600)
    eng_i.bind(lambda *a: None)
    eng_i.start_game(hero, ["暗裔剑魔"], ["黑暗之女"])
    deadline = time.time() + 5
    while eng_i.cache.get() is None and time.time() < deadline:
        time.sleep(0.02)
    eng_i._last_refine["next_items"] = time.time()  # 模拟刚精修过
    eng_i.next_candidates(["多兰之刃"], 0, "ad", threat, serial=21,
                          reason="periodic")
    time.sleep(0.3)
    check("间隔守门压制 periodic", len(c1i.calls) == 0, f"calls={len(c1i.calls)}")
    eng_i.next_candidates(["多兰之刃"], 0, "ad", threat, serial=22, reason="event")
    time.sleep(0.5)
    check("event 不受间隔守门", len(c1i.calls) >= 1, f"calls={len(c1i.calls)}")

    # ---- System2 幻觉/坏 JSON → 规则版上下文降级 ----
    eng_bad, _c1b2, _c2b2 = build_ai_engine(
        script_s2=["{\"augment_affinity\": [{\"name\": \"幻觉海克斯\"}]}",
                   "not a json"])
    eng_bad.bind(lambda *a: None)
    eng_bad.start_game(hero, ["暗裔剑魔"], ["黑暗之女"])
    deadline = time.time() + 5
    while eng_bad.cache.get() is None and time.time() < deadline:
        time.sleep(0.02)
    ctx_bad = eng_bad.cache.get()
    check("坏输出降级规则版 Context",
          ctx_bad is not None and ctx_bad.source == "rule", str(ctx_bad.source if ctx_bad else None))
    # 回归：降级版联动的海克斯名也须过 B 层校验（曾硬编码"心之刚"——
    # 不在 229 名单内，AI 路径有 validate_and_clean 过滤、降级路径没有）
    bad_links = ctx_bad.augment_item_links if ctx_bad else []
    check("降级联动名全过海克斯校验",
          bad_links and all(kb.valid_augment(l["augment"]) for l in bad_links),
          str([l.get("augment") for l in bad_links]))

    # ---- System2 重试带失败原因（原样重发等于再掷同一次骰子） ----
    eng_rt, _c1rt, c2rt = build_ai_engine(
        script_s2=["not a json", _json.dumps(ctx_json)])
    eng_rt.bind(lambda *a: None)
    eng_rt.start_game(hero, ["暗裔剑魔"], ["黑暗之女"])
    deadline = time.time() + 6
    while eng_rt.cache.get() is None and time.time() < deadline:
        time.sleep(0.02)
    check("System2 重试上下文附上次失败原因",
          len(c2rt.calls) == 2 and "上一次输出未通过校验" in c2rt.calls[1],
          f"calls={len(c2rt.calls)}")


def test_ai_build_pool():
    print("\n[6c] AI 适配出装方案池（方案制 schema → 规则底线/System1 权衡）")
    import json as _json
    hero = "暗裔剑魔"
    tp = ThreatProfile()

    # ---- 规则层 pool 参数：池序即主线；模型产出仍过杂项/幻觉/异路线过滤 ----
    pool = ["不存在的装备", "属性加成", "焚天", "星蚀", "死亡之舞", "荆棘之甲"]
    seq = rules.build_sequence([], "ad", tp, hero=hero, pool=pool)
    names = [c.name for c in seq]
    check("方案池主线过滤幻觉/杂项",
          "不存在的装备" not in names and "属性加成" not in names
          and seq and seq[0].name == "焚天"
          and "核心装" in seq[0].reason, str(names))
    cands = rules.next_item_candidates([], "ad", tp, hero=hero, limit=5,
                                       pool=pool)
    check("方案池下一件带适配序文案（区别于 OP.GG 高频）",
          cands and cands[0].name == "焚天" and "适配方案" in cands[0].reason,
          str([(c.name, c.reason) for c in cands[:2]]))
    seq_none = rules.build_sequence([], "ad", tp, hero=hero)
    check("pool=None 回 OP.GG 现状（规则兜底不变）",
          seq_none and seq_none[0].name == "锯齿短匕",
          str([c.name for c in seq_none]))

    # ---- 降级 rule_context 同步方案制（OP.GG 组合 → 方案） ----
    from hexa.ai import system2 as _s2x
    rcx = _s2x.ChampionContext(_s2x.rule_context(kb, hero), hero,
                               source="rule")
    check("降级 Context 方案制（path 投票 + pool_for 可查）",
          rcx.builds and rcx.builds[0]["path"] == "ad"
          and rcx.pool_for("ad") and rcx.skill_order_text() == "主Q副E",
          str(rcx.builds)[:120])
    from hexa.ai import system1
    from hexa.core.rules_engine import Candidate as _Cand
    line = system1._builds_line(rcx, "ad")
    check("降级上下文方案段照常渲染",
          "本局适配出装方案" in line and "（AD）" in line, line[:100])

    # ---- engine 接线：ctx 就绪后 base 跟随 current_path 切方案池 ----
    two_builds = {
        "augment_affinity": [{"name": n, "bias": "ad", "note": "t"}
                             for n in kb.top_augments(hero, 8)],
        "opening_items": [{"combo": ["长剑"], "when": "标准"},
                          {"combo": ["多兰之刃"], "when": "进攻"},
                          {"combo": ["红水晶"], "when": "防守"}],
        "builds": [
            {"name": "爆杀流", "path": "ad",
             "items": ["焚天", "星蚀", "死亡之舞"], "note": "主线"},
            {"name": "消耗流", "path": "ap",
             "items": ["黯炎火炬", "瑞莱的冰晶节杖", "灭世者的死亡之帽"],
             "note": "海克斯偏AP时切换"}],
        "skill_order": "主Q副E",
        "augment_item_links": []}
    eng, _c1, _c2 = build_ai_engine(script_s2=[_json.dumps(two_builds)])
    check("ctx 未就绪 pool_for 为 None（回 OP.GG 池）",
          eng.pool_for("ad") is None and eng._extra_allowed() == [])
    eng.bind(lambda *a: None)
    eng.start_game(hero, [hero], ["黑暗之女"])
    deadline = time.time() + 6
    while eng.cache.get() is None and time.time() < deadline:
        time.sleep(0.02)
    check("engine.pool_for 当前路线方案池",
          eng.pool_for("ad")[:3] == ["焚天", "星蚀", "死亡之舞"],
          str(eng.pool_for("ad")))
    base_ap = eng.next_candidates(["长剑"], 0, "ap", ThreatProfile(),
                                  serial=1, reason="event")
    check("base 跟随 current_path 切池（海克斯偏 AP 场景）",
          base_ap and [c.name for c in base_ap][:2]
          == ["黯炎火炬", "瑞莱的冰晶节杖"],
          str([c.name for c in base_ap]))
    base_ad = eng.next_candidates(["长剑"], 0, "ad", ThreatProfile(),
                                  serial=2, reason="event")
    check("base 回切 AD 方案池", base_ad and base_ad[0].name == "焚天",
          str([c.name for c in base_ad]))
    extra = eng._extra_allowed()
    check("跨方案白名单=全方案并集（杂项过滤）",
          "黯炎火炬" in extra and "焚天" in extra, str(extra))

    # ---- System1 跨方案改选：extra_allowed 进 allowed，防幻觉边界不变 ----
    class _CapX:
        configured = True
        usage = UsageStats()

        def __init__(self):
            self.user = ""

        def chat(self, system, user, max_tokens=None, json_mode=True,
                 purpose=""):
            self.user = user
            return (_json.dumps({"picks": [
                {"name": "黯炎火炬", "reason": "海克斯全偏AP"},
                {"name": "焚天", "reason": "主线"}]}), {})
    ctx2b = _s2x.ChampionContext(two_builds, hero)
    capx = _CapX()
    out = system1.suggest_next(capx, ctx2b, ["长剑"], 900, "ad", "威胁", [],
                               [_Cand("焚天", "r", price=3000)],
                               extra_allowed=extra)
    check("System1 跨方案取件（其他方案件进 picks）",
          out and out[0]["name"] == "黯炎火炬", str(out))
    capx2 = _CapX()
    out2 = system1.suggest_next(capx2, ctx2b, ["长剑"], 900, "ad", "威胁", [],
                                [_Cand("焚天", "r", price=3000)],
                                extra_allowed=[])
    # 无 extra_allowed：模型给的黯炎火炬不在候选内 → 有效项<2 → 回规则版
    check("无白名单时跨方案名触发规则版回退",
          out2 and out2[0]["name"] == "焚天", str(out2))

    # ---- 开放提名（钢化你心案 20261015）：池外 1 件点名装备可进推荐 ----
    # 16.20 数据把心之钢从狼人核心线摘掉，而海克斯"钢化你心"卡面点名
    # "需求：持有【心之钢】"——System1 拿到描述事实后须能提名池外件；
    # 引擎侧逐字校验（真实装备+地图可买+杂项+已拥有），防幻觉边界不破。
    class _CapNom:
        configured = True
        usage = UsageStats()

        def __init__(self, picks):
            self.picks = picks
            self.user = ""

        def chat(self, system, user, max_tokens=None, json_mode=True,
                 purpose=""):
            self.user = user
            return (_json.dumps({"picks": self.picks}), {})

    cand_pool = [_Cand("焚天", "r", price=3000),
                 _Cand("破败王者之刃", "r2", price=3200)]
    cap_nom = _CapNom([{"name": "心之钢", "reason": "钢化你心要求持有"},
                       {"name": "焚天", "reason": "主线"},
                       {"name": "破败王者之刃", "reason": "次序"}])
    nom_ok = system1.suggest_next(
        cap_nom, ctx2b, ["长剑"], 900, "ad", "威胁", [], cand_pool,
        allow_nomination=True)
    check("提名规则随 allow_nomination 进 prompt",
          "开放提名" in cap_nom.user, cap_nom.user[-120:])
    check("开放提名：池外件带 nominated 标记保留且置顶",
          nom_ok and nom_ok[0]["name"] == "心之钢"
          and nom_ok[0].get("nominated") is True
          and [p["name"] for p in nom_ok[1:]] == ["焚天", "破败王者之刃"],
          str(nom_ok))
    nom_two = system1.suggest_next(
        _CapNom([{"name": "心之钢", "reason": "提名"},
                 {"name": "巨人腰带", "reason": "越界第二件"},
                 {"name": "焚天", "reason": "主线"}]),
        ctx2b, ["长剑"], 900, "ad", "威胁", [], cand_pool,
        allow_nomination=True)
    check("开放提名：至多 1 件清单外（越界第二件丢弃）",
          sum(1 for p in nom_two if p.get("nominated")) == 1
          and "巨人腰带" not in {p["name"] for p in nom_two}, str(nom_two))
    nom_off = system1.suggest_next(
        _CapNom([{"name": "心之钢", "reason": "提名"},
                 {"name": "焚天", "reason": "主线"}]),
        ctx2b, ["长剑"], 900, "ad", "威胁", [], cand_pool)
    check("默认不开提名：池外名丢弃并触发规则版回退",
          nom_off and all(not p.get("nominated") for p in nom_off)
          and nom_off[0]["name"] == "焚天", str(nom_off))

    # ---- 引擎接线：提名件过校验链才进推荐 ----
    eng_n, _c1n, _c2n = build_ai_engine(
        script_s2=[_json.dumps(two_builds)],
        script_s1=[
            _json.dumps({"picks": [
                {"name": "心之钢", "reason": "钢化你心点名持有"},
                {"name": "焚天", "reason": "主线"}]}),
            _json.dumps({"picks": [
                {"name": "魔法心之刃", "reason": "幻觉提名"},
                {"name": "焚天", "reason": "主线"},
                {"name": "星蚀", "reason": "次序"}]}),
            _json.dumps({"picks": [
                {"name": "心之钢", "reason": "已拥有仍提名"},
                {"name": "焚天", "reason": "主线"}]})])
    got_n = []
    eng_n.bind(lambda kind, payload, serial: got_n.append((kind, payload,
                                                           serial)))
    eng_n.start_game(hero, [hero], ["黑暗之女"])
    deadline = time.time() + 6
    while eng_n.cache.get() is None and time.time() < deadline:
        time.sleep(0.02)
    eng_n.next_candidates(["长剑"], 900, "ad", ThreatProfile(),
                          serial=11, reason="event")
    eng_n.next_candidates(["长剑"], 900, "ad", ThreatProfile(),
                          serial=12, reason="event")
    eng_n.next_candidates(["心之钢", "长剑"], 900, "ad", ThreatProfile(),
                          serial=13, reason="event")
    deadline = time.time() + 6
    while sum(1 for k, _p, _s in got_n if k == KIND_NEXT) < 3 \
            and time.time() < deadline:
        time.sleep(0.02)
    by_serial = {s: p for k, p, s in got_n if k == KIND_NEXT}
    nom_payload = by_serial.get(11) or []
    check("引擎侧提名件过校验进推荐（心之钢 3000G 置顶）",
          nom_payload and nom_payload[0].name == "心之钢"
          and nom_payload[0].price == 3000, str(nom_payload))
    hall_payload = by_serial.get(12) or []
    check("引擎侧幻觉提名丢弃，池内件照常",
          hall_payload and all(c.name != "魔法心之刃" for c in hall_payload)
          and [c.name for c in hall_payload] == ["焚天", "星蚀"],
          str(hall_payload))
    owned_payload = by_serial.get(13) or []
    check("引擎侧已拥有提名丢弃（与 2026-09-27 排除口径一致）",
          owned_payload and all(c.name != "心之钢" for c in owned_payload),
          str(owned_payload))

    # ---- 会话级：KIND_CTX 就绪自动刷新建议（方案池替换 OP.GG 兜底） ----
    s7 = GameSession(kb, rules)
    eng7, _f1, _f2 = build_ai_engine(script_s2=[_json.dumps(two_builds)])
    s7.engine = eng7
    eng7.bind(s7._on_engine_result)
    s7.on_game_start({"ally": [hero], "enemy": ["黑暗之女"],
                      "my_hero": hero, "source": "test"})
    s7.on_in_progress()
    s7.record_augment(REAL_AUG)
    s7.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["长剑"],
                             my_gold=800))
    deadline = time.time() + 8
    while time.time() < deadline:
        s = s7.suggestion
        if (s and s.kind == "next_items" and s.candidates
                and s.candidates[0].name == "焚天"):
            break
        time.sleep(0.02)
    s = s7.suggestion
    check("KIND_CTX 就绪自动刷新（规则底线切方案池）",
          s and s.kind == "next_items"
          and s.candidates and s.candidates[0].name == "焚天",
          s.render() if s else "no suggestion")


# ── 6d. System2 选人期预派发（ctx 提前到阵容锁定，开局复用零调用） ──

def _make_ctx_json(hero):
    """构造指定英雄的合法 System2 canned 输出（全部真实库内名字）"""
    import json as _json
    top = kb.top_augments(hero, 10)
    pool = kb.core_item_pool(hero)
    return _json.dumps({
        "augment_affinity": [{"name": n, "bias": "ad", "note": "测试"}
                             for n in top],
        "opening_items": [{"combo": pool[:1] or ["长剑"], "when": "标准"},
                          {"combo": ["多兰之刃"], "when": "进攻"},
                          {"combo": ["红水晶"], "when": "防守"}],
        "builds": [{"name": "爆杀流", "path": "ad", "items": pool[:4],
                    "note": "主线"}],
        "skill_order": "主Q副E",
        "augment_item_links": [],
    })


class _GatedRoutedClient(FakeClient):
    """门闩 + 按英雄路由的假 System2 客户端。

    多个预生成在途并发时结果确定（按 prompt 头"英雄：X"路由 canned 输出，
    与线程完成次序无关）；calls 在 gate 等待前记录=派发即计数。"""

    def __init__(self, routes):
        super().__init__([])
        self.routes = dict(routes)     # hero → canned 文本
        self.gate = threading.Event()

    def chat(self, system, user, max_tokens=None, json_mode=True,
                 purpose=""):
        self.calls.append(user)
        self.gate.wait(timeout=5)
        hero = user.split("英雄：", 1)[1].split("\n", 1)[0]
        text = self.routes.get(hero, "{}")
        self.usage.add(100, 50)
        return text, {"model": "fake", "latency": 0.01,
                      "tokens_in": 100, "tokens_out": 50}


def _wait_ctx(eng, key, timeout=5.0):
    deadline = time.time() + timeout
    while not eng.cache.ready_for(key) and time.time() < deadline:
        time.sleep(0.02)
    return eng.cache.ready_for(key)


def _wait_calls(client, n, timeout=5.0):
    """等待后台线程把派发计入 calls（线程调度滞后，轮询防假失败）"""
    deadline = time.time() + timeout
    while len(client.calls) < n and time.time() < deadline:
        time.sleep(0.02)
    return len(client.calls)


def test_ctx_early_dispatch():
    """20261013 ctx 迟到案：System2 原在 GameStart 才派发生成 ChampionContext，
    海克斯大乱斗第一个海克斯出现很早，ctx 迟到最伤。改为选人期阵容锁定
    （my_hero 就位）即后台预生成，开局按 (hero, ally, enemy) 阵容键命中
    复用（零新增 LLM 调用、零等待）：
    ①选人锁定→ctx 只生成 1 次→开局复用不再调用；
    ②选人期换人（骰子）→缓存失效并重派，旧在途结果按键丢弃；
    ③开局时 ctx 未就绪→未预生成照旧派发不炸，已预生成在途则等待不重复派发；
    ④选人后 reset/重排→旧 serial/旧 ctx 不覆盖新局；
    ⑤纯规则模式零 LLM 调用零行为变化；
    ⑥选人期派发计入本局预算（>0 占名额、<=0 不限）；
    ⑦连续两局同阵容（prepare 幂等早退+开局同键复用）：上一局的预算余量
    与 token 花费不带入第二局——"本局 ¥"清零重算、System1 名额重置；
    本局选人期预生成的花费/名额仍延续到本局（20261013 复核案）。
    """
    print("\n[6d] System2 选人期预派发（ctx 提前案）")
    from hexa.ai.system2 import ContextCache as _CC

    hero_a, hero_b = "暗裔剑魔", "黑暗之女"
    key_a = _CC.make_key(hero_a, [hero_a, "寒冰射手"], ["牛头酋长"])
    key_b = _CC.make_key(hero_b, [hero_b, "寒冰射手"], ["牛头酋长"])

    # ---- ① 选人锁定→生成 1 次→开局同键复用（引擎级） ----
    eng, _c1, c2 = build_ai_engine(script_s2=[_make_ctx_json(hero_a)])
    results = []
    eng.bind(lambda k, p, s: results.append((k, p, s)))
    eng.prepare_game(hero_a, [hero_a, "寒冰射手"], ["牛头酋长"])
    check("①选人锁定即生成 ctx", _wait_ctx(eng, key_a))
    check("①选人期只发 1 次 System2", len(c2.calls) == 1, f"{len(c2.calls)}")
    check("①选人期 KIND_CTX 已发", any(k == "ctx" for k, _, _ in results))
    eng.start_game(hero_a, [hero_a, "寒冰射手"], ["牛头酋长"])
    time.sleep(0.3)
    check("①开局复用零新增调用", len(c2.calls) == 1, f"{len(c2.calls)}")
    check("①开局方案池立即可用", eng.pool_for("ad") is not None)
    check("①开局预算窗延续选人期（预生成计入）", eng._calls == 1,
          str(eng._calls))
    # 键归一：ally 含我（LCU 口径）与不含我（Live 快照兜底口径）同键
    eng_n, _c1n, c2n = build_ai_engine(script_s2=[_make_ctx_json(hero_a)])
    eng_n.prepare_game(hero_a, [hero_a, "寒冰射手"], ["牛头酋长"])
    _wait_ctx(eng_n, key_a)
    eng_n.start_game(hero_a, ["寒冰射手"], ["牛头酋长"])   # 快照口径不含我
    time.sleep(0.3)
    check("①键归一（ally 含我/不含我同键复用）", len(c2n.calls) == 1,
          f"{len(c2n.calls)}")

    # ---- ② 选人期换人（骰子）→失效重派，旧在途结果按键丢弃 ----
    eng_d, _c1d, _c2d = build_ai_engine()
    eng_d.client_s2 = _GatedRoutedClient({hero_a: _make_ctx_json(hero_a),
                                          hero_b: _make_ctx_json(hero_b)})
    eng_d.bind(lambda *a: None)
    eng_d.prepare_game(hero_a, [hero_a, "寒冰射手"], ["牛头酋长"])
    check("②首次选人派发 A", _wait_calls(eng_d.client_s2, 1) == 1, f"{len(eng_d.client_s2.calls)}")
    eng_d.prepare_game(hero_b, [hero_b, "寒冰射手"], ["牛头酋长"])  # 骰子换人
    check("②换人即重派 B（A 仍在途）", _wait_calls(eng_d.client_s2, 2) == 2,
          f"{len(eng_d.client_s2.calls)}")
    eng_d.client_s2.gate.set()
    check("②换人后缓存为新英雄", _wait_ctx(eng_d, key_b)
          and eng_d.cache.get().hero == hero_b)
    eng_d.start_game(hero_b, [hero_b, "寒冰射手"], ["牛头酋长"])
    time.sleep(0.3)
    check("②开局复用 B 零第三次调用", len(eng_d.client_s2.calls) == 2, f"{len(eng_d.client_s2.calls)}")

    # ---- ③ 开局时 ctx 未就绪：未预生成照旧派发；在途则等待不重复派发 ----
    eng3, _c13, _c23 = build_ai_engine()
    eng3.client_s2 = _GatedRoutedClient({hero_a: _make_ctx_json(hero_a)})
    eng3.bind(lambda *a: None)
    eng3.start_game(hero_a, [hero_a, "寒冰射手"], ["牛头酋长"])  # 直接开局
    check("③未预生成开局照旧派发", _wait_calls(eng3.client_s2, 1) == 1,
          f"{len(eng3.client_s2.calls)}")
    eng3.client_s2.gate.set()
    check("③开局派发 ctx 正常落位不炸", _wait_ctx(eng3, key_a))
    eng4, _c14, _c24 = build_ai_engine()
    eng4.client_s2 = _GatedRoutedClient({hero_a: _make_ctx_json(hero_a)})
    eng4.bind(lambda *a: None)
    eng4.prepare_game(hero_a, [hero_a, "寒冰射手"], ["牛头酋长"])
    _wait_calls(eng4.client_s2, 1)     # 预生成在途（gate 未放行）
    eng4.start_game(hero_a, [hero_a, "寒冰射手"], ["牛头酋长"])
    time.sleep(0.3)
    check("③开局遇在途预生成不重复派发", len(eng4.client_s2.calls) == 1,
          f"{len(eng4.client_s2.calls)}")
    eng4.client_s2.gate.set()
    check("③在途预生成落位后开局可用", _wait_ctx(eng4, key_a))

    # ---- ④ 选人后 reset/重排→旧 serial/旧 ctx 不覆盖新局（会话级） ----
    sess = GameSession(kb, rules, mouse_stats_fn=lambda: [])
    eng5, _c15, _c25 = build_ai_engine()
    eng5.client_s2 = _GatedRoutedClient({hero_a: _make_ctx_json(hero_a),
                                         hero_b: _make_ctx_json(hero_b)})
    sess.replace_engine(eng5)
    sess.on_champ_select({"ally": [hero_a, "寒冰射手"], "enemy": ["牛头酋长"],
                          "my_hero": hero_a, "source": "test"})
    check("④会话选人期预派发接线", _wait_calls(eng5.client_s2, 1) == 1,
          f"{len(eng5.client_s2.calls)}")
    sess.reset()        # dodge/秒退：会话重置（引擎不动，按键防串局）
    sess.on_champ_select({"ally": [hero_b, "寒冰射手"], "enemy": ["牛头酋长"],
                          "my_hero": hero_b, "source": "test"})
    check("④重排后重派新阵容", _wait_calls(eng5.client_s2, 2) == 2, f"{len(eng5.client_s2.calls)}")
    eng5.client_s2.gate.set()
    check("④旧局在途 ctx 不串入新局",
          _wait_ctx(eng5, key_b) and eng5.cache.get().hero == hero_b)
    sess.on_game_start({"ally": [hero_b, "寒冰射手"], "enemy": ["牛头酋长"],
                        "my_hero": hero_b, "source": "test"})
    time.sleep(0.3)
    check("④新局开局复用（零新增调用）", len(eng5.client_s2.calls) == 2,
          f"{len(eng5.client_s2.calls)}")
    check("④开局复用 KIND_CTX 留痕（复盘时间线）",
          any(e[1] == "engine_ctx" for e in sess.timeline))
    sess.on_end_of_game("EndOfGame")

    # ---- ⑤ 纯规则模式零 LLM 调用零行为变化 ----
    sess_r = GameSession(kb, rules)
    check("⑤规则引擎 prepare 为空操作",
          sess_r.engine.prepare_game(hero_a, [], []) is None)
    sess_r.on_champ_select({"ally": [hero_a], "enemy": [],
                            "my_hero": hero_a, "source": "test"})
    sess_r.on_game_start({"ally": [hero_a], "enemy": ["黑暗之女"],
                          "my_hero": hero_a, "source": "test"})
    check("⑤纯规则模式照常开局", sess_r.stage == "game_start")
    check("⑤纯规则模式零调用零 ctx",
          sess_r.engine.stats()["calls"] == 0
          and sess_r.engine.stats()["ctx_source"] == "-",
          str(sess_r.engine.stats()))
    sess_r.on_end_of_game("EndOfGame")

    # ---- ⑥ 预算守门：选人期派发计入本局预算 ----
    threat = ThreatProfile()
    eng_b1, c1b1, _c2b1 = build_ai_engine(
        script_s2=[_make_ctx_json(hero_a)], budget=1)
    eng_b1.bind(lambda *a: None)
    eng_b1.prepare_game(hero_a, [hero_a], ["牛头酋长"])
    _wait_ctx(eng_b1, _CC.make_key(hero_a, [hero_a], ["牛头酋长"]))
    check("⑥预生成占预算 1 名额", eng_b1._calls == 1, str(eng_b1._calls))
    eng_b1.opening_candidates(kb.top_augments(hero_a, 1)[0], threat, serial=1)
    time.sleep(0.3)
    check("⑥budget=1 时预生成后 System1 不派发", len(c1b1.calls) == 0,
          f"{len(c1b1.calls)}")
    eng_b0, c1b0, _c2b0 = build_ai_engine(
        script_s2=[_make_ctx_json(hero_a)], budget=0)
    eng_b0.bind(lambda *a: None)
    eng_b0.prepare_game(hero_a, [hero_a], ["牛头酋长"])
    _wait_ctx(eng_b0, _CC.make_key(hero_a, [hero_a], ["牛头酋长"]))
    c1b0.script.append('{"picks": [{"name": "红水晶", "reason": "防守"}]}')
    eng_b0.opening_candidates(kb.top_augments(hero_a, 1)[0], threat, serial=2)
    time.sleep(0.5)
    check("⑥budget=0 不限（预生成后 System1 照发）", len(c1b0.calls) == 1,
          f"{len(c1b0.calls)}")

    # ---- ⑦ 连续两局同阵容：本局窗口基线（20261013 复核案回归） ----
    # 复核案：prepare 幂等早退与开局同键复用都不重置本局窗口，上一局
    # 的 token 花费（主窗口"本局 ¥"）与 System1 预算余量直接带进第二局。
    # 修复后开局按"预生成是否属本局选人期"判定：本局预生成→窗延续；
    # 复用上一局 ctx→预算/费用窗清零重算。
    eng_g1, c1g1, c2g1 = build_ai_engine(
        script_s2=[_make_ctx_json(hero_a)])
    eng_g1.bind(lambda *a: None)
    # 第一局：选人预生成 → 开局同键复用（预生成花费属本局，窗口延续）
    eng_g1.prepare_game(hero_a, [hero_a, "寒冰射手"], ["牛头酋长"])
    _wait_ctx(eng_g1, key_a)
    eng_g1.start_game(hero_a, [hero_a, "寒冰射手"], ["牛头酋长"])
    time.sleep(0.3)
    check("⑦第一局复用保留预生成花费（本局 ¥>0）",
          eng_g1.stats()["cost_game"] > 0, str(eng_g1.stats()["cost_game"]))
    check("⑦第一局预算窗延续选人期（_calls=1）", eng_g1._calls == 1,
          str(eng_g1._calls))
    # 第二局：同阵容 prepare 幂等早退（零派发）→ 开局同键复用上一局 ctx
    eng_g1.prepare_game(hero_a, [hero_a, "寒冰射手"], ["牛头酋长"])
    time.sleep(0.2)
    check("⑦第二局选人零新增 System2（幂等早退）", len(c2g1.calls) == 1,
          f"{len(c2g1.calls)}")
    eng_g1.start_game(hero_a, [hero_a, "寒冰射手"], ["牛头酋长"])
    time.sleep(0.3)
    st_g2 = eng_g1.stats()
    check("⑦第二局开局本局 ¥ 清零（上一局花费不带入）",
          st_g2["cost_game"] == 0.0, str(st_g2["cost_game"]))
    check("⑦第二局开局累计花费保留（cost_total 不清）",
          st_g2["cost_total"] > 0, str(st_g2["cost_total"]))
    check("⑦第二局开局仍同键复用（零新增调用）", len(c2g1.calls) == 1,
          f"{len(c2g1.calls)}")

    # 预算余量不跨局：budget=1 时第二局 System1 恢复可派发
    eng_g2, c1g2, _c2g2 = build_ai_engine(
        script_s2=[_make_ctx_json(hero_a)], budget=1)
    eng_g2.bind(lambda *a: None)
    eng_g2.prepare_game(hero_a, [hero_a, "寒冰射手"], ["牛头酋长"])
    _wait_ctx(eng_g2, key_a)
    eng_g2.start_game(hero_a, [hero_a, "寒冰射手"], ["牛头酋长"])  # 第一局开局
    time.sleep(0.2)
    check("⑦第一局预算窗延续（预生成占 1 名额）", eng_g2._calls == 1,
          str(eng_g2._calls))
    eng_g2.prepare_game(hero_a, [hero_a, "寒冰射手"], ["牛头酋长"])  # 幂等早退
    eng_g2.start_game(hero_a, [hero_a, "寒冰射手"], ["牛头酋长"])  # 第二局复用
    time.sleep(0.2)
    check("⑦第二局开局预算窗重置（_calls=0）", eng_g2._calls == 0,
          str(eng_g2._calls))
    c1g2.script.append('{"picks": [{"name": "红水晶", "reason": "防守"}]}')
    eng_g2.opening_candidates(kb.top_augments(hero_a, 1)[0], threat, serial=7)
    time.sleep(0.5)
    check("⑦第二局 System1 恢复可派发（不被上一局余量挤没）",
          len(c1g2.calls) == 1, f"{len(c1g2.calls)}")


def test_session_ai_serial():
    print("\n[6b] GameSession × AI 精修 serial 防旧覆新")
    session = GameSession(
        kb, rules,
        # 复盘 JSON mouse_stats 字段（20261002 寒冰案：鼠标双通道统计窗
        # 随复盘落盘，台账空的局级铁证不必再翻 app_*.log）
        mouse_stats_fn=lambda: [{"ts": 0.0, "hook": 0, "poll": 7,
                                 "dup": 0, "game": True, "warn": False}])
    session.on_game_start({"ally": ["暗裔剑魔"], "enemy": ["黑暗之女"],
                           "my_hero": "暗裔剑魔", "source": "test"})
    session.on_in_progress()
    session.record_augment(REAL_AUG, tier="棱彩")
    serial_at_opening = session.suggestion.serial
    # 旧 serial 的 AI 精修结果（应被忽略）
    session._on_engine_result(KIND_OPENING,
                              [__import__("hexa.core.rules_engine",
                                          fromlist=["Candidate"]).Candidate(
                                  "幻觉覆盖", "旧包")], serial_at_opening - 1)
    check("旧 serial 不覆盖", session.suggestion.source == "rule")
    # 新 serial 覆盖（source→ai）
    from hexa.core.rules_engine import Candidate
    session._on_engine_result(KIND_OPENING,
                              [Candidate("红水晶", "AI 建议防守")],
                              serial_at_opening)
    check("新 serial 覆盖为 ai", session.suggestion.source == "ai"
          and session.suggestion.candidates[0].name == "红水晶")
    # next_items 精修覆盖 + 金币可买性重算
    session.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["多兰之刃"],
                                  my_gold=5000))
    serial_next = session.suggestion.serial
    session._on_engine_result(KIND_NEXT,
                              [Candidate("星蚀", "AI 版本答案", price=3300),
                               Candidate("焚天", "AI 次选", price=3200)],
                              serial_next)
    check("下一件 AI 覆盖", session.suggestion.source == "ai"
          and session.suggestion.candidates[0].name == "星蚀")
    check("AI 覆盖后可买性重算",
          session.suggestion.candidates[0].afford_note == "可购买"
          and "还差" in session.suggestion.candidates[1].afford_note,
          str([(c.name, c.afford_note) for c in session.suggestion.candidates]))
    # 类型不匹配不覆盖
    session._on_engine_result(KIND_NEXT, [Candidate("X", "y")], serial_at_opening)
    check("类型不匹配不覆盖", session.suggestion.candidates[0].name == "星蚀")

    # 回归 2026-09-27 真机：已拥有成品不回推荐 + 可买性按身上小件抵扣
    # （腰带 1000G 在手，推荐件不该按全价报"还差"）
    session.on_snapshot(make_snap(my_hero_en="Aatrox",
                                  my_items=["心之钢", "巨人腰带"], my_gold=846))
    cands = session.suggestion.candidates
    check("已拥有心之钢不出现在推荐",
          "心之钢" not in [c.name for c in cands],
          str([(c.name, c.afford_note) for c in cands]))
    c0 = cands[0]
    exp = c0.price - 846 - kb.items["巨人腰带"]["gold"]
    check("可买性按身上小件抵扣", exp > 0 and c0.afford_note == f"还差{exp:.0f}",
          f"{c0.name} {c0.afford_note}")

    # 复盘日志（结束触发写盘到 log/games/）
    # 草稿周期落盘后，局终写对本局文件是"覆盖"而非"新增"，且局终
    # reset 会清 _review_path——断言语义改为"最新写出的 json 即本局
    # 终态"（测试单线程，局终写必是最新），再以 hero 字段互证。
    import json as _json2
    from hexa.config import BASE_DIR
    games_dir_6b = BASE_DIR / "log" / "games"
    session.on_end_of_game("EndOfGame")
    newest = sorted(games_dir_6b.glob("*.json"),
                    key=lambda p: p.stat().st_mtime)
    review_path = newest[-1] if newest else None
    check("复盘日志落盘", review_path is not None
          and review_path.exists())
    if review_path and review_path.exists():
        doc = _json2.loads(review_path.read_text(encoding="utf-8"))
        check("复盘日志字段", doc.get("hero") == "暗裔剑魔"
              and doc.get("suggestions"), str(doc.get("hero")))
        check("复盘日志含鼠标双通道统计（mouse_stats）",
              doc.get("mouse_stats")
              and doc["mouse_stats"][0]["poll"] == 7
              and doc["mouse_stats"][0]["game"] is True,
              str(doc.get("mouse_stats"))[:100])


# ── 6b+. 建议历史分桶（N2） + 结论指纹去重（N3） ─────────────────

def test_history_buckets_and_fingerprint():
    """N2 复盘分层 + N3 结论指纹去重（20261019 产品评估 §3.2/§3.3/§N2/§N3）。

    ①history 按 kind 分桶：决策类（opening/card_ranks/swap_items/event_note）
      全量保留；next_items 只存结论变化快照——旧平列表 + [-60:] 硬截被
      高频刷新淹没，10 局真机 opening/card_ranks 全集为空（§3.2）。
    ②KIND_OPENING 精修与 KIND_RANKS 档位真正进 history。
    ③结论指纹 = 候选名集合 + 归一化理由 + 金币档：指纹不变则不落位
      （overlay 内容不动）、不写史、不重派 AI；可买性跨档放行；事实位
      变化（升级型海克斯入账）结论未变也重派。min_interval 本身不动
      （§3.3：中位 44.5 次/局重复调用由事实层去重收敛）。
    """
    print("\n[6b+] 建议历史分桶 + 结论指纹去重")
    import json as _json
    from hexa.ai.engine import KIND_RANKS
    from hexa.ai import system1 as _s1x
    from hexa.config import BASE_DIR
    from hexa.core.game_state import Suggestion, _norm_concl
    from hexa.core.rules_engine import Candidate
    from hexa.ui.review import format_review

    # ---- 指纹纯函数：数字漂移 ≠ 新结论；跨档/换名/换理由/换序 = 新结论 ----
    base = Suggestion("next_items",
                      [Candidate("焚天", "版本答案", price=3300,
                                 afford_note="还差600")],
                      note="距焚天还差600，可攒")
    drift = Suggestion("next_items",
                       [Candidate("焚天", "版本答案", price=3300,
                                  afford_note="还差550")],
                       note="距焚天还差550，可攒")
    check("纯金币数字漂移指纹不变（同一结论不重复问）",
          base.fingerprint() == drift.fingerprint())
    cross = Suggestion("next_items",
                       [Candidate("焚天", "版本答案", price=3300,
                                  afford_note="可购买")],
                       note="")
    check("可买性跨档指纹变化（金币跨档允许刷新）",
          base.fingerprint() != cross.fingerprint())
    renamed = Suggestion("next_items",
                         [Candidate("星蚀", "版本答案", price=3300,
                                    afford_note="还差600")],
                         note="距焚天还差600，可攒")
    reworded = Suggestion("next_items",
                          [Candidate("焚天", "另一条理由", price=3300,
                                     afford_note="还差600")],
                          note="距焚天还差600，可攒")
    check("候选名/理由变化指纹变化",
          base.fingerprint() != renamed.fingerprint()
          and base.fingerprint() != reworded.fingerprint())
    check("顺序变化指纹变化（N2 口径：顺序变 = 结论变）",
          Suggestion("next_items", [Candidate("甲", "x"),
                                    Candidate("乙", "y")]).fingerprint()
          != Suggestion("next_items", [Candidate("乙", "y"),
                                       Candidate("甲", "x")]).fingerprint())
    check("归一化只吞数字（可买性档位词原样保留）",
          _norm_concl("还差650") == "还差N" and _norm_concl("可购买") == "可购买")
    check("System1 三条理由各自成立（prompt 层引导，牛头酋长案 §3.3）",
          "各自成立" in _s1x.PICKS_FORMAT
          and "不得把同一条理由原样复制到多条" in _s1x.PICKS_FORMAT)

    # ---- 规则模式会话流：分桶落位 + 写盘新结构 + 读取端双格式 ----
    s = GameSession(kb, rules)
    s.on_game_start({"ally": ["暗裔剑魔"], "enemy": ["黑暗之女"],
                     "my_hero": "暗裔剑魔", "source": "test"})
    s.on_in_progress()
    s.record_augment(REAL_AUG, tier="棱彩")
    check("出门装三选入决策桶",
          s.suggestion.kind == "opening"
          and any(k == "opening" for _, k, _ in s.history["decision"]))
    s.on_hex_ui(True)
    s.rank_augment_cards([REAL_AUG] * 3)
    check("海克斯三选档位入决策桶（N2：此前完全不进 history）",
          any(k == "card_ranks" for _, k, _ in s.history["decision"]))
    s.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["多兰之刃"],
                            my_gold=500))
    check("主线建议入刷新桶", len(s.history["refresh"]) == 1,
          str(len(s.history["refresh"])))
    sug0 = s.suggestion
    # 500→760 跨 250G 签名档（periodic 会重算），但可买性同为「还差N」、
    # 理由/附注归一化后不变 → 结论指纹相同，不落位不写史
    s.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["多兰之刃"],
                            my_gold=760))
    check("金币档内漂移不落位不写史（overlay 内容不动）",
          s.suggestion is sug0 and len(s.history["refresh"]) == 1,
          f"entries={len(s.history['refresh'])}")
    p0 = s.suggestion.candidates[0].price
    s.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["多兰之刃"],
                            my_gold=p0 + 500))
    check("可买性跨档刷新入史",
          len(s.history["refresh"]) == 2
          and s.suggestion.candidates[0].afford_note == "可购买",
          str([(c.name, c.afford_note) for c in s.suggestion.candidates[:1]]))
    s.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["多兰之刃"],
                            my_gold=p0 + 500, enemy_items=["莫雷洛秘典"]))
    check("event_note 入决策桶",
          any(k == "event_note" for _, k, _ in s.history["decision"]))
    games_dir_fp = BASE_DIR / "log" / "games"
    s.on_end_of_game("EndOfGame")
    newest = sorted(games_dir_fp.glob("*.json"), key=lambda p: p.stat().st_mtime)
    doc = (_json.loads(newest[-1].read_text(encoding="utf-8"))
           if newest else {})
    sug = doc.get("suggestions")
    check("复盘按桶落盘（decision/refresh 双桶）",
          isinstance(sug, dict) and set(sug) == {"decision", "refresh"},
          str(type(sug)))
    check("决策桶含 opening/card_ranks/event_note",
          isinstance(sug, dict)
          and {"opening", "card_ranks", "event_note"}
          <= {e.get("kind") for e in sug["decision"]},
          str(sorted({e.get("kind") for e in sug["decision"]}))
          if isinstance(sug, dict) else "")
    check("刷新桶只含 next_items 且只记结论变化（2 次）",
          isinstance(sug, dict)
          and {e.get("kind") for e in sug["refresh"]} <= {"next_items"}
          and len(sug["refresh"]) == 2,
          str(len(sug["refresh"])) if isinstance(sug, dict) else "")
    lines = format_review(doc)
    check("新格式读回（两桶合并计数）",
          isinstance(sug, dict)
          and lines[2].startswith(
              f"建议 {len(sug['decision']) + len(sug['refresh'])} 次"),
          lines[2])
    check("旧平列表读回不崩（向后兼容）",
          format_review({"suggestions": [
              {"ts": 1.0, "kind": "next_items", "text": "旧"}]})[2]
          == "建议 1 次（最近: 旧）")

    # ---- AI 模式：同情形不重派；事实位变化重派；同结论回包不重写 ----
    picks_opening = _json.dumps(
        {"picks": [{"name": "红水晶", "reason": "出门防守"}]})
    picks_v1 = _json.dumps({"picks": [
        {"name": "焚天", "reason": "版本答案先成型"},
        {"name": "星蚀", "reason": "穿甲次选"}]})
    picks_v2 = _json.dumps({"picks": [
        {"name": "星蚀", "reason": "升级目标先出"},
        {"name": "焚天", "reason": "次选"}]})
    eng, c1, _c2 = build_ai_engine(
        script_s2=[_make_ctx_json("暗裔剑魔")],
        script_s1=[picks_opening, picks_v1, picks_v2])
    s2 = GameSession(kb, rules, engine=eng)
    s2.on_game_start({"ally": ["暗裔剑魔"], "enemy": ["黑暗之女"],
                      "my_hero": "暗裔剑魔", "source": "test"})
    s2.on_in_progress()
    deadline = time.time() + 5
    while eng.cache.get() is None and time.time() < deadline:
        time.sleep(0.02)
    s2.record_augment(REAL_AUG, tier="棱彩")
    s2.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["多兰之刃"],
                             my_gold=500))
    deadline = time.time() + 5
    while (len(c1.calls) < 2 or s2.suggestion.source != "ai") \
            and time.time() < deadline:
        time.sleep(0.02)
    check("AI 精修覆盖 + 精修结论入刷新桶",
          s2.suggestion.source == "ai"
          and s2.suggestion.candidates[0].name == "焚天"
          and any("版本答案" in t
                  for _, k, t in s2.history["refresh"]),
          s2.suggestion.source)
    n_calls, n_refresh = len(c1.calls), len(s2.history["refresh"])
    s2._suggest_next_items(reason="event")   # 同情形事件帧（不受 min_interval）
    time.sleep(0.2)
    check("同情形不重派不重记（N3 同一事实不重复问）",
          len(c1.calls) == n_calls and len(s2.history["refresh"]) == n_refresh
          and s2.suggestion.source == "ai",
          f"calls={len(c1.calls)}/{n_calls} "
          f"refresh={len(s2.history['refresh'])}/{n_refresh}")
    s2.record_augment("升级：中娅", round_id=90)
    deadline = time.time() + 5
    while len(c1.calls) < n_calls + 1 and time.time() < deadline:
        time.sleep(0.02)
    check("事实位变化（升级型海克斯入账）结论未变也重派",
          len(c1.calls) == n_calls + 1, f"calls={len(c1.calls)}")

    # ---- KIND_RANKS：档位入决策桶 + 同结论精修不重记 ----
    s3 = GameSession(kb, rules)
    s3.on_game_start({"ally": ["暗裔剑魔"], "enemy": ["黑暗之女"],
                      "my_hero": "暗裔剑魔", "source": "test"})
    s3.on_in_progress()
    s3.on_hex_ui(True)
    s3.rank_augment_cards([REAL_AUG] * 3)
    check("规则基准档位入决策桶",
          sum(1 for _, k, _ in s3.history["decision"]
              if k == "card_ranks") == 1)
    changed = [dict(r, grade=("A" if r["grade"] != "A" else "S"))
               for r in s3.card_ranks]
    s3._on_engine_result(KIND_RANKS, changed, s3._card_serial)
    check("评级结论变化 → 覆盖 + 决策桶新增",
          s3.card_ranks == changed
          and sum(1 for _, k, _ in s3.history["decision"]
                  if k == "card_ranks") == 2,
          str([r["grade"] for r in s3.card_ranks]))
    s3._on_engine_result(KIND_RANKS, [dict(r) for r in changed],
                         s3._card_serial)
    check("同结论评级回包不重记",
          sum(1 for _, k, _ in s3.history["decision"]
              if k == "card_ranks") == 2)


# ── 6b++. 替换精修守卫（M2） + 去重帧不占号（L10，20261020） ──────

def test_swap_refine_guard_and_serial_reuse():
    """满装替换 AI 精修守卫（M2）+ 建议序号落位时占（L10，20261020）。

    ① M2：swap 精修映射回在屏候选对是**原地改写理由**——结论指纹守卫
      必须比对改写前快照；先改写后比对会退化成「改写后 vs 改写后」恒等，
      同顺序换理由的精修被当同结论吞掉而屏已变（source/史不跟进）。
      对照组：原样背回（同序同理由）仍判同结论，不落 AI 不入史。
    ② L10：建议版本号改在 _set_suggestion 真落位时才占——去重跳过的
      空转帧不再预占号，在途旧回包按在屏号仍能认领；新结论真落位推进
      号，旧号回包不覆盖（防旧覆新语义不变）。
    """
    print("\n[6b++] 替换精修守卫（M2） + 去重帧不占号（L10）")
    from hexa.core.rules_engine import Candidate
    from hexa.core.game_state import Suggestion

    # ---- L10：规则版在屏 → 同结论跨档帧不占号 → 在屏号回包仍认领 ----
    s = GameSession(kb, rules)
    s.on_game_start({"ally": ["暗裔剑魔"], "enemy": ["黑暗之女"],
                     "my_hero": "暗裔剑魔", "source": "test"})
    s.on_in_progress()
    s.record_augment(REAL_AUG, tier="棱彩")
    s.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["多兰之刃"],
                            my_gold=500))
    serial0 = s._sug_serial
    n_refresh = len(s.history["refresh"])
    check("前置：规则建议在屏且带在屏号", s.suggestion.source == "rule"
          and s.suggestion.serial == serial0,
          f"serial={serial0} kind={s.suggestion.kind}")
    # 500→760 跨 250G 签名档但同结论指纹 → 去重跳过：序号不推进、史不增
    # （旧码在入口预占号，空转帧即作废在途回包）
    s.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["多兰之刃"],
                            my_gold=760))
    check("去重跳过帧不推进序号不写史（L10：旧码空转帧预占号）",
          s._sug_serial == serial0 and s.suggestion.serial == serial0
          and len(s.history["refresh"]) == n_refresh,
          f"serial={s._sug_serial}/{serial0} "
          f"refresh={len(s.history['refresh'])}/{n_refresh}")
    s._on_engine_result(KIND_NEXT,
                        [Candidate("星蚀", "AI 版本答案", price=3300)],
                        serial0)
    check("在屏号回包仍能认领上屏（source→ai）",
          s.suggestion.source == "ai"
          and s.suggestion.candidates[0].name == "星蚀",
          s.suggestion.source)
    # 新结论（可买性跨档）真落位：占新号；旧号回包不覆盖（防旧覆新不变）
    s.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["多兰之刃"],
                            my_gold=20000))
    serial1 = s.suggestion.serial
    check("新结论真落位推进号（规则版回落在屏）",
          s.suggestion.source == "rule" and serial1 == serial0 + 1
          and s._sug_serial == serial1,
          f"serial={serial1}/{s._sug_serial} source={s.suggestion.source}")
    s._on_engine_result(KIND_NEXT,
                        [Candidate("焚天", "迟到旧包", price=3300)], serial0)
    check("旧号回包不覆盖新落位（防旧覆新不变）",
          s.suggestion.source == "rule"
          and s.suggestion.candidates[0].name != "焚天",
          s.suggestion.candidates[0].name)

    # ---- M2：满装替换精修——同顺序换理由必须落位，原样背回不落位 ----
    full_ap = ["灭世者的死亡之帽", "虚空之杖", "瑞莱的冰晶节杖", "振奋盔甲",
               "残疫", "明朗之靴"]
    s2 = GameSession(kb, rules)
    s2.on_game_start({"ally": ["黑暗之女"],
                      "enemy": ["九尾妖狐", "皎月女神", "乐芙兰", "盲僧",
                                "众星之子"],
                      "my_hero": "黑暗之女", "source": "test"})
    s2.on_in_progress()
    s2.on_snapshot(make_snap(my_hero_en="Annie", my_items=full_ap,
                             my_gold=2000))
    cur = s2.suggestion
    check("前置：满装替换规则版在屏", cur.kind == "swap_items"
          and cur.source == "rule", f"{cur.kind}/{cur.source}")
    serial = cur.serial
    buys = [c.buy for c in cur.candidates]
    reasons0 = [c.reason for c in cur.candidates]
    n_dec = len(s2.history["decision"])
    # 对照组：AI 原样背回（同序同理由）→ 同结论不落 AI 不入史
    s2._on_engine_result(KIND_NEXT,
                         [Candidate(b, r) for b, r in zip(buys, reasons0)],
                         serial)
    check("对照组原样背回：source 保持 rule 不加史",
          s2.suggestion.source == "rule"
          and len(s2.history["decision"]) == n_dec,
          f"{s2.suggestion.source} dec={len(s2.history['decision'])}/{n_dec}")
    # 同顺序换理由 → 精修落位（旧码守卫先改写后比对，恒等吞掉本条）
    ai_txt = [f"AI 认为这件更稳{i}" for i in range(len(buys))]
    s2._on_engine_result(KIND_NEXT,
                         [Candidate(b, r) for b, r in zip(buys, ai_txt)],
                         serial)
    check("同顺序换理由落位 AI（M2：守卫比对改写前快照）",
          s2.suggestion.source == "ai"
          and s2.suggestion.candidates[0].reason == ai_txt[0],
          f"{s2.suggestion.source}/{s2.suggestion.candidates[0].reason}")
    check("决策桶含 AI 文案（满装替换理由重写即入史）",
          len(s2.history["decision"]) == n_dec + 1
          and any("AI 认为这件更稳" in t for _, k, t in s2.history["decision"]
                  if k == "swap_items"),
          str(len(s2.history["decision"])))
    check("_ai_covered 为真（同情形规则版被认定已回答）",
          s2._ai_covered(Suggestion("swap_items", s2.suggestion.candidates,
                                    gold=s2.suggestion.gold,
                                    facts=s2.suggestion.facts)))
    n_dec = len(s2.history["decision"])
    s2._suggest_next_items(reason="event")
    check("后续同情形规则帧不回落不重记（N3 覆盖不闪烁）",
          s2.suggestion.source == "ai"
          and len(s2.history["decision"]) == n_dec,
          f"{s2.suggestion.source} dec={len(s2.history['decision'])}/{n_dec}")
    # 重排回包 → 换序落位（同号继续认领）
    s2._on_engine_result(KIND_NEXT,
                         [Candidate(buys[-1], "AI 置顶换件"),
                          Candidate(buys[0], "次选")], serial)
    check("重排回包落位（同号认领换序新结论）",
          s2.suggestion.source == "ai"
          and [c.buy for c in s2.suggestion.candidates[:2]]
          == [buys[-1], buys[0]],
          str([(c.buy, c.reason) for c in s2.suggestion.candidates[:2]]))


# ── 6d. 复盘结果维度 + 本局账本（N4） ─────────────────────────────

def test_review_ledger():
    """N4 复盘结果维度 + 本局账本（20261019 产品评估 §3.5/§4-N4）。

    ①eog 终局块解析容错：扁平/旧 statistics 数组双 schema、summonerId
      或召唤师名匹配、身份不命中/坏包/未连接一律 None（结果采集绝不
      拖垮终局链，复盘该字段如实缺省）；
    ②快照采集落盘：KDA/召唤师名/累计金钱/装备变更时刻序列随快照更新、
      局终随复盘落盘；官方终局块结果优先于快照末帧；
    ③降级路径：拿不到结果数据（fetcher None / data_stall·秒退跳过名单）
      复盘仍正常落盘，result/kda/item_events 不落键（不编造）；
    ④账本对账纯函数：出门装听劝、海克斯轮次（同轮基准+精修双条按名
      集合合并）、出装建议窗口采纳（next+swap 混序互斥切窗）、分均
      经济；旧文件缺新键对应维度占位不炸。
    """
    print("\n[6d] 复盘结果维度 + 本局账本（N4）")
    import json as _json
    from hexa.config import BASE_DIR
    from hexa.core.lcu import LCUConnector
    from hexa.ui.review import compute_ledger, format_ledger

    # ---- ① eog 终局块解析（注入假 _get_json，零网络） ----
    lcx = LCUConnector(kb)
    check("eog 未连接（无 base_url）直接 None",
          lcx.get_eog_stats() is None)
    lcx.base_url, lcx.auth_token = "https://127.0.0.1:0", "tok"
    lcx._summoner_id, lcx._summoner_name = 42, "测试召唤师"
    flat = {"allPlayers": [
        {"summonerId": 7, "stats": {"WIN": True, "KILLS": 9}},
        {"summonerId": 42, "stats": {"WIN": True, "KILLS": 5,
                                     "DEATHS": 3, "ASSISTS": 12}},
    ]}
    lcx._get_json = lambda ep: flat
    check("eog 扁平 schema：summonerId 命中，胜负+KDA 直读",
          lcx.get_eog_stats(attempts=1) == {
              "result": "win", "kills": 5, "deaths": 3, "assists": 12},
          str(lcx.get_eog_stats(attempts=1)))
    lcx._get_json = lambda ep: {"allPlayers": [{
        "summonerName": "测试召唤师",
        "stats": {"statistics": [
            {"name": "WIN", "value": 0},
            {"name": "CHAMPIONS_KILLED", "value": 2},
            {"name": "NUM_DEATHS", "value": 8},
            {"name": "ASSISTS", "value": 4}]}}]}
    check("eog 旧 statistics 数组 schema：召唤师名命中，WIN=0 判负",
          lcx.get_eog_stats(attempts=1) == {
              "result": "loss", "kills": 2, "deaths": 8, "assists": 4},
          str(lcx.get_eog_stats(attempts=1)))
    lcx._get_json = lambda ep: {"allPlayers": [
        {"summonerId": 7, "stats": {"WIN": True}}]}
    check("eog 身份不命中 → None（宁缺毋滥）",
          lcx.get_eog_stats(attempts=1) is None)
    for bad in (None, {}, {"allPlayers": "oops"},
                {"allPlayers": [None, "x", 3]}):
        lcx._get_json = lambda ep, b=bad: b
        check(f"eog 坏包 → None（{bad!r}）",
              lcx.get_eog_stats(attempts=1) is None)

    # ---- ② 快照采集 + 局终落盘（官方终局块结果优先） ----
    def _fetch():
        return {"result": "win", "kills": 6, "deaths": 2, "assists": 10}

    s = GameSession(kb, rules, result_fetcher=_fetch)
    s.on_game_start({"ally": ["暗裔剑魔"], "enemy": ["黑暗之女"],
                     "my_hero": "暗裔剑魔", "source": "test"})
    s.on_in_progress()
    s.record_augment(REAL_AUG, tier="棱彩")
    s.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["多兰之刃"],
                            my_gold=500, my_kda=(1, 0, 2),
                            summoner="测试召唤师", total_gold=800))
    check("装备变更序列按边沿记录（首帧购买）",
          len(s.item_events) == 1
          and s.item_events[0]["items"] == ["多兰之刃"],
          str(s.item_events))
    s.on_snapshot(make_snap(my_hero_en="Aatrox",
                            my_items=["多兰之刃", "红水晶"], my_gold=900,
                            my_kda=(1, 1, 2), summoner="测试召唤师",
                            total_gold=1500))
    check("装备变更序列第二帧（再买一件）+ KDA/金钱随帧更新",
          len(s.item_events) == 2
          and s.item_events[-1]["items"] == ["多兰之刃", "红水晶"]
          and s.my_kda == (1, 1, 2) and s.total_gold == 1500.0
          and s.summoner_name == "测试召唤师",
          str((s.item_events, s.my_kda, s.total_gold, s.summoner_name)))
    s.on_snapshot(make_snap(my_hero_en="Aatrox",
                            my_items=["多兰之刃", "红水晶"], my_gold=1200))
    check("装备不变的帧不重复记录（按变更边沿）",
          len(s.item_events) == 2, str(len(s.item_events)))
    games_dir_6d = BASE_DIR / "log" / "games"
    s.on_end_of_game("EndOfGame")
    # M6（20261020）：终局块改后台回填线程落盘——断言前必须 join，否则
    # 依赖「回填线程赢得与读文件的竞速」（fetcher 即返时本机常绿，
    # 慢机/CI 会闪）
    if s._eog_thread is not None:
        s._eog_thread.join(timeout=5)
    newest = sorted(games_dir_6d.glob("*.json"), key=lambda p: p.stat().st_mtime)
    doc = (_json.loads(newest[-1].read_text(encoding="utf-8"))
           if newest else {})
    check("终局块结果落盘（result 胜负）", doc.get("result") == "win",
          str(doc.get("result")))
    check("官方终局 KDA 优先于快照末帧",
          doc.get("kda") == {"kills": 6, "deaths": 2, "assists": 10},
          str(doc.get("kda")))
    check("召唤师名/累计金钱/装备变更时刻序列随复盘落盘",
          doc.get("summoner_name") == "测试召唤师"
          and doc.get("total_gold") == 1500.0
          and len(doc.get("item_events") or []) == 2
          and doc["item_events"][-1]["items"] == ["多兰之刃", "红水晶"],
          str((doc.get("summoner_name"), doc.get("total_gold"),
               doc.get("item_events"))))

    # ---- ③ 降级路径：拿不到结果数据，复盘仍正常落盘且不编造 ----
    s2 = GameSession(kb, rules, result_fetcher=lambda: None)
    s2.on_game_start({"ally": ["暗裔剑魔"], "enemy": ["黑暗之女"],
                      "my_hero": "暗裔剑魔", "source": "test"})
    s2.on_in_progress()
    s2.record_augment(REAL_AUG, tier="棱彩")   # 非零内容局才落盘
    s2.on_end_of_game("EndOfGame")
    newest = sorted(games_dir_6d.glob("*.json"), key=lambda p: p.stat().st_mtime)
    doc2 = _json.loads(newest[-1].read_text(encoding="utf-8"))
    check("拿不到结果：复盘照常落盘（hero 等字段在）",
          doc2.get("hero") == "暗裔剑魔" and doc2.get("augments"),
          str(doc2.get("hero")))
    check("拿不到结果：result/kda/item_events/total_gold 不落键（如实缺省）",
          all(k not in doc2 for k in
              ("result", "kda", "item_events", "total_gold")),
          str([k for k in ("result", "kda", "item_events", "total_gold")
               if k in doc2]))
    check("缺结果字段账本渲染不炸（全占位）",
          format_ledger(doc2)[0].startswith("结果: -（未记录）"),
          format_ledger(doc2)[0])
    fetched = {"n": 0}

    def _count():
        fetched["n"] += 1
        return {"result": "win", "kills": 1, "deaths": 1, "assists": 1}

    s3 = GameSession(kb, rules, result_fetcher=_count)
    s3.on_game_start({"ally": ["暗裔剑魔"], "enemy": ["黑暗之女"],
                      "my_hero": "暗裔剑魔", "source": "test"})
    s3.on_in_progress()
    s3.record_augment(REAL_AUG, tier="棱彩")
    s3.on_end_of_game("data_stall")
    s3.on_game_start({"ally": ["暗裔剑魔"], "enemy": ["黑暗之女"],
                      "my_hero": "暗裔剑魔", "source": "test"})
    s3.on_in_progress()
    s3.record_augment(REAL_AUG, tier="棱彩")
    s3.on_end_of_game("dodge_requeue")
    check("data_stall/秒退重开不取终局块（跳过名单）",
          fetched["n"] == 0, str(fetched["n"]))

    # ---- ③+ 官方终局块后台回填（M6 20261020）：PhaseMachine 线程不再
    #      同步等 REST——on_end_of_game 立即返回，复盘先按快照口径落盘
    #      （官方块缺省），结果由 daemon 线程按文件补写；只碰文件不回流
    #      会话态（会话已 reset，字段属于下一局） ----
    gate6 = threading.Event()

    def _slow_fetch():
        gate6.wait(5)   # 延迟放行：模拟 PreEndOfGame 端点就绪延迟
        return {"result": "win", "kills": 7, "deaths": 4, "assists": 8}

    s4 = GameSession(kb, rules, result_fetcher=_slow_fetch)
    s4.on_game_start({"ally": ["暗裔剑魔"], "enemy": ["黑暗之女"],
                      "my_hero": "暗裔剑魔", "source": "test"})
    s4.on_in_progress()
    s4.record_augment(REAL_AUG, tier="棱彩")
    t_eog = time.time()
    s4.on_end_of_game("EndOfGame")
    newest6 = sorted(games_dir_6d.glob("*.json"), key=lambda p: p.stat().st_mtime)
    doc4 = (_json.loads(newest6[-1].read_text(encoding="utf-8"))
            if newest6 else {})
    check("终局回调立即返回（回填线程在途，不拖状态机事件链）",
          time.time() - t_eog < 0.3 and s4._eog_thread is not None
          and s4._eog_thread.is_alive(),
          f"dt={time.time() - t_eog:.3f} "
          f"thread={s4._eog_thread is not None}")
    check("复盘先按快照口径落盘（官方块未回，result/kda 暂缺不编造）",
          doc4.get("hero") == "暗裔剑魔" and "result" not in doc4
          and "kda" not in doc4, str(sorted(doc4)))
    gate6.set()
    s4._eog_thread.join(timeout=5)
    doc4 = _json.loads(newest6[-1].read_text(encoding="utf-8"))
    check("join 后官方 result/KDA 已按文件回填",
          doc4.get("result") == "win"
          and doc4.get("kda") == {"kills": 7, "deaths": 4, "assists": 8},
          str((doc4.get("result"), doc4.get("kda"))))
    check("回填不回流会话态（game_result 仍空，不泄进下一局）",
          s4.game_result is None, str(s4.game_result))

    # 复盘文件被删：回填放弃且不另起文件。fetcher 延迟放行——先删文件
    # 再放行，防回填先完成与断言删文件竞速（exists 检查与写回间的
    # TOCTOU 窗离线咬不住，生产会话侧从不删复盘文件，无此窗口）
    gone6 = threading.Event()

    def _gone_fetch():
        gone6.wait(5)
        return {"result": "loss", "kills": 0, "deaths": 9, "assists": 1}

    s5 = GameSession(kb, rules, result_fetcher=_gone_fetch)
    s5.on_game_start({"ally": ["暗裔剑魔"], "enemy": ["黑暗之女"],
                      "my_hero": "暗裔剑魔", "source": "test"})
    s5.on_in_progress()
    s5.record_augment(REAL_AUG, tier="棱彩")
    s5.on_end_of_game("EndOfGame")
    newest5 = sorted(games_dir_6d.glob("*.json"), key=lambda p: p.stat().st_mtime)
    target5 = newest5[-1]
    n_at_eog = len(list(games_dir_6d.glob("*.json")))
    target5.unlink()
    gone6.set()
    s5._eog_thread.join(timeout=5)
    check("复盘文件被删：回填放弃且不另起文件",
          not target5.exists()
          and len(list(games_dir_6d.glob("*.json"))) == n_at_eog - 1,
          f"files={len(list(games_dir_6d.glob('*.json')))}//{n_at_eog}")

    # ---- 读取端复用（L8 20261020）：experiments/replay_history 的
    #      nearest_recorded 改走 review._suggestion_entries——N2 后落盘
    #      为按 kind 分桶 dict，裸迭代 suggestions 会把桶键当条目 ----
    import importlib.util as _ilu
    _rh_path = (Path(__file__).resolve().parent.parent / "experiments"
                / "replay_history.py")
    _spec = _ilu.spec_from_file_location("_smoke_replay_history", _rh_path)
    _rh = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(_rh)
    near = _rh.nearest_recorded({"suggestions": {"decision": [
        {"ts": 10.0, "kind": "next_items", "text": "甲"},
        {"ts": 40.0, "kind": "card_ranks", "text": "乙"}],
        "refresh": [{"ts": 25.0, "kind": "next_items", "text": "丙"}]}}, 24.0)
    check("nearest_recorded 认 N2 分桶 dict（取最近条，不 TypeError）",
          near is not None and near.get("text") == "丙", str(near))
    check("nearest_recorded 旧平列表/缺键安全（None 不炸）",
          (_rh.nearest_recorded({"suggestions": [
              {"ts": 1.0, "kind": "opening", "text": "旧"}]}, 5.0) or {}
          ).get("text") == "旧"
          and _rh.nearest_recorded({}, 5.0) is None)


    # ---- ④ 账本对账纯函数（时间对齐，无名单无阈值） ----
    doc_led = {
        "hero": "寒冰", "duration_s": 1200.0, "result": "win",
        "kda": {"kills": 5, "deaths": 3, "assists": 12},
        "total_gold": 12240.0, "summoner_name": "测试召唤师",
        "augments": [
            {"name": "贪欲束缚", "tier": "棱彩", "ts": 300.0},
            {"name": "炼狱之刃", "tier": "黄金", "ts": 900.0}],
        "item_events": [
            {"ts": 310.0, "items": ["多兰之刃"]},
            {"ts": 620.0, "items": ["多兰之刃", "焚天"]},
            {"ts": 700.0, "items": ["多兰之刃", "焚天", "自然之力"]}],
        "suggestions": {"decision": [
            {"ts": 295.0, "kind": "card_ranks",
             "text": "① 贪欲束缚（S）—— 主C\n② 铁婕的守护（A）—— 承伤\n"
                     "③ 黑暗收割（B）—— 收割"},
            {"ts": 298.0, "kind": "card_ranks",
             "text": "① 贪欲束缚（S）—— 主C精修\n② 铁婕的守护（A）—— 承伤\n"
                     "③ 黑暗收割（B）—— 收割"},
            {"ts": 300.0, "kind": "opening",
             "text": "[推荐1] 多兰之刃 —— 进攻\n[推荐2] 红水晶 —— 防守\n"
                     "(首个海克斯【贪欲束缚】已联动)"},
            {"ts": 890.0, "kind": "card_ranks",
             "text": "① 炼狱之刃（A）—— 输出\n② 守护天使（S）—— 保命\n"
                     "③ 黑暗收割（B）—— 收割"}],
            "refresh": [
                {"ts": 600.0, "kind": "next_items",
                 "text": "出装主线（金币 500）\n① 焚天（3300G，还差2800）"
                         "—— 版本答案\n② 星蚀（3200G，还差5800）—— 次选"},
                {"ts": 690.0, "kind": "next_items",
                 "text": "出装主线（金币 900）\n① 无尽之刃（3400G）—— 答案"},
                {"ts": 695.0, "kind": "swap_items",
                 "text": "满六神装 · 替换建议\n① 🔄 卖红水晶 → 买自然之力"
                         "（差价800G，现金足够）—— 补魔抗"}]},
    }
    led = compute_ledger(doc_led)
    check("账本：出门装推荐集与实买对上（同帧交集=听劝）",
          led["opening"]["candidates"] == ["多兰之刃", "红水晶"]
          and led["opening"]["bought"] == ["多兰之刃"]
          and led["opening"]["adopted"] is True,
          str(led["opening"]))
    check("账本：海克斯同轮基准+精修双条合并（分母不虚增）",
          len(led["hex_rounds"]) == 2, str(len(led["hex_rounds"])))
    r1, r2 = led["hex_rounds"]
    check("账本：第1轮窗口跨精修条目，选中卡+推荐位次正确",
          r1["picked"] == "贪欲束缚" and r1["adopted"] is True
          and r1["rank"] == 1
          and [(o["name"], o["grade"]) for o in r1["options"]]
          == [("贪欲束缚", "S"), ("铁婕的守护", "A"), ("黑暗收割", "B")],
          str(r1))
    check("账本：第2轮窗口（末轮到局终）选中与位次正确",
          r2["picked"] == "炼狱之刃" and r2["adopted"] is True
          and r2["rank"] == 1, str(r2))
    check("账本：出装建议窗口采纳（next 命中/不命中 + swap 买件命中）",
          led["items"] == {"suggested": 3, "adopted": 2, "has_buys": True},
          str(led["items"]))
    check("账本：结果直出 + 分均经济折算（12240G/20min=612）",
          led["result"] == "win" and led["kda"]["kills"] == 5
          and led["gpm"] == 612.0 and led["summoner_name"] == "测试召唤师",
          str((led["result"], led["kda"], led["gpm"])))
    rows = format_ledger(doc_led)
    check("账本渲染：结果行 胜负·KDA·分均·召唤师名",
          rows[0] == "结果: 胜 · KDA 5/3/12 · 分均 612G · 测试召唤师",
          rows[0])
    check("账本渲染：出门装听劝行",
          rows[1] == "出门装: 推荐 多兰之刃/红水晶 → 实买 多兰之刃（✓听劝）",
          rows[1])
    check("账本渲染：海克斯汇总+逐轮行（含推荐位次）",
          rows[2] == "海克斯: 2/2 轮选中推荐卡"
          and "第1轮 ①贪欲束缚（S） ②铁婕的守护（A） ③黑暗收割（B）"
              " → 选 贪欲束缚（推荐第1位）✓" in rows[3]
          and "→ 选 炼狱之刃（推荐第1位）✓" in rows[4],
          str(rows[2:5]))
    check("账本渲染：出装采纳行",
          rows[5] == "出装采纳: 建议 3 次 · 采纳 2 次", rows[5])

    # 未听劝/选卡未记录/买序列缺失等如实呈现
    doc_miss = {
        "augments": [], "item_events": [{"ts": 100.0, "items": ["破败王者之刃"]}],
        "suggestions": {"decision": [
            {"ts": 50.0, "kind": "opening",
             "text": "[推荐1] 多兰之刃 —— 进攻"}],
            "refresh": [
                {"ts": 60.0, "kind": "next_items",
                 "text": "出装主线\n① 无尽之刃（3400G）—— 答案"}]}}
    led_m = compute_ledger(doc_miss)
    check("账本：未听劝（实买在推荐集外）+ 台账无选择（未判定）",
          led_m["opening"]["adopted"] is False
          and led_m["opening"]["bought"] == ["破败王者之刃"]
          and led_m["hex_rounds"] == []
          and led_m["items"]["adopted"] == 0,
          str(led_m))
    check("账本渲染：未听劝行如实标注",
          "未听劝" in format_ledger(doc_miss)[1], format_ledger(doc_miss)[1])

    # 旧文件（无新键）与空 dict：占位不炸
    led_old = compute_ledger({"hero": "寒冰", "suggestions": [
        {"ts": 1.0, "kind": "opening",
         "text": "[推荐1] 红水晶 —— 旧格式"}]})
    check("旧文件：opening 可对账但实买未记录（不编造）",
          led_old["opening"]["candidates"] == ["红水晶"]
          and led_old["opening"]["bought"] == []
          and led_old["opening"]["adopted"] is None
          and led_old["items"]["suggested"] == 0,
          str(led_old))
    rows_old = format_ledger({})
    check("空 dict：账本全占位不炸",
          rows_old[0] == "结果: -（未记录）"
          and rows_old[1] == "出门装: -（无推荐记录）"
          and rows_old[2] == "海克斯: -（无三选评级记录）"
          and rows_old[3] == "出装采纳: -（无建议记录）",
          str(rows_old))

    # ---- ④+ 窗口锚与末条 opening（M3/M5 20261020）：同轮"基准+精修"
    #      合并不再把窗口锚右移到精修条；出门装双条取末条（屏上精修版）
    #      对账——真机双 opening 同 ts，规则版在屏时间为零 ----
    doc_m3 = {
        "augments": [{"name": "贪欲束缚", "tier": "棱彩", "ts": 296.0}],
        "item_events": [],
        "suggestions": {"decision": [
            {"ts": 295.0, "kind": "card_ranks",
             "text": "① 贪欲束缚（A）—— 主C\n② 铁婕的守护（A）—— 承伤\n"
                     "③ 黑暗收割（B）—— 收割"},
            {"ts": 298.0, "kind": "card_ranks",
             "text": "① 贪欲束缚（S）—— 主C精修\n② 铁婕的守护（A）—— 承伤\n"
                     "③ 黑暗收割（B）—— 收割"}],
            "refresh": []}}
    led3 = compute_ledger(doc_m3)
    check("账本：点击落在基准与精修之间仍归本轮（合并不右移窗口锚）",
          len(led3["hex_rounds"]) == 1
          and led3["hex_rounds"][0]["picked"] == "贪欲束缚"
          and led3["hex_rounds"][0]["adopted"] is True
          and led3["hex_rounds"][0]["rank"] == 1,
          str(led3["hex_rounds"]))
    check("账本：同轮展示选项跟屏上最终版（精修档位 S）",
          led3["hex_rounds"][0]["options"][0]["grade"] == "S",
          str(led3["hex_rounds"][0]["options"][:1]))
    doc_m3b = {
        "augments": [{"name": "炼狱之刃", "tier": "黄金", "ts": 201.0}],
        "item_events": [],
        "suggestions": {"decision": [
            {"ts": 100.0, "kind": "card_ranks",
             "text": "① 贪欲束缚（S）—— 一\n② 铁婕的守护（A）—— 二\n"
                     "③ 黑暗收割（B）—— 三"},
            {"ts": 103.0, "kind": "card_ranks",
             "text": "① 贪欲束缚（S）—— 一精修\n② 铁婕的守护（A）—— 二\n"
                     "③ 黑暗收割（B）—— 三"},
            {"ts": 200.0, "kind": "card_ranks",
             "text": "① 炼狱之刃（A）—— 输出\n② 守护天使（S）—— 保命\n"
                     "③ 黑暗收割（B）—— 收割"},
            {"ts": 203.0, "kind": "card_ranks",
             "text": "① 炼狱之刃（A）—— 输出精修\n② 守护天使（S）—— 保命\n"
                     "③ 黑暗收割（B）—— 收割"}],
            "refresh": []}}
    led3b = compute_ledger(doc_m3b)
    rr1, rr2 = led3b["hex_rounds"]
    check("账本：第2轮点击不误归第1轮（r1 picked 空，不再误判『不在当轮"
          "推荐内』）",
          len(led3b["hex_rounds"]) == 2 and rr1["picked"] == ""
          and rr1["adopted"] is None, str(rr1))
    check("账本：第2轮窗口锚为本轮首条（ts201 归第2轮且 rank=1）",
          rr2["picked"] == "炼狱之刃" and rr2["adopted"] is True
          and rr2["rank"] == 1, str(rr2))
    # M5：双 opening 同 ts（规则 3 件在前、精修 2 件在后）两方向——
    # 买精修独有件算听劝；买规则独有件（屏上从未显示）不算
    for m5_label, m5_bought, m5_want in (
            ("买精修独有件（屏上显示过）→ 听劝", ["多兰之刃", "长剑"], True),
            ("买规则独有件（屏上从未显示）→ 不算听劝", ["红水晶"], False)):
        doc_m5 = {
            "augments": [],
            "item_events": [{"ts": 30.0, "items": m5_bought}],
            "suggestions": {"decision": [
                {"ts": 20.0, "kind": "opening",
                 "text": "[推荐1] 多兰之刃 —— 进攻\n[推荐2] 红水晶 —— 防守\n"
                         "[推荐3] 长剑 —— 标准"},
                {"ts": 20.0, "kind": "opening",
                 "text": "[推荐1] 多兰之刃 —— 进攻\n[推荐2] 长剑 —— 精修"}],
                "refresh": []}}
        led5 = compute_ledger(doc_m5)
        check(f"账本：双 opening 同 ts 取末条精修版——{m5_label}",
              led5["opening"]["candidates"] == ["多兰之刃", "长剑"]
              and led5["opening"]["adopted"] is m5_want,
              str(led5["opening"]))


# ── 6c. 满六神装替换建议（v4.4：格满后改推"卖X换Y"） ────────────

def test_swap_mode():
    print("\n[6c] 满六神装替换建议")
    # AP 法师六神装：5 传说件 + 靴子（含唯一魔抗件 振奋盔甲 供威胁对照）
    full_ap = ["灭世者的死亡之帽", "虚空之杖", "瑞莱的冰晶节杖", "振奋盔甲",
               "残疫", "明朗之靴"]

    # ---- 规则层：替换对的 sell 排序（威胁画像 vs 已有装备） ----
    tp_ap = ThreatProfile(ap_count=4)   # 敌方 4 AP → 魔抗优先
    swaps = rules.replacement_candidates(full_ap, 2000, "ap", tp_ap,
                                         hero="黑暗之女", game_map="12")
    sells = {s.sell for s in swaps}
    check("替换 sell 排序合理（威胁vs已有）",
          bool(swaps)
          and "明朗之靴" not in sells                     # 靴子默认不卖
          and "振奋盔甲" not in sells                     # 唯一魔抗件是威胁答案，不反卖
          and all(kb.items[s.sell]["gold"] >= 2200        # 只卖传说件
                  and "Boots" not in kb.items[s.sell]["tags"] for s in swaps),
          str(sells))
    check("替换 buy 针对性补威胁短板",
          all(s.buy not in full_ap                        # 不与已拥有重复（含被卖件）
              and kb.item_available(s.buy, "12") for s in swaps)
          and any("SpellBlock" in kb.items[s.buy]["tags"] for s in swaps),
          str([(s.sell, s.buy) for s in swaps]))
    c0 = swaps[0]
    check("差价净差按 DD 卖出价核算",
          c0.sell_price == kb.item_sell_price(c0.sell) > 0
          and c0.price == kb.items[c0.buy]["gold"]
          and c0.net_cost == c0.price - c0.sell_price - 2000,
          f"sell{c0.sell_price} buy{c0.price} net{c0.net_cost}")

    # ---- 会话层：满装切替换模式；未满装（药水占格）行为不变 ----
    session = GameSession(kb, rules)   # 默认规则引擎 = AI 关闭
    session.on_game_start({"ally": ["黑暗之女"],
                           "enemy": ["九尾妖狐", "皎月女神", "乐芙兰",
                                     "盲僧", "众星之子"],
                           "my_hero": "黑暗之女", "source": "test"})
    session.on_in_progress()
    session.on_snapshot(make_snap(my_hero_en="Annie",
                                  my_items=full_ap[:5] + ["生命药水"],
                                  my_gold=1500))
    check("未满装（消耗品占格）不受影响",
          session.suggestion.kind == "next_items", session.suggestion.kind)

    # ---- 回归 2026-09-28 真机（炽炎雏龙/木木局）：满装判据收紧 ----
    # 修复前按"6 占格"判满装：1 传说+魄罗佳肴凑格、3 传说+2 组件+鞋都
    # 被切进替换流推"卖X换Y"幻影替换。修复后 is_full_build = 格满 且
    # 传说档非靴件 ≥5（FULL_BUILD_LEGENDARY_MIN）。
    check("占位条目（魄罗佳肴）不入满装格",
          "魄罗佳肴" not in kb.permanent_items(
              ["夺萃之镰", "暴食胫甲", "魄罗佳肴", "狂热", "红水晶", "布甲"]))
    recon_2233 = ["夺萃之镰", "暴食胫甲", "狂热", "红水晶", "布甲", "布甲"]
    check("1传说+鞋+组件凑格不判满装",
          not is_full_build(kb, recon_2233), str(is_full_build(kb, recon_2233)))
    full5_no_boots = ["灭世者的死亡之帽", "虚空之杖", "瑞莱的冰晶节杖",
                      "振奋盔甲", "残疫", "红水晶"]
    check("5传说+1组件（无靴）判满装",
          is_full_build(kb, full5_no_boots))
    session_amumu = GameSession(kb, rules)
    session_amumu.on_game_start({"ally": ["殇之木乃伊"], "enemy": ["九尾妖狐"],
                                 "my_hero": "殇之木乃伊", "source": "test"})
    session_amumu.on_in_progress()
    items_amumu = ["日炎圣盾", "心之钢", "无终恨意", "棘刺背心", "巨人腰带",
                   "暴食胫甲"]
    session_amumu.on_snapshot(make_snap(my_hero_en="Amumu",
                                        my_items=items_amumu, my_gold=515))
    check("木木式 3传说+2组件+鞋 不切替换流（保持买装）",
          session_amumu.suggestion.kind == "next_items",
          session_amumu.suggestion.kind)
    check("木木式局面 session._is_full_build=False",
          not session_amumu._is_full_build())

    session.on_snapshot(make_snap(my_hero_en="Annie", my_items=full_ap,
                                  my_gold=2000))
    text = session.suggestion.render()
    check("满六神装切替换模式（AI 关规则版完整）",
          session.suggestion.kind == "swap_items"
          and session.suggestion.source == "rule"
          and "🔄" in text and "差价" in text and "卖" in text and "买" in text
          and all(isinstance(c, SwapCandidate)
                  for c in session.suggestion.candidates),
          text.split(chr(10))[0])
    # 满装后身上金币变化仍在替换模式内刷新（差价含金币感知）
    session.on_snapshot(make_snap(my_hero_en="Annie", my_items=full_ap,
                                  my_gold=500))
    check("满装金币变化仍走替换流",
          session.suggestion.kind == "swap_items"
          and "现金足够" in session.suggestion.render(),
          session.suggestion.render().split(chr(10))[1][:40])
    # 替换预告：换成无魔抗六神装 → 敌 AP 成型而我无魔抗（提示级，不改主建议）
    full_ap_nomr = ["灭世者的死亡之帽", "虚空之杖", "瑞莱的冰晶节杖",
                    "莫雷洛秘典", "残疫", "明朗之靴"]
    session.on_snapshot(make_snap(my_hero_en="Annie", my_items=full_ap_nomr,
                                  my_gold=600))
    st = session.ui_state()
    check("替换预告触发且不改主建议",
          "魔抗" in st["swap_forecast"]
          and st["suggestion_kind"] == "swap_items",
          st["swap_forecast"])

    # ---- AI 精修：候选对内选优 + 幻觉过滤 + 映射回替换对 ----
    import json as _json
    hero = "黑暗之女"
    top = kb.top_augments(hero, 8)
    pool2 = kb.core_item_pool(hero) or ["长剑"]
    ctx_json = _json.dumps({
        "augment_affinity": [{"name": n, "bias": "ap", "note": "t"} for n in top],
        "opening_items": [{"combo": pool2[:1] or ["多兰之戒"], "when": "标准"},
                          {"combo": ["多兰之戒"], "when": "进攻"},
                          {"combo": ["红水晶"], "when": "防守"}],
        "builds": [{"name": "灼烧流", "path": "ap", "items": pool2[:3],
                    "note": "主线"}],
        "skill_order": "主Q副W",
        "component_rules": [], "augment_item_links": []})
    buy_top = [c.buy for c in session.suggestion.candidates]
    eng, c1, _c2 = build_ai_engine(
        script_s2=[ctx_json],
        script_s1=[_json.dumps({"picks": [
            {"name": buy_top[-1], "reason": "AI 认为这件更稳"},
            {"name": "幻觉装备名", "reason": "应被过滤"},
            {"name": buy_top[0], "reason": "AI 次选"}]})])
    session.engine = eng
    eng.bind(session._on_engine_result)
    eng.start_game(hero, [hero], ["黑暗之女"])
    deadline = time.time() + 6
    while eng.cache.get() is None and time.time() < deadline:
        time.sleep(0.02)
    session.on_snapshot(make_snap(my_hero_en="Annie", my_items=full_ap_nomr,
                                  my_gold=2600))   # 金币档变化触发 periodic 精修
    deadline = time.time() + 6
    while session.suggestion.source != "ai" and time.time() < deadline:
        time.sleep(0.02)
    ai_c = session.suggestion.candidates
    check("替换 AI 精修映射回候选对",
          session.suggestion.source == "ai"
          and all(isinstance(c, SwapCandidate) for c in ai_c)
          and ai_c[0].buy == buy_top[-1]           # AI 选中的对被置顶
          and ai_c[0].reason == "AI 认为这件更稳"
          and "幻觉" not in session.suggestion.render(),
          str([(c.buy, c.reason) for c in ai_c]))


# ── 6d. 替换池路线同向定序（远古巫灵案 2026-10-22） ──────────────

def test_swap_path_bias():
    print("\n[6d] 替换池路线同向定序（远古巫灵案）")
    # 真机案：满装 AP 法师（远古巫灵）遇 物伤×3 → 护甲优先。修复前
    # 短板件同分 3.0 按名字序兜底，骑士之誓/钢铁烈阳之匣/荆棘之甲
    # （bias=tank）霸榜整轮推荐，中娅沙漏（甲+法强 bias=ap）被挤出。
    xerath_ap = ["灭世者的死亡之帽", "视界专注", "瑞莱的冰晶节杖",
                 "卢登的回声", "残疫", "明朗之靴"]
    tp_ad = ThreatProfile(ad_count=3)
    swaps = rules.replacement_candidates(xerath_ap, 572, "ap", tp_ad,
                                         hero="远古巫灵", game_map="12")
    check("远古巫灵案：AP 法师补护甲首选中娅沙漏",
          bool(swaps) and swaps[0].buy == "中娅沙漏",
          str([(s.sell, s.buy) for s in swaps]))
    check("异向坦甲不再霸榜（至多 1 件陪跑）",
          bool(swaps) and sum(1 for s in swaps
                              if kb.item_path_bias(s.buy) == "tank") <= 1,
          str([s.buy for s in swaps]))
    # 买掉同向短板件后不再刷坦甲：中娅入格后主推回落 OP.GG 路线件
    owned_zhonya = ["灭世者的死亡之帽", "视界专注", "瑞莱的冰晶节杖",
                    "卢登的回声", "中娅沙漏", "明朗之靴"]
    swaps2 = rules.replacement_candidates(owned_zhonya, 572, "ap", tp_ad,
                                          hero="远古巫灵", game_map="12")
    check("中娅入格后首选不再是异向坦甲",
          bool(swaps2) and kb.item_path_bias(swaps2[0].buy) != "tank",
          str([s.buy for s in swaps2]))
    # 坦克对照：同威胁下坦线英雄补甲仍是纯坦件优先（法师案不误伤坦克）
    tank_items = ["日炎圣盾", "心之钢", "无终恨意", "石像鬼石板甲",
                  "巨人腰带", "水银之靴"]
    tank_swaps = rules.replacement_candidates(tank_items, 572, "tank", tp_ad,
                                              hero="殇之木乃伊", game_map="12")
    check("坦克补甲仍坦件优先（行为不回退）",
          bool(tank_swaps)
          and kb.item_path_bias(tank_swaps[0].buy) == "tank",
          str([s.buy for s in tank_swaps]))
    # 魔抗对称案：法师遇法伤成型 → 女妖面纱（魔抗+法强）先于纯坦魔抗件
    mr_swaps = rules.replacement_candidates(xerath_ap, 572, "ap",
                                            ThreatProfile(ap_count=3),
                                            hero="远古巫灵", game_map="12")
    check("法师补魔抗首选女妖面纱",
          bool(mr_swaps) and mr_swaps[0].buy == "女妖面纱",
          str([s.buy for s in mr_swaps]))


# ── 6e. 核心三件锚 OP.GG 门（狂厄蔷薇案 2026-10-23） ─────────────

def test_build_anchor_gate():
    print("\n[6e] 核心三件锚 OP.GG 门")
    from hexa.ai import system2 as _s2
    from hexa.ai.client import LLMError
    hero = "狂厄蔷薇"
    anchor = set(kb.core_item_pool(hero))
    check("前置：Briar OP.GG 核心池有焚天线、无兰顿/心之钢",
          "兰顿之兆" not in anchor and "心之钢" not in anchor
          and {"焚天", "死亡之舞", "振奋盔甲"} <= anchor,
          str(sorted(anchor))[:120])
    base = {
        "augment_affinity": [{"name": n, "bias": "ad", "note": "t"}
                             for n in kb.top_augments(hero, 10)],
        "opening_items": [{"combo": ["多兰之刃"], "when": "标准"},
                          {"combo": ["多兰之戒"], "when": "AP"}],
    }
    bad_line = ["焚天", "兰顿之兆", "振奋盔甲", "水银之靴"]
    good_line = ["焚天", "死亡之舞", "振奋盔甲", "水银之靴"]
    try:
        _s2.validate_and_clean({**base, "builds": [
            {"name": "半肉", "path": "ad", "items": bad_line, "note": ""}]},
            kb, hero)
        gate_err = None
    except LLMError as e:
        gate_err = str(e)
    check("越界核心线整条被弃（全弃→LLMError 走 rule_context 兜底）",
          gate_err is not None and "builds" in gate_err, str(gate_err))
    ctx = _s2.validate_and_clean({**base, "builds": [
        {"name": "半肉", "path": "ad", "items": bad_line, "note": ""},
        {"name": "OPGG主线", "path": "ad", "items": good_line, "note": ""}]},
        kb, hero)
    check("合规线保留、越界线剔除",
          [b["name"] for b in ctx["builds"]] == ["OPGG主线"],
          str([b["items"] for b in ctx["builds"]]))
    check("备选流派线不设门（AD 英雄 AP 线保留，原则2 切换空间）",
          [b["name"] for b in _s2.validate_and_clean({**base, "builds": [
              {"name": "AP线", "path": "ap",
               "items": ["黯炎火炬", "瑞莱的冰晶节杖", "灭世者的死亡之帽"],
               "note": ""}]}, kb, hero)["builds"]] == ["AP线"],
          "")
    class _NoAnchorKB:
        """代理：仅屏蔽 OP.GG 组合数据（build_for），模拟库无 builds 的英雄"""
        def __init__(self, inner): self._i = inner
        def __getattr__(self, a): return getattr(self._i, a)
        def build_for(self, _h): return None
    check("无 OP.GG 数据的英雄不设锚门（库缺时模型自出仍收）",
          [b["name"] for b in _s2.validate_and_clean(
              {**base, "builds": [{"name": "自出", "path": "ad",
                                   "items": bad_line, "note": ""}]},
              _NoAnchorKB(kb), hero)["builds"]] == ["自出"],
          "")


# ── 8. 军师提示 / 阵容缺口 / 攒钱决策（v4.5） ────────────────────

def test_coach_save_gap():
    print("\n[8] 军师提示 / 阵容缺口 / 攒钱决策")
    from hexa.core.rules_engine import SAVE_GOLD_THRESHOLD
    from hexa.core.rules_engine import Candidate as _Cand

    # ---- 阵容缺口计算（champ_damage_profile 画像统计） ----
    all_ad = ["暗裔剑魔", "影哨", "残月之肃", "寒冰射手", "赏金猎人"]
    g1 = rules.ally_gap(all_ad, my_hero="暗裔剑魔")
    check("缺口：全AD无前排判缺前排+缺AP",
          g1.tanks == 0 and g1.ap == 0 and g1.ad == 5
          and g1.need_tank and g1.need_ap and not g1.need_ad
          and "缺前排" in g1.summary() and "缺AP" in g1.summary(),
          g1.summary())
    balanced = ["牛头酋长", "殇之木乃伊", "暗裔剑魔", "影哨", "九尾妖狐"]
    g2 = rules.ally_gap(balanced)
    check("缺口：双前排+双输出=均衡", not g2.gaps and g2.tanks == 2
          and g2.ap == 3 and g2.ad == 2, g2.summary())
    # 缺前排 → tank 加分只给可扛英雄（is_tank 或 Fighter）
    check("tank 加分只给可扛英雄",
          rules.tank_lean("暗裔剑魔", g1) == 1.5
          and rules.tank_lean("九尾妖狐", g1) == 0.0
          and rules.tank_lean("暗裔剑魔", g2) == 0.0)
    # 缺口影响路线推断：坦/输出各一件的并列压向坦线；纯输出出装不翻转
    check("缺口影响路线推断",
          rules.infer_current_path(["长剑", "红水晶"], [], hero="暗裔剑魔",
                                   gap=g1) == "tank"
          and rules.infer_current_path(["长剑", "红水晶"], [], hero="暗裔剑魔",
                                       gap=g2) == "ad"
          and rules.infer_current_path(["长剑"], [], hero="暗裔剑魔",
                                       gap=g1) == "ad"
          and rules.infer_current_path([], [], hero="暗裔剑魔", gap=g1) == "")
    # gap 经 threat.ally_gap 穿透 engine 层（engine.next_candidates 不透传）
    tp0, tp1 = ThreatProfile(), ThreatProfile()
    tp1.ally_gap = g1
    base = [c.name for c in rules.next_item_candidates(
        ["红水晶"], "tank", tp0, hero="暗裔剑魔", limit=8)]
    withg = [c.name for c in rules.next_item_candidates(
        ["红水晶"], "tank", tp1, hero="暗裔剑魔", limit=8)]
    check("缺口经 threat 穿透影响下一件排序",
          base != withg
          and sum(kb.item_path_bias(n) == "tank" for n in withg)
          >= sum(kb.item_path_bias(n) == "tank" for n in base),
          f"{base[-2:]} vs {withg[-2:]}")

    # ---- 攒钱决策（攒大件 vs 买小件，阈值模块常量） ----
    cap = "灭世者的死亡之帽"
    cap_price = kb.items[cap]["gold"]
    comps = sorted({kb.item_id_to_name.get(i)
                    for i in kb.items[cap]["from"]} - {None})
    comp_sum = sum(kb.items[c]["gold"] for c in comps)
    check("攒钱阈值模块常量=500", SAVE_GOLD_THRESHOLD == 500,
          str(SAVE_GOLD_THRESHOLD))
    seq1 = [_Cand(cap, "测试", price=cap_price)]
    # 组件齐、只差 400 合成款（≤500）且无未拥有组件 → 可攒
    note1 = rules.saving_advice(comps, cap_price - comp_sum - 400, seq1)
    check("攒钱：差价≤500且组件齐→可攒", "可攒" in note1 and "400" in note1
          and note1.startswith("💰"), note1)
    # 空身、现金恰够最便宜组件 → 买小件并写清剩余
    gold2 = min(kb.items[c]["gold"] for c in comps)
    cheap = min(comps, key=lambda c: kb.items[c]["gold"])
    note2 = rules.saving_advice([], gold2, seq1)
    check("攒钱：差价大→先买小件写清剩余",
          "买小件" in note2 and cheap in note2
          and f"剩{gold2 - kb.items[cheap]['gold']:.0f}" in note2, note2)
    # 组件齐但差价 501（超阈值 1 金）→ 不判"可攒"
    note3 = rules.saving_advice(comps, cap_price - comp_sum - 501, seq1)
    check("攒钱：差价超阈值不判可攒", "可攒" not in note3 and "先攒钱" in note3,
          note3)
    # 整件已买得起 → 无附注（金币感知行已说清）
    check("攒钱：整件可购无附注",
          rules.saving_advice([], cap_price + 100, seq1) == "")

    # ---- 军师：同 key 去重 / 保留上限 / 冷却节流 ----
    s4 = GameSession(kb, rules)
    s4._push_coach("t0", "提示0")
    s4._push_coach("t0", "提示0")
    check("军师同 key 去重", len(s4.coach_notes) == 1,
          str([c["text"] for c in s4.coach_notes]))
    for i in range(1, 5):
        s4._push_coach(f"t{i}", f"提示{i}")
    check("军师保留上限 3 条（最新在下）",
          len(s4.coach_notes) == 3
          and [c["text"] for c in s4.coach_notes] == ["提示2", "提示3", "提示4"],
          str([c["text"] for c in s4.coach_notes]))
    s4._push_coach("t0", "提示0")   # 被挤出后冷却期内不回灌
    check("军师冷却节流（60s 内不回灌）",
          "提示0" not in [c["text"] for c in s4.coach_notes]
          and len(s4.coach_notes) == 3)

    # ---- 军师：会话集成（缺口 / 敌方缺口反向 / 顺逆风 / 同快照去重） ----
    enemy_ap = ["九尾妖狐", "皎月女神", "黑暗之女", "铸星龙王", "众星之子"]
    session = GameSession(kb, rules)
    session.on_game_start({"ally": all_ad, "enemy": enemy_ap,
                           "my_hero": "暗裔剑魔", "source": "test"})
    session.on_in_progress()
    ally_rows = [(cn, 6, 1, 4) for cn in all_ad]
    foe_rows = [(cn, 1, 6, 2, []) for cn in enemy_ap]
    # gold=0：攒钱附注不生成（金币未知口径），滚动列表只留三条状态提示，
    # 缺口文案不被挤出（保留上限 3 条与多来源竞争的实态由 s4/逆风场景覆盖）
    session.on_snapshot(full_snap("Aatrox", ally_rows, foe_rows,
                                  my_items=["长剑"], my_gold=0))
    texts = [c["text"] for c in session.coach_notes]
    check("阵容缺口+坦装放大入军师",
          any("缺前排" in t and "坦装价值放大" in t for t in texts), str(texts))
    check("敌方缺口反向提示（全AP→偏魔抗）",
          any("魔抗" in t for t in texts), str(texts))
    check("顺风判断入军师", any("顺风" in t for t in texts), str(texts))
    n_before = len(session.coach_notes)
    n_win = sum("顺风" in c["text"] for c in session.coach_notes)
    session.on_snapshot(full_snap("Aatrox", ally_rows, foe_rows,
                                  my_items=["长剑"], my_gold=0))
    check("军师同快照去重不刷（5s 轮询节流）",
          len(session.coach_notes) == n_before
          and sum("顺风" in c["text"] for c in session.coach_notes) == n_win)

    # 逆风 + 敌方起飞（阵容均衡且敌我输出均衡：军师只含事件+顺逆风两类，
    # 起飞提示不被缺口类挤出；KDA 提示同时压制本帧 periodic → 无攒钱条）
    foe_mix2 = ["盲僧", "放逐之刃", "牛头酋长", "诡术妖姬", "黑暗之女"]
    session2 = GameSession(kb, rules)
    session2.on_game_start({"ally": balanced, "enemy": foe_mix2,
                            "my_hero": "暗裔剑魔", "source": "test"})
    session2.on_in_progress()
    session2.on_snapshot(full_snap("Aatrox", [(cn, 1, 6, 2) for cn in balanced],
                                   [(cn, 6, 1, 4, []) for cn in foe_mix2],
                                   my_items=["长剑"], my_gold=300))
    texts2 = [c["text"] for c in session2.coach_notes]
    check("逆风行动建议（保命装优先）",
          any("逆风" in t and "保命" in t for t in texts2), str(texts2))
    check("敌方起飞入军师", any("起飞" in t for t in texts2), str(texts2))

    # 敌方关键装克制提示入军师（军师格式，滚动保留）
    session3 = GameSession(kb, rules)
    foe_mix = ["盲僧", "放逐之刃", "诺克萨斯之手", "狂暴之心", "诡术妖姬"]
    session3.on_game_start({"ally": balanced, "enemy": foe_mix,
                            "my_hero": "黑暗之女", "source": "test"})
    session3.on_in_progress()
    session3.on_snapshot(full_snap(
        "Annie", [(cn, 2, 2, 2) for cn in balanced],
        [(cn, 2, 2, 2, ["荆棘之甲"] if cn == "盲僧" else []) for cn in foe_mix],
        my_items=["多兰之戒"], my_gold=500))
    check("敌方关键装入军师",
          any("荆棘之甲" in c["text"] for c in session3.coach_notes),
          str([c["text"] for c in session3.coach_notes]))

    # ---- 会话层：攒钱附注随建议渲染 + ui_state 军师字段 ----
    s5 = GameSession(kb, rules)
    s5.on_game_start({"ally": balanced, "enemy": foe_mix,
                      "my_hero": "黑暗之女", "source": "test"})
    s5.on_in_progress()
    s5.record_augment(REAL_AUG)
    # 安妮 AP 主线首件=残疫(2700)，身上双组件(章节1200+魔杖850)、现金250
    # → 差价 400（≤500）且无未拥有组件 → 可攒
    s5.on_snapshot(full_snap("Annie", [(cn, 2, 2, 2) for cn in balanced],
                             [(cn, 2, 2, 2, []) for cn in foe_mix],
                             my_items=["遗失的章节", "爆裂魔杖"], my_gold=250))
    check("攒钱附注随建议渲染（可攒分支）",
          s5.suggestion.kind == "next_items"
          and s5.suggestion.note.startswith("💰")
          and "可攒" in s5.suggestion.note
          and "💰" in s5.suggestion.render(),
          s5.suggestion.note)
    check("攒钱提醒入军师滚动列表",
          any("可攒" in c["text"] for c in s5.coach_notes),
          str([c["text"] for c in s5.coach_notes]))
    st5 = s5.ui_state()
    check("ui_state 军师字段",
          "coach" in st5 and "coach_latest" in st5 and st5["coach"]
          and st5["coach_latest"] == st5["coach"][-1]["text"]
          and len(st5["coach"]) <= 3)

    # ---- System1：军师上下文进 prompt + 可选 coach 字段解析 ----
    from hexa.ai import system1

    class _CoachClient:
        configured = True
        usage = UsageStats()

        def __init__(self):
            self.user = ""

        def chat(self, system, user, max_tokens=None, json_mode=True,
                 purpose=""):
            self.user = user
            return ('{"picks": [{"name": "星蚀", "reason": "r"}],'
                    ' "coach": "逆风先保命，魔抗优先"}', {})

    system1.set_coach_context(["己方阵容缺前排", "敌方缺物伤，魔抗收益更高"])
    cc = _CoachClient()
    picks = system1.suggest_next(cc, None, ["长剑"], 900, "ad", "威胁", [],
                                 [_Cand("星蚀", "r", price=3200)])
    check("军师上下文进 System1 prompt",
          "军师提示" in cc.user and "缺前排" in cc.user and "魔抗" in cc.user)
    check("System1 coach 字段解析（≤30字）",
          system1.last_coach() == "逆风先保命，魔抗优先"
          and picks and picks[0]["name"] == "星蚀",
          system1.last_coach())
    system1.set_coach_context([])
    system1.clear_coach()

    # ---- System1 prompt 强化回归：格式下放/价格/路线/敌方明细 ----
    # 曾在 SYSTEM_PROMPT 全局写死 picks JSON 契约，与 rank_augments 的
    # grades 契约互斥——flash 档模型服从 system 格式时评级精修静默回落
    class _Cap:
        configured = True
        usage = UsageStats()

        def __init__(self):
            self.system = self.user = ""

        def chat(self, system, user, max_tokens=None, json_mode=True,
                 purpose=""):
            self.system, self.user = system, user
            return ('{"picks": [{"name": "星蚀", "reason": "r"}]}', {})

    from hexa.ai import system2 as _s2c
    check("SYSTEM_PROMPT 不含 picks 契约（已下放各任务 user prompt）",
          '"picks"' not in system1.SYSTEM_PROMPT
          and "《输出格式》" in system1.PICKS_FORMAT)
    ctx_r = _s2c.ChampionContext(
        {"augment_affinity": [], "opening_items": [],
         "builds": [{"name": "穿甲流", "path": "ad", "items": ["星蚀"],
                     "note": "poke 局先穿甲"}],
         "skill_order": "主Q副E",
         "augment_item_links": []}, "暗裔剑魔")
    cap = _Cap()
    system1.suggest_next(cap, ctx_r, ["长剑"], 900, "ad", "威胁", [],
                         [_Cand("星蚀", "r", price=3200)],
                         enemy=["黑暗之女(ap)"])
    check("输出格式在 user prompt、system 不再写死",
          "《输出格式》" in cap.user and '"picks"' not in cap.system)
    check("候选行带价格（金币判断有依据）",
          "3200G" in cap.user, cap.user[-200:])
    check("出装方案进 prompt（当前路线方案置前）",
          "本局适配出装方案" in cap.user and "穿甲流（AD）" in cap.user
          and "poke 局先穿甲" in cap.user)
    check("敌方明细进 prompt（死管道复活；N5 起标签为实战明细）",
          "敌方实战明细" in cap.user and "黑暗之女(ap)" in cap.user)
    cap2 = _Cap()
    system1.rank_augments(cap2, ctx_r, "暗裔剑魔", ["贪欲束缚"], [], [],
                          "威胁", [{"name": "贪欲束缚", "grade": "A",
                                    "reason": "r"}],
                          enemy=["盲僧(ad)"])
    check("评级契约独立声明（system 无 picks 契约干扰）+ 敌方进评级语境",
          '"grades"' in cap2.user and '"picks"' not in cap2.system
          and "敌方：盲僧(ad)" in cap2.user)

    # ---- AI coach 覆盖规则军师文案（会话级端到端） ----
    import json as _json
    hero = "暗裔剑魔"
    top8 = kb.top_augments(hero, 8)
    pool_a = kb.core_item_pool(hero) or ["长剑"]
    ctx2 = _json.dumps({
        "augment_affinity": [{"name": n, "bias": "ad", "note": "t"} for n in top8],
        "opening_items": [{"combo": pool_a[:1], "when": "标准"},
                          {"combo": ["多兰之刃"], "when": "进攻"},
                          {"combo": ["红水晶"], "when": "防守"}],
        "builds": [{"name": "爆杀流", "path": "ad", "items": pool_a[:3],
                    "note": "主线"}],
        "skill_order": "主Q副E",
        "component_rules": [], "augment_item_links": []})
    s6 = GameSession(kb, rules)
    eng6, _c16, _c26 = build_ai_engine(
        script_s2=[ctx2],
        script_s1=[_json.dumps({"picks": [
            {"name": pool_a[0], "reason": "AI 版本答案"}],
            "coach": "AI军师：先出核心再补抗性"})])
    s6.engine = eng6
    eng6.bind(s6._on_engine_result)
    s6.on_game_start({"ally": all_ad, "enemy": enemy_ap, "my_hero": hero,
                      "source": "test"})
    s6.on_in_progress()
    deadline = time.time() + 6
    while eng6.cache.get() is None and time.time() < deadline:
        time.sleep(0.02)
    s6.on_snapshot(full_snap("Aatrox", ally_rows, foe_rows,
                             my_items=["长剑"], my_gold=900))
    deadline = time.time() + 6
    while s6.suggestion.source != "ai" and time.time() < deadline:
        time.sleep(0.02)
    check("AI coach 覆盖最新军师文案",
          s6.suggestion.source == "ai" and s6.coach_notes
          and s6.coach_notes[-1]["text"] == "AI军师：先出核心再补抗性",
          str([c["text"] for c in s6.coach_notes]))
    # AI 精修文案打 src="ai" 标记后不再回注 System1 prompt（防自反馈回路：
    # 模型把自己的旧话当"规则层判断"越滚越偏）
    s6._set_coach_context()
    check("AI coach 不回注 prompt",
          all("AI军师" not in t for t in system1.coach_context()),
          str(system1.coach_context()))


# ── 9. 成型度对比 + F9 撤销（v4.6） ──────────────────────────────

def test_build_progress():
    print("\n[9] 成型度对比（六神装进度）+ F9 撤销最近记账")
    # 我在首位（full_snap 约定：首位=我，配 my_items/my_hero）
    ally5 = ["暗裔剑魔", "牛头酋长", "殇之木乃伊", "影哨", "九尾妖狐"]
    foe5 = ["盲僧", "放逐之刃", "诺克萨斯之手", "狂暴之心", "诡术妖姬"]
    legend2 = ["灭世者的死亡之帽", "虚空之杖"]   # 双传说件成型对照
    legend2_gold = sum(kb.items[n]["gold"] for n in legend2)
    session = GameSession(kb, rules)
    session.on_game_start({"ally": ally5, "enemy": foe5,
                           "my_hero": "暗裔剑魔", "source": "test"})
    session.on_in_progress()
    session.on_snapshot(full_snap(
        "Aatrox", [(cn, 2, 2, 2) for cn in ally5],
        [("盲僧", 2, 2, 2, legend2),
         ("放逐之刃", 2, 2, 2, ["生命药水", "多兰之刃"]),   # 药水=消耗品对照
         ("诺克萨斯之手", 2, 2, 2, []),
         ("狂暴之心", 2, 2, 2, []),
         ("诡术妖姬", 2, 2, 2, [])],
        my_items=["长剑"], my_gold=0))
    bp = session.ui_state().get("build_progress")
    rows = {r["name"]: (r["legendary"], r["gold"])
            for r in (bp or {}).get("enemy", [])}
    # 传说件计数 x/6 + 装备估值=DD 总价；药水不占格不计值（多兰之刃照算）
    check("成型度：传说件计数与装备估值",
          bp is not None
          and rows.get("盲僧") == (2, legend2_gold)
          and rows.get("放逐之刃") == (0, kb.items["多兰之刃"]["gold"]),
          str(rows))
    # 敌我分组齐全 + 行内成型度降序 + 返回值深拷贝（改了不脏会话）
    order = [(r["legendary"], r["gold"]) for r in bp["enemy"]]
    bp["ally"][0]["legendary"] = 99
    check("ui_state 成型度字段（敌我分组/降序/深拷贝）",
          set(bp) == {"ally", "enemy"}
          and sorted(r["name"] for r in bp["ally"]) == sorted(ally5)
          and len(bp["enemy"]) == 5
          and order == sorted(order, reverse=True)
          and session.ui_state()["build_progress"]["ally"][0]["legendary"] != 99,
          str(order))
    # 快照未到（待机/装备数据缺失）→ None 占位，UI 按占位渲染不报错
    check("无快照时成型度占位 None",
          GameSession(kb, rules).ui_state()["build_progress"] is None)

    # F9 撤销最近一条（app.py 热键入口）：按台账末条撤；空台账安全返回 None
    session.record_augment(REAL_AUG)
    other = sorted(kb.augment_names)[1]
    session.record_augment(other)
    check("F9 撤销最近一条（revoke_latest_augment）",
          session.revoke_latest_augment() == other
          and [a["name"] for a in session.augments] == [REAL_AUG]
          and session.revoke_latest_augment() == REAL_AUG
          and session.revoke_latest_augment() is None,
          str([a["name"] for a in session.augments]))


# ── 7. Review 修复回归（P0 闩锁 / epoch 代际 / 双触发 / 排序 / 单位） ──

def test_review_fixes():
    print("\n[7] Review 修复回归")
    hero = "暗裔剑魔"
    import json as _json

    def ctx_json_for(h):
        top = kb.top_augments(h, 8)
        pool = kb.core_item_pool(h) or ["长剑"]
        return _json.dumps({
            "augment_affinity": [{"name": n, "bias": "ad", "note": "t"} for n in top],
            "opening_items": [{"combo": pool[:1], "when": "标准"},
                              {"combo": ["多兰之刃"], "when": "进攻"},
                              {"combo": ["红水晶"], "when": "防守"}],
            "builds": [{"name": "爆杀流", "path": "ad", "items": pool[:3],
                        "note": "主线"}],
            "skill_order": "主Q副E",
            "component_rules": [],
            "augment_item_links": []})

    # -- P0：稳定内容闩锁——同内容不重复发射 on_cards（防烧穿 AI 预算） --
    core = DetectorCore()
    core.feed_titles(2); core.feed_titles(2)
    cards = ["贪欲束缚", None, "秘术射击"]
    emissions = 0
    for _ in range(12):  # 12 帧稳定内容
        core.feed_cards(cards)
        if core.consume_cards():
            emissions += 1
    check("闩锁：稳定内容只发一次", emissions == 1, f"emissions={emissions}")
    # reroll 闩锁清零后可再次发射
    core.reset_round()
    core.feed_cards(cards); core.feed_cards(cards)
    check("闩锁：reroll 后可重发", core.consume_cards() is not None)

    # -- P1：epoch 代际——旧局在途结果整包丢弃 --
    eng, c1, _c2 = build_ai_engine(script_s2=[ctx_json_for(hero),
                                              ctx_json_for("黑暗之女")])
    results = []
    eng.bind(lambda kind, payload, serial: results.append((kind, payload, serial)))
    eng.start_game(hero, [], [])
    eng.start_game("黑暗之女", [], [])   # 秒退重开：代际 +1，game1 在途作废
    deadline = time.time() + 6
    while time.time() < deadline and (eng.cache.get() is None
                                      or eng.cache.pending):
        time.sleep(0.02)
    ctx = eng.cache.get()
    check("epoch：缓存英雄=新局", ctx is not None and ctx.hero == "黑暗之女",
          str(ctx.hero if ctx else None))
    eng.rank_cards("黑暗之女", kb.top_augments("黑暗之女", 3), [], [],
                   ThreatProfile(), serial=1)
    deadline = time.time() + 6
    while time.time() < deadline and not any(k == "augment_ranks"
                                             for k, _p, _s in results):
        time.sleep(0.02)
    check("epoch：新局结果正常回调",
          any(k == "augment_ranks" for k, _p, _s in results))

    # -- P2：死亡同帧不双发（event 发出后 periodic 跳过） --
    st = FakeSettings()
    sess = GameSession(kb, rules, settings=st,
                       engine=build_ai_engine(
                           script_s2=[ctx_json_for(hero)],
                           script_s1=[_json.dumps({"picks": [
                               {"name": "星蚀", "reason": "r"}]})])[0])
    sess.on_game_start({"ally": [hero], "enemy": ["黑暗之女"],
                        "my_hero": hero, "source": "test"})
    sess.on_in_progress()
    sess.record_augment(REAL_AUG)
    fake_eng, fc1, _ = build_ai_engine(
        script_s2=[ctx_json_for(hero)],
        script_s1=[_json.dumps({"picks": [{"name": "星蚀", "reason": "r"}]}),
                   _json.dumps({"picks": [{"name": "焚天", "reason": "r"}]})])
    sess.engine = fake_eng
    sess.engine.bind(sess._on_engine_result)
    sess.engine.start_game(hero, [hero], ["黑暗之女"])
    deadline = time.time() + 6
    while sess.engine.cache.get() is None and time.time() < deadline:
        time.sleep(0.02)
    sess.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["多兰之刃"],
                               my_gold=1000))
    deadline = time.time() + 6
    while time.time() < deadline and len(fc1.calls) < 1:
        time.sleep(0.02)  # 首次 periodic 精修
    n_before_death = len(fc1.calls)
    sess.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["多兰之刃"],
                               my_gold=1000, dead=True))
    time.sleep(1.0)
    check("死亡同帧不双发", len(fc1.calls) == n_before_death + 1,
          f"before={n_before_death} after={len(fc1.calls)}")

    # -- P2：suggest_opening 保留模型排序 --
    from hexa.ai import system1
    from hexa.ai import system2 as system2_mod
    class _C:
        configured = True
        usage = UsageStats()
        def chat(self, *a, **k):
            return (_json.dumps({"picks": [
                {"name": "红水晶", "reason": "b"},
                {"name": "多兰之刃", "reason": "c"},
                {"name": "长剑", "reason": "a"}]}), {})
    ctx_o = system2_mod.ChampionContext(
        {"augment_affinity": [], "opening_items": [
            {"combo": ["长剑"], "when": "1"}, {"combo": ["多兰之刃"], "when": "2"},
            {"combo": ["红水晶"], "when": "3"}],
         "builds": [], "skill_order": "", "augment_item_links": []},
        hero)
    out = system1.suggest_opening(_C(), ctx_o, hero, "", "", [])
    check("opening 保留模型排序", [o["name"] for o in out] ==
          ["红水晶", "多兰之刃", "长剑"], str([o["name"] for o in out]))

    # -- P2：Layout units:"h" 往返零漂移（任意宽高比） --
    h_regions = {"units": "h",
                 "title_bands": [[-0.3, 0.42, 0.32, 0.05],
                                 [0.0, 0.42, 0.32, 0.05],
                                 [0.3, 0.42, 0.32, 0.05]],
                 "cards": [[-0.35, 0.46, 0.35, 0.4],
                           [0.0, 0.46, 0.35, 0.4],
                           [0.35, 0.46, 0.35, 0.4]],
                 "rerolls": [[-0.35, 0.88, 0.10, 0.06],
                             [0.0, 0.88, 0.10, 0.06],
                             [0.35, 0.88, 0.10, 0.06]]}
    for w, hgt in ((1920, 1080), (3440, 1440), (2560, 1600), (1600, 1200)):
        lay = Layout(dict(h_regions))
        px = lay.to_pixels(w, hgt)
        # 逐矩形比对独立公式（H 单位：x=W/2+xu*H，宽高/纵向均为 *H）
        ok = True
        for got, (xu, y, wu, hh) in zip(
                px["cards"] + px["rerolls"],
                h_regions["cards"] + h_regions["rerolls"]):
            exp = [int(w / 2 + xu * hgt), int(y * hgt),
                   int(wu * hgt), int(hh * hgt)]
            if got != exp:
                ok = False
                check(f"units:h {w}x{hgt} 零漂移", False,
                      f"{got} != {exp}")
                break
        if not ok:
            break
    else:
        check("units:h 4 种分辨率零漂移", True)

    # -- P2：预算原子占位（budget=1 顺序+并发提交只打 1 次） --
    eng_b, c1b, _ = build_ai_engine(script_s2=[ctx_json_for(hero)], budget=1)
    eng_b.bind(lambda *a: None)
    eng_b.start_game(hero, [], [])
    deadline = time.time() + 6
    while eng_b.cache.get() is None and time.time() < deadline:
        time.sleep(0.02)
    for s in range(5):  # 连发 5 个请求，只有第 1 个应占位成功
        eng_b.next_candidates(["多兰之刃"], 0, "ad", ThreatProfile(),
                              serial=100 + s, reason="event")
    time.sleep(1.0)
    check("预算原子占位", len(c1b.calls) == 1, f"calls={len(c1b.calls)}")

    # -- P0 回归：历史 settings.json 价格空串 → stats() 不炸（防误报"AI: 关"） --
    eng_s, _fc1, _fc2 = build_ai_engine(script_s2=[ctx_json_for(hero)])
    eng_s.settings._d["system1"]["price_in"] = ""    # 旧版设置窗口保存的空串
    eng_s.settings._d["system2"]["price_out"] = ""
    try:
        st_stats = eng_s.stats()
        ok = (st_stats["mode"] == "ai" and st_stats["budget"] == 0
              and st_stats["cost_game"] >= 0)
    except Exception as e:  # noqa: BLE001 —— 回归点就是"不该抛"
        ok = False
        print("stats() 异常:", e)
    check("stats 空价格回退默认", ok, str(st_stats.get("cost_game")))

    # -- P1 回归：build_engine 两槽位用量独立计量（曾共享一份 UsageStats，
    #    stats() 会把同一份 tokens 按两套单价各算一遍，费用虚高近一倍） --
    from hexa.ai.engine import build_engine as _build_engine
    st_be = FakeSettings()
    for _slot in ("system1", "system2"):   # 槽位配好 Key 才会走 AI 分支
        st_be.set(_slot, "api_key", "smoke-key")
    eng_be = _build_engine(kb, rules, st_be)
    check("build_engine 两槽位用量独立",
          eng_be.mode == "ai"
          and eng_be.client_s1.usage is not eng_be.client_s2.usage,
          eng_be.mode)

    # -- Settings.get_float：空串/非法值/缺失键均回退默认 --
    import tempfile as _tempfile
    from pathlib import Path as _Path
    from hexa.config import Settings as _Settings
    with _tempfile.TemporaryDirectory() as td:
        _p = _Path(td) / "settings.json"
        _p.write_text(_json.dumps(
            {"system1": {"price_in": "", "timeout": "abc"}}), encoding="utf-8")
        s = _Settings(path=_p)
        check("get_float 空串回退",
              s.get_float("system1", "price_in", default=0.8) == 0.8)
        check("get_float 非法回退",
              s.get_float("system1", "timeout", default=60) == 60)
        check("get_float 缺键回退",
              s.get_float("system1", "price_out", default=2.7) == 2.7)
        check("get_float 默认价合并",
              s.get_float("system2", "price_in", default=0) == 2.4)

    # -- P3：复盘草稿周期落盘（进程死亡护身符；20260929 人马案：日女局
    #    正常落盘后同进程再打人马局，App 进程无声消失，复盘零记录——
    #    数据全程在内存、局终才落盘，强杀/关机时两条兜底都来不及跑） --
    games_dir = _game_state.BASE_DIR / "log" / "games"
    n_logs = len(list(games_dir.glob("*.json")))
    draft_hero = "黑暗之女"   # 独立英雄名，避免与本节前文暗裔剑魔局终文件撞 glob
    sess = GameSession(kb, rules, settings=FakeSettings())
    sess.on_game_start({"ally": [draft_hero], "enemy": [hero],
                        "my_hero": draft_hero, "source": "test"})
    sess.on_in_progress()
    # 空转局：无建议/无海克斯/无点击 → 草稿不产文件
    sess._maybe_flush_review_draft()
    check("草稿：零内容局不产文件",
          len(list(games_dir.glob("*.json"))) == n_logs)
    # 有内容 + hero 未定：不写（避免文件名被钉死为 unknown）
    sess.my_hero = None
    sess.history["refresh"].append((time.time(), "next_items", "测试建议"))
    sess._maybe_flush_review_draft()
    check("草稿：hero 未定不落盘",
          len(list(games_dir.glob("*.json"))) == n_logs)
    # hero 到位 → 草稿落盘（不置幂等位，限频生效）
    sess.my_hero = draft_hero
    sess._maybe_flush_review_draft()
    draft_path = games_dir / sess._review_path
    check("草稿：有内容即落盘", draft_path.exists(),
          f"total={len(list(games_dir.glob('*.json')))} n_logs={n_logs}")
    check("草稿：不置幂等位", sess._review_flushed is False)
    doc = _json.loads(draft_path.read_text(encoding="utf-8"))
    # N2 复盘分层案：suggestions 为 {decision, refresh} 双桶，合并断言
    _sug_all = (doc["suggestions"]["decision"]
                + doc["suggestions"]["refresh"])
    check("草稿：内容含建议历史", any("测试建议" in s["text"]
                                      for s in _sug_all))
    last_draft_ts = sess._draft_ts
    sess._maybe_flush_review_draft()
    check("草稿：周期限频", sess._draft_ts == last_draft_ts)
    # 幂等位消费路径：终局事件丢失时 flush 补写置位，二次调用空转
    sess.flush_pending_review()
    check("终态：flush 补写置幂等位", sess._review_flushed is True)
    sess.flush_pending_review()
    check("终态：flush 幂等不重复落盘",
          len(list(games_dir.glob("*.json"))) == n_logs + 1)
    # 局终 final 覆盖同一文件（草稿/终态共用一份，不产第二份）
    sess.on_end_of_game("PreEndOfGame")
    check("终态：覆盖草稿同一文件",
          len(list(games_dir.glob("*.json"))) == n_logs + 1)
    doc2 = _json.loads(draft_path.read_text(encoding="utf-8"))
    check("终态：文件仍可读且含复盘字段",
          doc2["hero"] == draft_hero and doc2.get("clicks") == [])

    # -- P3b：终局监听兜底（数据流停摆；20260929 人马案：局终退回桌面
    #    本应 2s 内落盘，却因 phase 查询失败 prev 永卡 InProgress，
    #    on_end_of_game 永不触发直到关机）--
    from hexa.core.lcu import PhaseMachine as _PM
    n_logs2 = len(list(games_dir.glob("*.json")))
    sess2 = GameSession(kb, rules, settings=FakeSettings())
    pm = _PM(None, callbacks={"on_end_of_game": sess2.on_end_of_game,
                              "check_stall": sess2.report_data_stall})
    check("stall：idle 不判定", not sess2.report_data_stall())
    sess2.on_game_start({"ally": ["殇之木乃伊"], "enemy": [hero],
                         "my_hero": "殇之木乃伊", "source": "test"})
    sess2.on_in_progress()
    check("stall：数据新鲜不判定", not sess2.report_data_stall())
    sess2.on_phase("GameStart")   # phase 轨迹留痕（本局复盘可查）
    check("stall：phase 回调进 timeline",
          any(e[1] == "phase" and e[2] == "GameStart"
              for e in sess2.timeline))
    sess2.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["多兰之刃"],
                                my_gold=1000))
    check("stall：快照刷新不判定", not sess2.report_data_stall())
    sess2._last_data_ts -= 301.0   # 快照断流 5 分钟（游戏退了/接口死了/客户端不在）
    check("stall：断流超时判定", sess2.report_data_stall() is True)
    pm._check_stall()   # → fire on_end_of_game("data_stall") 落盘+收尾
    latest = sorted(games_dir.glob("*.json"), key=lambda p: p.stat().st_mtime)
    check("stall：兜底触发落盘",
          len(list(games_dir.glob("*.json"))) == n_logs2 + 1)
    stall_doc = _json.loads(latest[-1].read_text(encoding="utf-8"))
    check("stall：落盘记录 data_stall",
          any(e["event"] == "end_of_game" and "data_stall" in e["detail"]
              for e in stall_doc["timeline"]),
          str([e["event"] for e in stall_doc["timeline"][-3:]]))
    check("stall：触发后 session 归位", sess2.stage == "idle")
    check("stall：收尾后不再判定", not sess2.report_data_stall())
    pm._check_stall()   # idle → 不再 fire
    sess2.on_end_of_game("PreEndOfGame")   # 模拟 phase 恢复后的重复终局事件
    check("stall：幂等门不产第二份文件",
          len(list(games_dir.glob("*.json"))) == n_logs2 + 1)


def test_thinking_params():
    """思考强度设置 → 服务商参数映射（off/low/high/auto × deepseek/qwen3/glm）"""
    print("\n[10] LLM 思考强度参数")
    from hexa.ai.client import LLMClient as _LC

    class _S:
        def __init__(self, thinking):
            self.t = thinking

        def get(self, *keys, default=None):
            return self.t if keys[-1] == "thinking" else default

        def get_float(self, *keys, default=0.0):
            return default

        def resolve_api_key(self, _slot):
            return "sk-test"

    def params(model, thinking):
        return _LC(_S(thinking), "system1")._thinking_params(model, 800)

    # 默认 off：deepseek 显式关闭（修默认思考烧穿 max_tokens → 慢 + 静默降级）
    body, mt, on = params("deepseek-v4.1-flash", "off")
    check("off→deepseek 显式关",
          body == {"enable_thinking": False} and mt == 800 and not on)
    # high：开启 + 预算档 + max_tokens 加思考配额
    body, mt, on = params("deepseek-v4.1-flash", "high")
    check("high→开+预算+配额",
          on and body.get("enable_thinking") is True
          and body.get("thinking_budget") == 16384 and mt == 800 + 16384)
    # auto：跟随服务商默认（不发参数）
    body, mt, on = params("deepseek-v4.1-flash", "auto")
    check("auto→不发参数", body is None and mt == 800 and not on)
    # qwen3 历史行为：auto 也强制关（P0.5 非流式长输入深度思考必超时）
    body, mt, on = params("qwen3.8-max", "auto")
    check("qwen3 auto→强制关",
          body == {"enable_thinking": False} and not on)
    # qwen3 2026-09-30 牛头案：low/high 档也一律强制关——服务商对思考
    # 请求的渐进输出绕过 read timeout，thinking=high 挂死 System2 12 分钟，
    # 期间 ctx 永远 pending、System1 全瘫、浮窗永久"生成中"
    body, mt, on = params("qwen3.8-max", "low")
    check("qwen3 low→强制关（档位不生效，防挂死）",
          body == {"enable_thinking": False} and mt == 800 and not on)
    body, mt, on = params("qwen3.8-max", "high")
    check("qwen3 high→强制关（防挂死）",
          body == {"enable_thinking": False} and mt == 800 and not on)
    # GLM 走 thinking.type（无预算档）
    body, _mt, on = params("glm-5.3", "off")
    check("glm off→disabled",
          body == {"thinking": {"type": "disabled"}} and not on)
    body, _mt, on = params("glm-5.3", "medium")
    check("glm medium→enabled",
          body == {"thinking": {"type": "enabled"}} and on)

    # _call_once 端到端：思考开启去 temperature / max_tokens 放大 / extra_body 下发
    class _Msg:
        content = '{"ok": 1}'

    class _Choice:
        message = _Msg()

    class _Usage:
        prompt_tokens = 10
        completion_tokens = 20

    class _Resp:
        choices = [_Choice()]
        usage = _Usage()

    seen = {}

    class _API:
        @staticmethod
        def create(**kw):
            seen.update(kw)
            return _Resp()

    class _SDK:
        chat = type("_Chat", (), {"completions": _API()})()

    lc = _LC(_S("high"), "system1")
    lc._sdk_client = lambda: _SDK()
    lc.chat("sys", "user")
    check("思考开启去 temperature", "temperature" not in seen)
    check("生效 max_tokens 加配额", seen.get("max_tokens") == 800 + 16384)
    check("extra_body 下发",
          (seen.get("extra_body") or {}).get("enable_thinking") is True)


def test_ai_inflight():
    """AI 在途生成计数（浮窗"⟳ AI 生成中…"标识数据源）：
    提交后 inflight≥1，完成/降级后归零。用门闩客户端确定性捕捉中间态。"""
    print("\n[11] AI 在途计数")
    import threading

    hero = "暗裔剑魔"

    class SlowClient(FakeClient):
        def __init__(self, script):
            super().__init__(script)
            self.gate = threading.Event()

        def chat(self, *a, **kw):
            self.gate.wait(timeout=5)
            return super().chat(*a, **kw)

    def wait_inflight(eng, want, timeout=5.0):
        deadline = time.time() + timeout
        while eng.stats()["inflight"] != want and time.time() < deadline:
            time.sleep(0.01)
        return eng.stats()["inflight"]

    eng, _c1, _c2 = build_ai_engine()      # "{}" 脚本 → 安全降级仍走完整流程
    eng.client_s2 = SlowClient(["{}"])
    eng.client_s1 = SlowClient(["{}"])
    got = []
    eng.bind(lambda kind, payload, serial: got.append(kind))

    eng.start_game(hero, [], ["黑暗之女"])
    check("System2 生成中 inflight=1", wait_inflight(eng, 1) == 1)
    check("ctx_source 生成中", eng.stats()["ctx_source"] == "生成中")
    eng.client_s2.gate.set()
    check("System2 完成 inflight 归零", wait_inflight(eng, 0) == 0)
    check("ctx 回调已发", "ctx" in got, str(got))

    # System1 精修（ctx 已就绪 + 预算内 → _submit 计数）
    eng.client_s1.gate.clear()
    eng.rank_cards(hero, [REAL_AUG] * 3, [], [], None, 1)
    check("System1 精修中 inflight=1", wait_inflight(eng, 1) == 1)
    eng.client_s1.gate.set()
    check("System1 完成 inflight 归零", wait_inflight(eng, 0) == 0)
    deadline = time.time() + 5
    while "augment_ranks" not in got and time.time() < deadline:
        time.sleep(0.01)
    check("评级回调已发", "augment_ranks" in got, str(got))


def test_system2_watchdog():
    """System2 挂死看门狗（2026-09-30 牛头案）：qwen3 思考请求的渐进输出
    绕过 read timeout，挂 12 分钟才失败——期间 ctx 永远 pending，System1
    全瘫、浮窗永久"生成中"。pending 超 180s 由 _ctx_ready 失败落位：
    stats 显示"生成失败"；真 ctx 迟到仍会 cache.set 正常生效。"""
    print("\n[11b] System2 挂死看门狗")
    import threading

    class GateClient(FakeClient):
        def __init__(self, script):
            super().__init__(script)
            self.gate = threading.Event()

        def chat(self, *a, **kw):
            self.gate.wait(timeout=5)
            return super().chat(*a, **kw)

    eng, _c1, _c2 = build_ai_engine()
    eng.client_s2 = GateClient(["{}"])
    eng.client_s1 = GateClient(["{}"])
    eng.start_game("暗裔剑魔", [], ["黑暗之女"])
    check("生成中 pending 置位", eng.cache.pending
          and eng.stats()["ctx_source"] == "生成中")
    # 模拟挂死：pending 起点拨回 181s 前，触发 _ctx_ready 的看门狗
    eng._pending_since = time.time() - 181
    check("pending 未就绪（180s 内不放行）", eng._ctx_ready() is False)
    check("看门狗已落位（不再 pending）", not eng.cache.pending)
    check("stats 显示生成失败", eng.stats()["ctx_source"] == "生成失败")
    # 真 ctx 迟到仍生效：放行 generate → 规则版 ctx set → source 覆盖
    eng.client_s2.gate.set()
    deadline = time.time() + 5
    while eng.cache.get() is None and time.time() < deadline:
        time.sleep(0.01)
    check("迟到 ctx 正常落缓存", eng.cache.get() is not None)
    check("ctx_source 转为实际来源", eng.stats()["ctx_source"] == "rule")


def test_grab_card_crop_no_deadlock():
    """点击抓帧重入死锁回归（2026-09-30 真机审查发现）：旧版
    _grab_card_crop 外层 with _grab_lock 后调 _grab()，_grab() 内层再
    with 同一把锁——threading.Lock 不可重入，同线程二次获取=永久死锁。
    点卡且海克斯证据在窗内即触发：MouseLedger 线程挂死、后续点击全部
    零痕迹。修复后同线程一次调用必须返回。"""
    print("\n[11c] 点击抓帧重入死锁回归")
    import numpy as _np
    from hexa.core.screen_detect import ScreenDetector

    class _Ocr:
        available = True

    class _Layout:
        window = None

        def to_pixels(self, w, h, canvas=False):
            return {"cards": [(10, 10, 50, 50)],
                    "title_bands": [], "rerolls": []}

    det = ScreenDetector(kb, _Ocr(), layout=_Layout())
    det._grab = lambda screen=None: _np.zeros((100, 100, 3), dtype=_np.uint8)
    det._screen_size = lambda: (100, 100)
    crop = det._grab_card_crop(0)   # 修复前：同线程重入拿锁，本行永久挂死
    check("抓帧返回（无重入死锁）",
          crop is not None and crop.shape[0] == 50)
    check("越界卡号安全返回 None", det._grab_card_crop(5) is None)


def test_mouse_ledger_hook():
    """点击捕获 v2（2026-09-30 牛头案）：GetAsyncKeyState 轮询被 OCR
    活跃期饿死——轮询间隙 100ms+ 叠 Windows sleep 精度，60-80ms 的快速
    选卡点击整次漏掉（两局 7 轮选卡零记账、所有捕获点击均在 OCR 空闲期
    的定向证据）。改 WH_MOUSE_LL 低级钩子：系统投递事件，回调只做
    非阻塞投队列（慢回调会拖慢全系统鼠标，游戏内不可接受），处理线程
    消费路由。断言：钩子安装成功、队列→路由端到端、stop 干净退出。

    2026-10-13 加固（门禁误报案，clicks_20261013_151845.txt 实证）：
    LL 钩子与捕获子进程都是全机的，本测试窗口期内屏幕上任何真实左键
    点击（用户/其他程序，含 GetAsyncKeyState LSB 启动沿收编的近端按压
    ——ready+21ms 落一条点击行）都会经钩子入队并被正确路由进 got。
    真实点击被记账 = 记账链工作正常，不是缺陷；原断言 len(got)==2 把
    "窗口期全机无左键点击"这个测试管不住的环境条件也当成了失败条件。
    改为按 (事件, x, y, ts) 精确配对注入事件 + 保序——顺带把 ts 透传
    也纳入断言（原版未验）。"""
    print("\n[11d] 点击捕获 v2（LL 钩子）")
    got = []
    ml = MouseLedger(
        on_click=lambda x, y, ts=None: got.append(("click", x, y, ts)),
        on_reroll=lambda x, y, ts=None: got.append(("reroll", x, y, ts)),
        reroll_rect_provider=lambda: [[900, 600, 100, 80]])
    ml.start()
    try:
        time.sleep(0.5)
        check("LL 钩子安装成功", ml.mode == "hook" and ml.is_alive(),
              f"mode={ml.mode}")
        # 模拟钩子投递 → 处理线程路由端到端（v3 队列带来源标记）。
        # 注入事件带精确 ts：回调原样透传（_route 不改值），据此配对，
        # 窗口期混入的真实点击条目不参与判定
        ts_reroll = time.time()
        ml._queue.put(("hook", 940, 640, ts_reroll))      # reroll 矩形
        ts_click = time.time()
        ml._queue.put(("hook", 100, 100, ts_click))       # 矩形外
        want = (("reroll", 940, 640, ts_reroll),
                ("click", 100, 100, ts_click))
        deadline = time.time() + 3
        while not all(w in got for w in want) and time.time() < deadline:
            time.sleep(0.01)
        # 单处理线程 FIFO：注入的两条必须按入队顺序到达回调（reroll 先
        # 于 click）；真实点击的条目夹在中间不影响结论
        ok = all(w in got for w in want) \
            and got.index(want[0]) < got.index(want[1])
        check("队列→路由端到端（reroll 命中/on_click 透传）", ok, str(got))
    finally:
        ml.stop()
        ml.join(timeout=3)
    check("stop 干净退出（消息循环收 WM_QUIT + unhook）", not ml.is_alive())


def test_mouse_ledger_ll_big_pointer():
    """LL 钩子 64 位指针溢出回归（2026-10-02 真机案）：CallNextHookEx 未设
    原型时 ctypes 缺省把 l_param 按 32 位 c_int 转换，而 64 位下它是
    MSLLHOOKSTRUCT 堆指针（普遍 > 2^31）——每个鼠标事件 OverflowError，
    被回调机制吞成"Exception ignored"刷屏。修复：私有 user32 实例 +
    钩子全家桶显式原型。断言：超 32 位 l_param 纯透传不炸（n_code≠
    HC_ACTION 不 deref，任何环境确定性复现）；真实堆指针完整链路
    （cast + 入队 + 透传）无异常、事件照常入队。"""
    print("\n[11e] LL 钩子 64 位指针原型回归")
    import ctypes as _ct
    from hexa.core.mouse_ledger import _MSLLHOOKSTRUCT, HC_ACTION, \
        WM_LBUTTONDOWN

    got = []
    ml = MouseLedger(on_click=lambda x, y, ts=None: got.append((x, y)))
    try:
        # ① 纯透传：合成超界指针不 deref，修复前此行确定性 OverflowError
        ret = ml._hook_proc(1, WM_LBUTTONDOWN, 0xFFFF80001234)
        check("超 32 位 l_param 纯透传不炸（返回 LRESULT）",
              isinstance(ret, int))
        # ② 真实事件：x64 堆地址本就 > 2^31（原案触发条件），完整走
        #    cast + 入队 + CallNextHookEx
        ev = _MSLLHOOKSTRUCT()
        ev.pt.x, ev.pt.y = 137, 579
        big = _ct.addressof(ev)
        check("x64 堆地址确超 32 位 c_int（原案触发条件）",
              big > 0x7FFFFFFF, hex(big))
        ret = ml._hook_proc(HC_ACTION, WM_LBUTTONDOWN, big)
        check("真实事件大指针 cast+透传不炸", isinstance(ret, int))
        src, x, y, _ts = ml._queue.get(timeout=2)
        check("事件照常入队（记账链不受影响）", src == "hook"
              and (x, y) == (137, 579) and not got)   # 处理线程未启动不路由
    finally:
        ml.stop()
    check("未启动线程直接 stop 干净收尾", not ml.is_alive())


def test_mouse_ledger_game_mode():
    """双通道兜底回归（2026-10-02 寒冰案）：v2 LL 钩子上线后首局实证——
    客户端窗口期正常收沿，游戏窗口焦点期整整一局零事件（[MOUSE] 全 0、
    台账空）。腾讯全家桶（wegame/tcls/LeagueClient*）实测 High 提权、
    本工具 Medium，UIPI/反作弊级拦截对低级钩子生效；GetAsyncKeyState 读
    全局异步键态不受限（牛头案轮询局内可见的定向证据）。v3：set_game_mode
    局内并行开轮询通道；钩子/轮询同次按压 50ms 同位去重；局内双通道全零
    连续 2 窗打前台窗口+双方 IL 现场告警。"""
    print("\n[11f] 局内轮询兜底 + 双通道去重 + 零沿告警")
    import io
    from contextlib import redirect_stdout
    from hexa.core.mouse_ledger import foreground_owner, self_il

    check("self_il 返回可读 IL 标签",
          isinstance(self_il(), str) and "0x" in self_il(), self_il())
    check("foreground_owner 返回可读现场标签",
          isinstance(foreground_owner(), str) and "IL=" in foreground_owner())

    got = []
    ml = MouseLedger(on_click=lambda x, y, ts=None: got.append(("click", x, y)))
    # ① 相位切换：进局内打印一次、同值重入静默（champ select 重置重入）
    buf = io.StringIO()
    with redirect_stdout(buf):
        ml.set_game_mode(True)
        ml.set_game_mode(True)
    check("进入局内打印一次（重入静默）",
          buf.getvalue().count("轮询通道启用") == 1
          and "退出局内" not in buf.getvalue(), buf.getvalue())
    # ② 去重：钩子沿先入，轮询沿 50ms 窗内同位 → 去重不路由；异位/超窗
    #    照常路由（钩子漏捕第一下时后续真点击不被误吞）
    with redirect_stdout(io.StringIO()):
        t0 = time.time()
        ml._feed("hook", 500, 600, t0)        # 钩子沿 → 路由
        ml._feed("poll", 503, 602, t0 + 0.01)   # 窗内同位 → 去重
        ml._feed("poll", 800, 600, t0 + 1.0)    # 异位 → 路由
        ml._feed("poll", 501, 599, t0 + 1.1)    # 异位 → 路由
    check("双通道去重（同次按压不双记，真点击不误吞）",
          [g[1:] for g in got] == [(500, 600), (800, 600), (501, 599)],
          str(got))
    check("分源计数 hook=1 poll=2 去重=1",
          ml._hook_edges == 1 and ml._poll_edges == 2
          and ml._dup_edges == 1,
          f"h={ml._hook_edges} p={ml._poll_edges} d={ml._dup_edges}")
    # ③ 局内 poll 沿正常 → 汇总行有数、不触发告警
    ml2 = MouseLedger(on_click=lambda x, y, ts=None: None)
    with redirect_stdout(io.StringIO()):
        ml2.set_game_mode(True)
        ml2._feed("poll", 100, 100, time.time())
    buf2 = io.StringIO()
    with redirect_stdout(buf2):
        ml2._stat_ts -= 61.0
        ml2._maybe_report_edges(time.monotonic())
    check("局内有 poll 沿：汇总计数、不告警",
          "poll=1" in buf2.getvalue()
          and "[MOUSE][WARN]" not in buf2.getvalue(), buf2.getvalue())
    # ④ 局内双通道全零连续 2 窗 → 现场告警（前台属主 + 双方 IL），再重置
    buf3 = io.StringIO()
    with redirect_stdout(buf3):
        ml2._stat_ts -= 61.0
        ml2._maybe_report_edges(time.monotonic())    # 第 1 窗全零 → 计数
        ml2._stat_ts -= 61.0
        ml2._maybe_report_edges(time.monotonic())    # 第 2 窗全零 → 告警
        ml2._stat_ts -= 61.0
        ml2._maybe_report_edges(time.monotonic())    # 重置后新窗只计数
    warn_n = buf3.getvalue().count("[MOUSE][WARN]")
    check("局内双通道全零 2 窗触发现场告警（仅一次）", warn_n == 1,
          buf3.getvalue())
    check("告警含前台属主与本进程 IL 现场",
          "前台 " in buf3.getvalue() and "IL=" in buf3.getvalue())
    # ⑤ 退出局内：轮询停用打印一次；局外全零不告警（非局内常态）
    with redirect_stdout(io.StringIO()):
        ml2.set_game_mode(True)      # 幂等（上面流程未改状态）
    buf4 = io.StringIO()
    with redirect_stdout(buf4):
        ml2.set_game_mode(False)
        ml2.set_game_mode(False)
    check("退出局内打印一次（重入静默）",
          buf4.getvalue().count("轮询通道停用") == 1, buf4.getvalue())
    buf5 = io.StringIO()
    with redirect_stdout(buf5):
        ml2._stat_ts -= 61.0
        ml2._maybe_report_edges(time.monotonic())
        ml2._stat_ts -= 61.0
        ml2._maybe_report_edges(time.monotonic())
    check("局外全零不触发局内告警",
          "[MOUSE][WARN]" not in buf5.getvalue(), buf5.getvalue())
    # ⑥ 统计窗历史（复盘 JSON mouse_stats 字段源）：③④⑤ 共 6 窗，
    # 告警窗恰 1 且 game=True；局外窗 game=False 永不标 warn
    hist = ml2.stats_history()
    check("统计窗历史随窗落账（6 窗全键齐全）",
          len(hist) == 6 and all(
              {"ts", "hook", "poll", "dup", "ev", "game", "helper",
               "warn"} == set(e)
              for e in hist), str(hist))
    check("告警窗恰 1 且局内标记", [e["warn"] for e in hist].count(True) == 1
          and next(e for e in hist if e["warn"])["game"] is True)
    check("局外窗 game=False 不标 warn",
          all(not e["warn"] for e in hist if not e["game"]))
    check("局内 poll 沿进历史（③窗 poll=1）",
          any(e["poll"] == 1 and e["game"] for e in hist))


def test_click_watcher_proc():
    """独立捕获子进程回归（20261002 虚空之女案）：v3 双通道首局实证——
    选卡瞬间钩子+轮询双双零捕获（轮询 50Hz 采样、LSB 位有按压必留痕，
    零留痕 = 采样线程在按压前后完全没跑到），而非选卡期点击（死后商店
    等）双双正常、主进程明明活着（复盘 timeline 数秒一条）——指向主进程
    内部 GIL/调度饥饿（选卡期 = 检测器逐秒全帧 OCR 风暴）或系统层过滤。
    v4 加 click_watcher 独立子进程：独立解释器独立 GIL、NORMAL 优先级
    （父进程 BELOW_NORMAL 会被子进程继承，必须显式抬回，否则白装），
    会话文件协议（ready 行 + "ts x y" 行）、tail 进统一管道按点击时刻
    去重、父进程死亡自动退出。它既是修复候选也是鉴别仪器（它也瞎 =
    系统层过滤的铁证）。"""
    print("\n[11g] 捕获子进程（click_watcher）+ tail 去重")
    import io
    import os
    import subprocess as _sp
    import tempfile
    from contextlib import redirect_stdout
    from pathlib import Path as _Path
    from hexa.core.mouse_ledger import MouseLedger as _ML

    script = (_Path(__file__).resolve().parent.parent
              / "hexa" / "core" / "click_watcher.py")
    check("click_watcher.py 就位（子进程脚本）", script.exists())
    ml_src = script.read_text(encoding="utf-8")
    check("子进程显式抬回 NORMAL 优先级（继承 BELOW_NORMAL 必修）",
          "SetPriorityClass" in ml_src and "NORMAL_PRIORITY_CLASS" in ml_src)
    check("子进程观察父进程死亡（看门狗自动收工）",
          "WaitForSingleObject" in ml_src and "SYNCHRONIZE" in ml_src)

    tmp = _Path(tempfile.mkdtemp(prefix="smoke_watcher_"))
    out1 = tmp / "c1.txt"
    # ① 真实拉起：ready 行落盘、terminate 收工
    p1 = _sp.Popen([sys.executable, str(script), str(os.getpid()), str(out1)],
                   stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)
    try:
        ready = None
        deadline = time.time() + 6
        while time.time() < deadline and ready is None:
            if out1.exists():
                lines = out1.read_text(encoding="ascii").splitlines()
                ready = next((ln for ln in lines if ln.startswith("ready")),
                             None)
            if ready is None:
                time.sleep(0.1)
        check("子进程拉起即写 ready 行（含墙钟时刻）",
              ready is not None and len(ready.split()) == 2, str(ready))
    finally:
        p1.terminate()
        p1.wait(timeout=5)
    check("terminate 收工", p1.poll() is not None)

    # ② 父进程死亡自动退出：短命"父进程"退场后子进程自行收工
    parent = _sp.Popen([sys.executable, "-c", "import time; time.sleep(0.6)"])
    out2 = tmp / "c2.txt"
    p2 = _sp.Popen([sys.executable, str(script), str(parent.pid), str(out2)],
                   stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)
    parent.wait(timeout=5)
    try:
        p2.wait(timeout=5)
        check("父进程死亡子进程自动退出（看门狗生效）",
              p2.poll() is not None)
    except _sp.TimeoutExpired:
        p2.terminate()
        check("父进程死亡子进程自动退出（看门狗生效）", False, "5s 未退出")

    # ③ 会话文件行解析 + 跨通道按点击时刻去重（迟到副本不双记）
    check("行解析：点击行/ready/坏行",
          _ML._parse_helper_line("1790948751.810 1755 956")
          == (1790948751.81, 1755, 956)
          and _ML._parse_helper_line("ready 1790948751.8") is None
          and _ML._parse_helper_line("garbage") is None)
    got = []
    ml = MouseLedger(on_click=lambda x, y, ts=None: got.append((x, y, ts)))
    t0 = time.time()
    with redirect_stdout(io.StringIO()):
        ml._feed("hook", 500, 600, t0)          # 钩子先到
        ml._feed("poll", 503, 602, t0 + 0.01)   # 子进程迟到副本 → 去重
        ml._feed("poll", 800, 600, t0 + 1.0)    # 真新点击 → 路由（带 ts 透传）
    check("迟到副本按点击时刻去重、真点击透传 ts",
          [(g[0], g[1]) for g in got] == [(500, 600), (800, 600)]
          and abs(got[1][2] - (t0 + 1.0)) < 1e-6, str(got))


def test_input_instrument_kit():
    """输入鉴别仪器回归（20261003 皮城女警案）：v4 子进程全程活着且采样
    节奏正常（CPU 开销吻合）仍看不到选卡按压，而客户端/商店/任务栏点击
    正常——"游戏画面焦点期的按压不进全局输入层"。仪器组：①钩子全事件
    计数（游戏内移动恒流，事件=0 即钩子连移动都没收到→输入整体消失）；
    ②全按键按下沿限频留痕（排除右/侧键选卡、驱动重映射等平凡解释）；
    ③子进程心跳/退出报文协议（hb 停滞=被挂起的直接证据，bye 区分自行
    退出）；④激活帧存档 + 丢弃点击全屏定格（坐标争议一锤定音）。"""
    print("\n[11h] 输入鉴别仪器（全事件计数/全按键留痕/心跳协议/帧存档）")
    import ctypes as _ct
    import io
    from contextlib import redirect_stdout
    from hexa.core.mouse_ledger import (HC_ACTION, WM_MBUTTONDOWN,
                                        WM_MOUSEMOVE, WM_RBUTTONDOWN,
                                        WM_XBUTTONDOWN, _MSLLHOOKSTRUCT,
                                        LLMHF_INJECTED)
    from hexa.core.screen_detect import ScreenDetector

    ml = MouseLedger(on_click=lambda x, y, ts=None: got.append((x, y)))
    got = []
    buf = io.StringIO()
    with redirect_stdout(buf):
        # ① 移动事件：计数、不入队不路由
        ret = ml._hook_proc(HC_ACTION, WM_MOUSEMOVE, 0)
        check("移动事件计入全事件数（不入队不路由）",
              isinstance(ret, int) and ml._event_count == 1 and not got)
        # ② 右键/中键/侧键：限频留痕投队列、不入账（排除非左键选卡解释）。
        #    20261013 改：回调在系统鼠标路径上，print 的控制台锁阻塞会拖慢
        #    全系统鼠标——留痕改投 ("log", 文案) 由处理线程打
        ev = _MSLLHOOKSTRUCT()
        ev.pt.x, ev.pt.y, ev.flags = 941, 395, LLMHF_INJECTED
        ml._hook_proc(HC_ACTION, WM_RBUTTONDOWN, _ct.addressof(ev))
        ml._btn_log_ts = 0.0   # 限频重置：下一条不受 2s 窗抑制
        ml._hook_proc(HC_ACTION, WM_MBUTTONDOWN, _ct.addressof(ev))
        import queue as _q
        notes = []
        try:
            while True:
                item = ml._queue.get_nowait()
                if item[0] == "log":
                    notes.append(item[1])
        except _q.Empty:
            pass
        check("非左键按键留痕（含注入标记、投队列由处理线程打）",
              any("按键 RB (941,395) 注入" in n for n in notes)
              and any("按键 MB" in n for n in notes) and not got
              and ml._event_count == 3, str(notes))
        # ③ 统计窗：事件数进汇总行与历史记录
        ml._stat_ts -= 61.0
        buf2 = io.StringIO()
        with redirect_stdout(buf2):
            ml._maybe_report_edges(time.monotonic())
        check("汇总行含事件数", "事件=3" in buf2.getvalue(),
              buf2.getvalue()[-200:])
        hist = ml.stats_history()
        check("历史记录含 ev 字段", hist and hist[-1]["ev"] == 3, str(hist[-1]))
    # ④ 子进程心跳/退出报文协议
    watcher_src = (Path(__file__).resolve().parent.parent
                   / "hexa" / "core" / "click_watcher.py").read_text(
                       encoding="utf-8")
    check("子进程心跳协议（hb 每 5s）",
          '"hb {now:.3f}' in watcher_src and "HB_INTERVAL = 5.0" in watcher_src)
    check("子进程退出报文（bye）+ Win32 显式原型（64 位句柄）",
          '"bye {time.time():.3f}' in watcher_src
          and "WaitForSingleObject.restype" in watcher_src)
    check("tail 识别心跳与退出报文",
          'parts[0] == "hb"' in Path(__file__).resolve().parent.parent.joinpath(
              "hexa/core/mouse_ledger.py").read_text(encoding="utf-8")
          and 'parts[0] == "bye"' in Path(__file__).resolve().parent.parent
          .joinpath("hexa/core/mouse_ledger.py").read_text(encoding="utf-8"))
    # ⑤ 激活帧存档 + 丢弃点击全屏定格（app 接线）
    app_src = (Path(__file__).resolve().parent.parent / "app.py").read_text(
        encoding="utf-8")
    check("激活帧存档接线（frame_sink）",
          "detector.frame_sink = _frame_sink" in app_src
          and "round_{time.strftime('%Y%m%d_%H%M%S')}" in app_src)
    check("丢弃点击全屏定格接线（rect_miss/no_hex_evidence 带截图）",
          "_capture_full_drop(x, y)" in app_src
          and "drop_{time.strftime('%Y%m%d_%H%M%S')}" in app_src
          and app_src.count('"image": shot') >= 2)
    check("检测器激活帧走 frame_sink（错位争议一锤定音）",
          "frame_sink" in (Path(__file__).resolve().parent.parent
                           / "hexa" / "core" / "screen_detect.py")
          .read_text(encoding="utf-8"))


def test_auto_elevation():
    """自动提权回归（20261004 皮城女警案定案）：局内 ev=0 连鼠标移动都
    收不到、切出窗口瞬间涌进 7187 事件——游戏窗口提权(High)前台期输入
    对 Medium 进程完全不可见（UIPI），管理员实验未生效（用户 uv run 启动
    IL=Medium）。修复：启动检测 TokenElevation，未提权自动 ShellExecute
    runas 重启自身（UAC 一次），settings [diagnostics] elevate_auto 可关；
    重启目标必须用仓库 venv 的 pythonw（uv run 下 sys.executable 是
    anaconda 本体，直接重启丢虚拟环境）。附带修复：v3 的 lambda 吞掉了
    on_end_of_game 的 reason 参数（终局流程 TypeError 中断数日）。"""
    print("\n[11i] 自动提权 + on_end_of_game 参数透传")
    from hexa.core.mouse_ledger import is_elevated

    check("is_elevated 返回布尔（TokenElevation 探针）",
          isinstance(is_elevated(), bool), str(is_elevated()))
    app_src = (Path(__file__).resolve().parent.parent / "app.py").read_text(
        encoding="utf-8")
    check("启动自动提权门控（settings 可关）",
          'settings.get("diagnostics", "elevate_auto"' in app_src
          and "is_elevated()" in app_src
          and 'ShellExecuteW(\n            None, "runas"' in app_src)
    check("提权重启用仓库 venv pythonw（uv run 兼容）",
          '.venv" / "Scripts" / "pythonw.exe' in app_src
          and "os.path.abspath(sys.argv[0])" in app_src)
    check("UAC 拒绝降级 WARN（不阻塞主流程）",
          "提权未确认" in app_src and "return" in app_src)
    check("on_end_of_game 参数透传（v3 lambda 吞参回归）",
          "session.on_end_of_game(*a)" in app_src)
    # 提权子进程 = 无控制台 pythonw：stdout/stderr 为 None，tee 之前的
    # 任何 print（知识库加载 [OK] 行等）都会 AttributeError 炸进程
    # （20261004 UAC 点"是"后无窗实锤）——垫流 + tee 提前到 KB 之前
    check("pythonw 垫流防护（stdout/stderr=None 兜底）",
          "if sys.stdout is None:" in app_src
          and "open(os.devnull" in app_src)
    check("tee 提前到知识库加载之前（早期打印有归处）",
          app_src.index("_tee_path = BASE_DIR")
          < app_src.index("kb = KnowledgeBase()"))
    # 递归保险 + 绕开 uv trampoline（20261004 提权递归案：跳板 spawn 真
    # 解释器时丢提权令牌 → 子进程仍 Medium → 再请求 → 8 分钟 1510 实例）
    check("提权递归保险（重启标记在身不再二次请求）",
          '"--elevated-relaunch" in sys.argv' in app_src
          and "提权重启未生效" in app_src)
    check("提权重启直启基础解释器（绕开 trampoline）+ PYTHONPATH 保依赖",
          'pyvenv.cfg' in app_src and "PYTHONPATH" in app_src
          and '--elevated-relaunch' in app_src)
    # 本机真值：pyvenv.cfg 能解析出存在的 pythonw（提权目标有效）
    import os as _os
    from hexa.config import BASE_DIR
    cfg = BASE_DIR / ".venv" / "pyvenv.cfg"
    if cfg.exists():
        home = None
        for line in cfg.read_text(encoding="utf-8").splitlines():
            if line.lower().startswith("home"):
                home = _os.path.dirname(line.split("=", 1)[1].strip())
                break
        check("pyvenv.cfg 解析出可用基础 pythonw（本机真值）",
              home and _os.path.exists(_os.path.join(home, "pythonw.exe")),
              str(home))
        check("venv site-packages 存在（PYTHONPATH 依赖保底）",
              (BASE_DIR / ".venv" / "Lib" / "site-packages").exists())


# ── 10. 点击链诊断 + stdout tee 留档（2026-09-29 台账复发案） ─────

def test_click_diag_and_tee():
    """台账复发案回归：海克斯识别成功但台账空，旧版 _on_click 静默丢弃
    分支（矩形未命中/无海克斯证据/reroll 无证据）无线索可查，且控制台
    一关 stdout 全丢。修复：三处丢弃全上限频诊断（面板+timeline 双落），
    LogRedirector 加 tee 文件留档。"""
    import io
    import queue as _queue
    from hexa.ui.theme import LogRedirector

    print("\n[10] 点击链丢弃诊断 + stdout tee 留档")

    tmp = Path(tempfile.mkdtemp(prefix="smoke_tee_"))
    tee_path = tmp / "app.log"
    q = _queue.Queue()
    orig = io.StringIO()
    red = LogRedirector(q, orig, tee_path=tee_path)
    red.write("hello tee\n")
    check("tee: 日志面板收到带时间戳行", q.qsize() == 1
          and "hello tee" in q.get())
    check("tee: 原流保留", orig.getvalue() == "hello tee\n")
    check("tee: 文件落盘", tee_path.exists()
          and "hello tee" in tee_path.read_text(encoding="utf-8"))
    bad = LogRedirector(q, None, tee_path=tmp / "no_dir" / "x.log")
    bad.write("still ok\n")
    check("tee: 路径打不开不崩、队列照收（留档失败不阻塞日志主链路）",
          q.qsize() == 1)

    app_src = (Path(__file__).resolve().parent.parent / "app.py").read_text(
        encoding="utf-8")
    seg_click = app_src[app_src.index("def _on_click")
                        :app_src.index("def _record_click")]
    seg_reroll = app_src[app_src.index("def _on_reroll")
                         :app_src.index("ledger = MouseLedger")]
    check("_on_click rect_miss：界面在屏但未命中卡片矩形 → 诊断"
          "（标定错位直接证据，含落点+矩形）",
          "rect_miss" in seg_click and "标定错位嫌疑" in seg_click
          and 'core.state == "active"' in seg_click)
    check("_on_click no_hex_evidence：矩形命中但无海克斯证据 → 诊断",
          "no_hex_evidence" in seg_click)
    check("_on_reroll reroll_no_evidence：刷新命中但无证据 → 诊断",
          "reroll_no_evidence" in seg_reroll)
    check("诊断写 timeline（click_dropped 随复盘日志事后可查）",
          "click_dropped" in app_src)
    check("诊断按 key 限频（防对局期刷屏）",
          "_click_diag_ts.get(key" in app_src)
    check("stdout/stderr tee 落盘接线（log/app_启动时刻.log）",
          "tee_path=_tee_path" in app_src
          and '"log"' in app_src
          and "app_{time.strftime('%Y%m%d_%H%M%S')}" in app_src)


# ── 11. 点击链黑匣子（clicks 记录 + 定格截图落库） ────────────────

def test_click_blackbox():
    """台账排障黑匣子（2026-09-29 复发案二阶段）：每次卡片点击的终点
    记录（坐标/卡号/分支/结果/OCR 原文/截图文件名）进 session.clicks
    随复盘日志落盘；点击时刻定格帧经 capture_sink 写 log/captures/ PNG。
    台账缺记录时三方对账：clicks × 截图 × [LEDGER] 诊断日志。"""
    import json as _json
    import numpy as _np2

    print("\n[11] 点击链黑匣子（clicks 落盘 + 截图 sink）")

    s = GameSession(kb, rules)
    for i in range(310):
        s.log_click({"x": i, "y": i, "card": 1, "branch": "direct",
                     "result": "recorded", "name": "不祥契约"})
    check("log_click 环形上限 300（保尾部）", len(s.clicks) == 300
          and s.clicks[-1]["x"] == 309 and s.clicks[0]["x"] == 10)
    check("log_click 自动补 ts 且不改写调用方 dict",
          all("ts" in c for c in s.clicks))
    s.reset()
    check("reset 清空 clicks", s.clicks == [])

    # 纯点击留痕局（台账/建议双空、无 augment_unverified）也必须落盘：
    # "点击全被丢"的局 clicks 正是唯一现场（flush 非空门含 clicks）
    s2 = GameSession(kb, rules)
    s2._game_t0 = time.time() - 1000
    s2.stage = "in_game"
    s2.log_click({"x": 640, "y": 720, "card": 1, "branch": "drop",
                  "result": "dropped_rect_miss", "name": None,
                  "raw": None, "image": None})
    games_dir = _SMOKE_BASE / "log" / "games"
    n0 = len(list(games_dir.glob("*.json"))) if games_dir.exists() else 0
    s2.flush_pending_review()
    files = sorted(games_dir.glob("*.json"))
    want_prefix = time.strftime("%Y%m%d_%H%M%S", time.localtime(s2._game_t0))
    mine = [p for p in files if p.name.startswith(want_prefix)]
    check("纯点击留痕局 flush 兜底落盘（非空门含 clicks）",
          len(mine) == 1, f"n0={n0} files={[p.name for p in files]}")
    doc = _json.loads(mine[-1].read_text(encoding="utf-8"))
    check("复盘 doc 含 clicks 字段（记录完整字段）",
          len(doc.get("clicks", [])) == 1
          and doc["clicks"][0]["result"] == "dropped_rect_miss"
          and doc["clicks"][0]["x"] == 640
          and isinstance(doc["clicks"][0]["ts"], float), str(doc.get("clicks")))

    # app.py 源码断言：终点接线齐全
    app_src = (Path(__file__).resolve().parent.parent / "app.py").read_text(
        encoding="utf-8")
    seg_diag = app_src[app_src.index("def _click_diag")
                       :app_src.index("def _on_click")]
    seg_click = app_src[app_src.index("def _on_click")
                        :app_src.index("def _record_click")]
    seg_rec = app_src[app_src.index("def _record_click")
                      :app_src.index("def _on_reroll")]
    seg_rr = app_src[app_src.index("def _on_reroll")
                     :app_src.index("ledger = MouseLedger")]
    check("_on_click 点击时刻 capture_click_evidence 定格+落盘，"
          "直记/补扫消费同一 crop（截图与识别同像素）",
          "capture_click_evidence(idx)" in seg_click
          and "crop=crop" in seg_click)
    check("_record_click 终点组装 clicks（ev 上下文/direct/rescan 分支）",
          "session.log_click" in seg_rec and '"branch": branch' in seg_rec
          and '_blackbox("recorded" if ok else "duplicate"' in seg_rec)
    check("_on_reroll 带坐标+点击时刻且终点 log_click（reroll_rescan）",
          "def _on_reroll(x, y, ts=None)" in seg_rr
          and '"result": "reroll_rescan"' in seg_rr)
    check("丢弃分支 clicks 记录（打印限频不限记录）",
          '"result": f"dropped_{key}"' in seg_diag
          and seg_diag.index("if first") < seg_diag.index("session.log_click"))
    check("capture_sink 接线 + 开关（diagnostics.click_capture 默认开）",
          "detector.capture_sink = _capture_sink" in app_src
          and 'settings.get("diagnostics", "click_capture"' in app_src)
    check("截图写 log/captures/ PNG（imencode 绕 ANSI 路径限制）",
          '"captures"' in app_src and "cv2.imencode" in app_src)

    # MouseLedger.on_reroll 带坐标回调（app._on_reroll 坐标来源）
    ml_src = (Path(__file__).resolve().parent.parent
              / "hexa" / "core" / "mouse_ledger.py").read_text(
                  encoding="utf-8")
    check("MouseLedger 路由 reroll 时传 (x, y, ts)",
          "self.on_reroll(x, y, ts)" in ml_src)

    # GameSession.review doc 的 clicks 序列化不含 numpy/不可 JSON 类型
    s3 = GameSession(kb, rules)
    s3.log_click({"x": 1, "y": 2, "card": 2, "branch": "rescan",
                  "result": "recorded", "name": "不祥契约",
                  "raw": None,
                  "image": "click_20260929_120000_000_card3.png",
                  "extra": _np2.zeros(3, dtype=_np2.float32).tolist()})
    try:
        blob = _json.dumps(
            [dict(c, ts=round(c["ts"], 3)) for c in s3.clicks],
            ensure_ascii=False)
        check("clicks 可 JSON 序列化（复盘落盘不炸）", "不祥契约" in blob)
    except TypeError as e:
        check("clicks 可 JSON 序列化（复盘落盘不炸）", False, repr(e))


# ── 12. UI 设计系统（Quiet Dark v3，2026-09-30 重构） ─────────────

def test_ui_design_system():
    """UI 层离线断言（无 Tk 窗口、无显示环境要求）：

    1. 调色板单源 —— `#rrggbb` 只允许出现在 theme.py（overlay 曾自带一套
       重复色值与 theme 分叉，UI 改色时最易两处各改一处）
    2. 档位色覆盖 S/A/B/C/? 且全部取自 Palette
    3. `fit_height` 纯函数：贴内容 / 夹屏内 / 收缩迟滞（overlay 死区与抖动）
    4. token 完整性：UI 里 `Palette["x"]` 的每个 x 都真实存在（typo 在
       运行时才炸，冒烟提前拦）
    5. emoji 清洗：剥掉彩色 emoji、保留 ①②③ 与 ✓✗（卡序/识别标记）
    6. 「路线」行不再出现在 UI（用户口径：路线不是 ad/ap/坦克三键）
    """
    import re as _re
    from hexa.ui import theme as _theme
    from hexa.ui.overlay import fit_height as _fit
    from hexa.ui.theme import GRADES, Metrics, Palette, Type, _is_emoji, strip_emoji

    print("\n[12] UI 设计系统（token / 档位色 / 贴内容高度 / 去 emoji）")
    ui_dir = Path(__file__).resolve().parent.parent / "hexa" / "ui"
    srcs = {p.name: p.read_text(encoding="utf-8")
            for p in sorted(ui_dir.glob("*.py"))}

    def literals(src, skip_names=()):
        """取"真正会被渲染/参与逻辑"的字符串字面量：跳过 docstring 与
        指定名字的赋值（emoji 剥离集合自身含被禁字符，须豁免）。
        注释里写旧色值/旧 emoji 做说明是合理的，不该被断言误伤。"""
        import ast as _ast
        tree = _ast.parse(src)
        skip = set()
        for node in _ast.walk(tree):
            body = getattr(node, "body", None)
            if isinstance(node, (_ast.Module, _ast.ClassDef, _ast.FunctionDef,
                                 _ast.AsyncFunctionDef)) and body:
                head = body[0]
                if (isinstance(head, _ast.Expr)
                        and isinstance(head.value, _ast.Constant)
                        and isinstance(head.value.value, str)):
                    skip.add(id(head.value))
            if isinstance(node, _ast.Assign):
                names = [t.id for t in node.targets if isinstance(t, _ast.Name)]
                if any(n in skip_names for n in names):
                    for c in _ast.walk(node):
                        if isinstance(c, _ast.Constant):
                            skip.add(id(c))
        return [n.value for n in _ast.walk(tree)
                if isinstance(n, _ast.Constant) and isinstance(n.value, str)
                and id(n) not in skip]

    # 1) 调色板单源
    hexpat = _re.compile(r"#[0-9a-fA-F]{6}\b")
    hits = {}
    for name, text in srcs.items():
        if name == "theme.py":
            continue
        found = []
        for lit in literals(text):
            found += hexpat.findall(lit)
        if found:
            hits[name] = found
    check("调色板单源：色值只出现在 theme.py（UI 改色不许就地写死）",
          not hits, str(hits))
    check("Palette 本身为合法 6 位 hex 且键数 >= 15",
          all(_re.fullmatch(r"#[0-9A-Fa-f]{6}", v) for v in Palette.values())
          and len(Palette) >= 15, f"{len(Palette)} keys")

    # 2) 档位色
    check("档位色覆盖 S/A/B/C/?", set(GRADES) >= {"S", "A", "B", "C", "?"},
          str(sorted(GRADES)))
    check("档位色全部取自 Palette（不另立色值）",
          all(v in Palette.values() for v in GRADES.values()))
    check("档位 S>A>B 各自不同色（避免整块同色回归）",
          len({GRADES["S"], GRADES["A"], GRADES["B"]}) == 3)

    # 3) fit_height：贴内容 / 夹屏内 / 收缩迟滞
    floor, screen = 150, 1440
    check("fit_height 内容不足时贴内容（不再强撑 560 下限）",
          _fit(430, floor, screen, 560) == 430, str(_fit(430, floor, screen, 560)))
    check("fit_height 内容超屏时夹到 屏-40",
          _fit(2000, floor, screen, 0) == screen - 40)
    check("fit_height 低于下限时保留下限",
          _fit(60, floor, screen, 0) == floor)
    check("fit_height 收缩迟滞 16px（内容忽长忽短不抖窗）",
          _fit(545, floor, screen, 560) == 560      # 差 15 → 不动
          and _fit(544, floor, screen, 560) == 544)  # 差 16 → 收缩
    check("fit_height 增长立即生效（内容多了马上看得到）",
          _fit(700, floor, screen, 560) == 700)

    # 4) token 完整性
    tokpat = _re.compile(r'\bP(?:alette)?\["(\w+)"\]')
    used = set()
    for text in srcs.values():
        used |= set(tokpat.findall(text))
    missing = sorted(used - set(Palette))
    check(f"token 完整性：UI 引用的 {len(used)} 个色 token 全部存在",
          not missing, str(missing))
    check("Type/Metrics 键齐全（字号与间距标尺被引用）",
          {"title", "body", "small", "ov_hero", "ov_body", "ov_meta"} <= set(Type)
          and {"pad_card", "rail_w", "badge"} <= set(Metrics),
          f"Type={sorted(Type)} Metrics={sorted(Metrics)}")

    # 5) emoji 清洗
    check("strip_emoji 剥掉彩色 emoji（逻辑层文案经渲染边界清洗）",
          strip_emoji("🔄 卖无尽 → 买星蚀") == "卖无尽 → 买星蚀"
          and strip_emoji("💰 距星蚀还差 400，可攒") == "距星蚀还差 400，可攒",
          repr(strip_emoji("🔄 卖无尽 → 买星蚀")))
    check("strip_emoji 保留卡序与识别标记（①②③ / ✓ / ✗）",
          strip_emoji("① [S] 贪欲束缚 ✓已选") == "① [S] 贪欲束缚 ✓已选")
    check("strip_emoji 空值安全", strip_emoji("") == "" and strip_emoji(None) == "")
    bad = []
    for name, text in srcs.items():
        for lit in literals(text, skip_names=("_EMOJI_BMP",)):
            hit = [c for c in lit if _is_emoji(c)]
            if hit:
                bad.append(f"{name}:{''.join(hit)}")
    check("UI 字符串无彩色 emoji（简约约束的永久守卫）", not bad, str(bad[:5]))

    # 6) 路线行已下线（用户口径：路线不是 ad/ap/坦克三键）
    route = [n for n in ("overlay.py", "main_window.py")
             if any("路线" in v for v in literals(srcs[n]))]
    check("UI 不再显示「路线」行（current_path 仍在引擎内供选候选/复盘）",
          not route, str(route))

    # 6b) 海克斯时刻等待态文案契约（提示语优化案 20261013）：识别等待态
    #     必须带纠错指引（OCR 未识别/误记时玩家要知道台账与 F9 入口），
    #     且两段文案单源 theme.py——overlay 曾自带一份 DETECT_TEXT 漂移
    check("识别等待态文案单源 theme 且带纠错指引（台账/F9）",
          "识别中" in _theme.DETECT_TEXT
          and "台账" in _theme.UNRECOGNIZED_HINT
          and "F9" in _theme.UNRECOGNIZED_HINT,
          f"{_theme.DETECT_TEXT} / {_theme.UNRECOGNIZED_HINT}")
    check("overlay 识别等待态引用 theme（不再自带文案，拼接指引）",
          'DETECT_TEXT = "' not in srcs["overlay.py"]
          and "DETECT_BODY = DETECT_TEXT + " in srcs["overlay.py"]
          and "UNRECOGNIZED_HINT" in srcs["overlay.py"])

    # 7) 应用版本号单一来源（hexa.__version__ ↔ pyproject 不得漂移）
    import tomllib as _toml
    from hexa import __version__
    from hexa.ui.theme import version_label as _vlabel
    root = Path(__file__).resolve().parent.parent
    try:
        pp = _toml.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
        pp_ver = pp.get("project", {}).get("version", "")
    except Exception as e:  # noqa: BLE001
        pp_ver = f"<读不到: {e}>"
    check("应用版本号：hexa.__version__ 与 pyproject 一致",
          pp_ver == __version__, f"pyproject={pp_ver} __version__={__version__}")
    check("版本号格式为 vX.Y.Z", _vlabel() == f"v{__version__}"
          and __version__.count(".") == 2, _vlabel())
    titles = " ".join(v for n in ("main_window.py", "settings_window.py")
                      for v in literals(srcs[n]))
    check("两处窗口标题/角标都引用 version_label()（不各自硬写版本串）",
          "version_label()" in srcs["main_window.py"]
          and "version_label()" in srcs["settings_window.py"]
          and not [v for v in literals(srcs["main_window.py"])
                   + literals(srcs["settings_window.py"])
                   if __version__ in v],
          titles[:60])

    # 8) N8 overlay 重绘签名去重（20261020）：签名涵盖全部可见面。
    #    方向「宁多勿漏」——多含输入最多偶尔多画一帧，漏含字段 = 该字段
    #    变化永不刷新（隐性冻结），故逐可见面做敏感度断言
    import copy as _copy
    from hexa.ui.overlay import overlay_content_signature as _ocs
    base = {
        "stage": "in_game", "my_hero": "暗裔剑魔", "my_level": 11,
        "coach_latest": "敌方治疗多，留意重伤", "skill_order": "Q>E>W",
        "augments": [{"name": REAL_AUG, "tier": "棱彩", "round_id": 0,
                      "tier_src": "ocr"}],
        "threat": "物伤×2 | 治疗:血港鬼影", "suggestion": "买多兰之刃",
        "suggestion_kind": "next_items", "swap_forecast": "",
        "engine": {"inflight": 0, "ctx_source": "ai"},
        "card_ranks": [], "card_ranks_pending": False, "hex_active": False,
        "hex_recognized": False, "hex_picked": None, "hex_last": "",
    }
    check("内容签名稳定：同一状态两次计算一致",
          _ocs(base) == _ocs(_copy.deepcopy(base)))
    check("内容签名不随无关键漂移（ui_state 新增字段不触发重绘）",
          _ocs(base) == _ocs({**base, "future_key": 1}))
    flips = {
        "阶段": {"stage": "champ_select"},
        "英雄": {"my_hero": "寒冰射手"},
        "等级": {"my_level": 12},
        "军师": {"coach_latest": "换句话"},
        "加点": {"skill_order": "W>Q>E"},
        "台账-名字": {"augments": [{"name": "别的海克斯", "tier": "棱彩",
                                "round_id": 0, "tier_src": "ocr"}]},
        "台账-品质": {"augments": [{"name": REAL_AUG, "tier": "黄金",
                                "round_id": 0, "tier_src": "ocr"}]},
        "台账-轮次": {"augments": [{"name": REAL_AUG, "tier": "棱彩",
                                "round_id": 1, "tier_src": "ocr"}]},
        "台账-来源": {"augments": [{"name": REAL_AUG, "tier": "棱彩",
                                "round_id": 0, "tier_src": "prior"}]},
        "威胁": {"threat": "法伤×3"},
        "建议正文": {"suggestion": "买红水晶"},
        "建议替换轨": {"suggestion_kind": "swap_items"},
        "替换预告": {"swap_forecast": "六神了"},
        "AI在途-inflight": {"engine": {"inflight": 1, "ctx_source": "ai"}},
        "AI在途-生成中": {"engine": {"inflight": 0, "ctx_source": "生成中"}},
        "档位行-卡名": {"card_ranks": [{"name": "另一张卡", "grade": "S",
                                    "reason": "先手强"}]},
        "档位行-评级": {"card_ranks": [{"name": REAL_AUG, "grade": "A",
                                    "reason": "先手强"}]},
        "档位行-理由": {"card_ranks": [{"name": REAL_AUG, "grade": "S",
                                    "reason": "换句话"}]},
        "识别等待": {"card_ranks_pending": True},
        "界面在屏": {"hex_active": True},
        "已识别": {"hex_recognized": True},
        "上轮结果": {"hex_last": "✓ 已选 无尽之刃"},
        "点选卡": {"hex_picked": [1, REAL_AUG]},
    }
    blind = [label for label, patch in flips.items()
             if _ocs({**_copy.deepcopy(base), **patch}) == _ocs(base)]
    check(f"签名敏感度：全部 {len(flips)} 个可见面变化都换签名（漏=冻结）",
          not blind, str(blind))
    # 签名去重的消费端接线：500ms 轮询签名一致整帧跳过（不 config 不量高）
    check("overlay 500ms 轮询走签名去重（一致跳过 _refresh_once 全部重绘）",
          "sig = overlay_content_signature(state)" in srcs["overlay.py"]
          and "if sig == self._last_sig:" in srcs["overlay.py"]
          and "self._last_sig = sig" in srcs["overlay.py"])

    # 9) N8 topmost keepalive 接线（20261020）：每 1s SetWindowPos 重申
    #    置顶，四轻标志（不动几何/不抢焦点/不重绘）+ finally 续约
    ka = srcs["overlay.py"][srcs["overlay.py"].index("def _keep_topmost"):]
    ka = ka[:ka.index("\n    def ") + 1]   # 只取本方法体做断言
    check("keepalive 用 SetWindowPos 重申 HWND_TOPMOST（非一次性 -topmost）",
          "SetWindowPos" in ka and "HWND_TOPMOST" in ka)
    check("keepalive 轻：NOMOVE/NOSIZE/NOACTIVATE/NOREDRAW 四标志齐",
          all(f in ka for f in ("SWP_NOMOVE", "SWP_NOSIZE",
                                "SWP_NOACTIVATE", "SWP_NOREDRAW")))
    check("keepalive 不重绘不重查询（方法体内无 update_idletasks/"
          "winfo_reqheight/ui_state）",
          not any(f in ka for f in ("update_idletasks", "winfo_reqheight",
                                    "ui_state")))
    check("keepalive 1s 续约在 finally（异常不掐链）+ 启动接线",
          "finally:" in ka and "TOPMOST_KEEPALIVE_MS, self._keep_topmost"
          in ka and "TOPMOST_KEEPALIVE_MS = 1000" in srcs["overlay.py"])

    # 10) 20261020 浮窗签名提交时序 + 台账轮次直出 + 主窗卡片滚动画布
    #     （源级断言，无 Tk 窗口；行为级已真机验证）
    ov_src, mw_src = srcs["overlay.py"], srcs["main_window.py"]
    check("overlay 签名整帧画完才提交（_last_sig 置位在 _fit_height 之后，"
          "唯一一处；失败帧不提交→下一帧原样重画自愈）",
          ov_src.index("self._fit_height()")
          < ov_src.index("self._last_sig = sig")
          and ov_src.count("self._last_sig = sig") == 1)
    check("台账轮次 round_id 直出（浮窗+主窗去掉 +1，与游戏轮次/日志同口径）",
          'round_no=a.get("round_id")' in ov_src and "round_no=rid," in mw_src
          and "rid + 1" not in ov_src and "rid + 1" not in mw_src
          and 'round_id") + 1' not in ov_src)
    check("主窗页面化工作台仍挂滚动画布（create_window/滚轮祖籍过滤/校准前顶画布高）",
          "create_window" in mw_src and "<MouseWheel>" in mw_src
          and "self.canvas.config(height=main.winfo_reqheight())" in mw_src
          and 'self.pages = {key: tk.Frame(main' in mw_src)

    # 11) 20261021 双栏仪表盘案 + 浮窗美化案：新架构契约守卫
    #     （源级断言，无 Tk 窗口；行为级已真机出图验证）
    th_src = srcs["theme.py"]
    check("主窗三页导航 + 本局双栏：页面键/两列 uniform/复盘独立页",
          '("game", "本局"), ("review", "复盘")' in mw_src
          and '("data", "数据")' in mw_src
          and "grid_columnconfigure(0, weight=1, uniform=" in mw_src
          and "grid_columnconfigure(1, weight=1, uniform=" in mw_src
          and 'self._card(review, "上局账本"' in mw_src
          and "col_l" in mw_src and "col_r" in mw_src)
    check("主窗日志可折叠 + 评级卡复用统一 fit 渲染",
          "def _toggle_log(" in mw_src and "self.log_outer.pack_forget()" in mw_src
          and "format_fit_line(fit)" in mw_src and "self.ranks_fit" in mw_src)
    check("overlay 行动优先：建议 → 海克斯时刻 → 军师语境",
          ov_src.index("self._suggest =") < ov_src.index("self._mid =")
          < ov_src.index("self._coach,"))
    st_src = srcs["settings_window.py"]
    check("设置窗分页 + UI 队列线程边界 + 可选套路缓存状态",
          "ttk.Notebook" in st_src and "ui_queue.put(done)" in st_src
          and "cache/strategies/index.json" in st_src
          and "未配置" in st_src)
    check("主窗换行按**列宽**算（wraplength 随容器宽，不随窗口宽）",
          "def _wrap_in(" in mw_src and "def _resize_group(" in mw_src
          and "self._wrap_groups" in mw_src
          and "self._wraps" not in mw_src)
    check("主窗滚动条按需显隐（内容装得下就藏起来；右侧槽固定宽→画布宽恒定）",
          "def _sync_scroll(" in mw_src
          and "self.scroll.pack_forget()" in mw_src
          and "width=SCROLL_GUTTER" in mw_src)
    check("主窗窗口随内容长高（夹屏内）：满载内容不被裁掉（一屏看全）",
          "def _fit_window(" in mw_src
          and "self.root.winfo_screenheight() - 90" in mw_src
          and "self.main.winfo_reqheight()" in mw_src)
    check("浮窗描边面板：framed_panel 由工厂自己 pack 外层、只返回内层"
          "（Tk 里父容器创建即固定，调用方再 pack 内层=挂不上去）",
          "def framed_panel(" in th_src and "if pack:" in th_src
          and "outer.pack(**pack)" in th_src)
    check("浮窗不再自行 pack 面板内层（改为把 pack 交给工厂）",
          "self.panel = framed_panel(self.win" in ov_src
          and "self.panel.pack(" not in ov_src)
    check("浮窗头部层级：英雄名 + 等级 + 右侧阶段 chip（分色标签）",
          "self.lbl_level" in ov_src and "self.lbl_stage" in ov_src
          and 'text="待机中…"' in ov_src)
    check("浮窗合规红线：默认仍设分层+穿透+不抢焦点；plain 出图模式默认关闭",
          "CLICK_THROUGH_MASK" in ov_src
          and "self._apply_click_through()" in ov_src
          and "plain: bool = False" in ov_src
          and "if not self.plain:" in ov_src)


# ── 17. P3 杂项：启动延迟刷新可取消 + 起飞提示计数可见（20261013） ──

def test_misc_p3_refresh_and_kda():
    """P3 杂项回归（20261013）。

    ① 启动延迟自动刷新：启动满 60s 才后台抓 OP.GG（避开启动瞬间抢占）；
       挂起中的抓取在应用退出 / 手动按钮入口被取消，重复 schedule 不
       叠加（防到点抓两遍写坏 data/）；手动按钮行为不变。
    ② 起飞提示计数：enemy_kda 触发每局限 KDA_ALERT_LIMIT 次的已用/上限
       暴露 ui_state，主窗口 AI 仪表区展示"起飞提示 n/2"（换局归零）。
    """
    print("\n[17] P3 杂项（启动延迟刷新 + 起飞提示计数）")
    import app as _app  # 模块级无副作用（不建窗），仅引入 DelayedAutoRefresh
    root = Path(__file__).resolve().parent.parent
    app_src = (root / "app.py").read_text(encoding="utf-8")

    # ① 行为：到点执行且仅一次
    fired = []
    r1 = _app.DelayedAutoRefresh(0.05)
    check("延迟刷新：schedule 挂起成功", r1.schedule(lambda: fired.append(1)) is True
          and r1.pending)
    deadline = time.time() + 2.0
    while not fired and time.time() < deadline:
        time.sleep(0.01)
    check("延迟刷新：到点执行且仅一次", len(fired) == 1 and not r1.pending,
          f"fired={len(fired)} pending={r1.pending}")

    # ① 行为：挂起中取消 → 不执行（应用退出/手动入口取消挂起的语义）
    fired2 = []
    r2 = _app.DelayedAutoRefresh(0.3)
    r2.schedule(lambda: fired2.append(1))
    r2.cancel()
    time.sleep(0.5)
    check("延迟刷新：挂起中取消后不执行", fired2 == [] and not r2.pending,
          f"fired={fired2}")

    # ① 行为：已挂起时重复 schedule 被拒（不会到点抓两遍）
    fired3 = []
    r3 = _app.DelayedAutoRefresh(0.2)
    dup = r3.schedule(lambda: fired3.append("a"))
    refired = r3.schedule(lambda: fired3.append("b"))
    r3.cancel()
    time.sleep(0.4)
    check("延迟刷新：重复 schedule 被拒 + cancel 幂等不炸",
          dup is True and refired is False and fired3 == []
          and r3.cancel() is None,
          f"dup={dup} refired={refired} fired={fired3}")

    # ① 接线：main 调度 + 退出 finally 取消 + 手动入口取消挂起
    check("延迟刷新接线：main 调度 + 退出路径取消",
          "auto_refresh.schedule(" in app_src
          and "root.mainloop()" in app_src)
    teardown = app_src[app_src.index("root.mainloop()"):]
    check("延迟刷新接线：退出 finally 取消挂起刷新",
          "auto_refresh.cancel()" in teardown)
    seg = app_src[app_src.index("def _start_data_refresh")
                  :app_src.index("def _auto_refresh_fire")]
    check("延迟刷新接线：手动按钮入口取消挂起自动抓取",
          "auto_refresh.cancel()" in seg and "_run_data_refresh(on_done)" in seg)
    body = app_src[app_src.index("def _run_data_refresh")
                   :app_src.index("def _start_data_refresh")]
    check("手动按钮行为不变（任务体仍跑 OP.GG 重抓 + 知识派生）",
          "fetch_opgg_builds" in body and "gen_champ_profile" in body
          and '"--all"' in body)
    check("自动路径与手动按钮同源同参（共用 _run_data_refresh）",
          "_run_data_refresh(None)" in app_src)

    # ② 起飞提示计数：触发→计数进 ui_state→到上限不再发→换局归零
    from hexa.core import game_state as _gs
    check("起飞提示上限常量锚定 2", _gs.KDA_ALERT_LIMIT == 2)
    sess = GameSession(kb, rules)
    # on_snapshot 有 stage 门（idle 直接丢弃），先推进到对局中
    sess.on_champ_select({"my_hero": "暗裔剑魔", "ally": [], "enemy": [],
                          "source": "smoke"})
    sess.on_in_progress()
    sess.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["多兰之刃"],
                               enemy_kda=(6, 0, 4)))
    st = sess.ui_state()
    check("起飞提示计数：首触发 1/2", st["kda_alerts_used"] == 1
          and st["kda_alerts_limit"] == 2,
          f"{st['kda_alerts_used']}/{st['kda_alerts_limit']}")
    sess.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["多兰之刃"],
                               enemy_kda=(6, 0, 4)))
    st = sess.ui_state()
    check("起飞提示计数：二触发 2/2", st["kda_alerts_used"] == 2,
          st["kda_alerts_used"])
    n_takeoff = sum(1 for _, _, txt in sess.history_flat() if "起飞" in txt)
    sess.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["多兰之刃"],
                               enemy_kda=(6, 0, 4)))
    st = sess.ui_state()
    check("起飞提示计数：到上限不再发（仍 2/2）",
          st["kda_alerts_used"] == 2
          and sum(1 for _, _, txt in sess.history_flat()
                  if "起飞" in txt) == n_takeoff,
          f"used={st['kda_alerts_used']} history={n_takeoff}")
    sess.reset()
    check("起飞提示计数：换局 reset 归零",
          sess.ui_state()["kda_alerts_used"] == 0)

    # ② 接线：ui_state 暴露字段 + 主窗口 AI 仪表区渲染
    gs_src = (root / "hexa" / "core" / "game_state.py").read_text(encoding="utf-8")
    check("起飞提示计数：ui_state 暴露 used/limit 字段",
          '"kda_alerts_used"' in gs_src and '"kda_alerts_limit"' in gs_src
          and "KDA_ALERT_LIMIT" in gs_src)
    mw_src = (root / "hexa" / "ui" / "main_window.py").read_text(encoding="utf-8")
    check("起飞提示计数：AI 仪表区渲染接线（起飞提示 n/N）",
          "kda_alerts_used" in mw_src and "kda_alerts_limit" in mw_src
          and "起飞提示" in mw_src)


def test_stability_batch():
    """稳定性批修回归（20261013 全项目盘点案）。样板是 is_elevated 的
    wt NameError：探针函数引用未定义名，NameError 被外层 except 吞成
    恒 False——旧断言 isinstance(bool) 测不出。本批对"恒返回默认值"类
    bug 一律补调用链/源级断言；同批含 C1 描述贯通 System2 与 C2 刷新
    数据按钮接线。"""
    print("\n[16] 稳定性批修（盘点 20261013）")
    import inspect
    import json as _json
    import threading as _threading

    root = Path(__file__).resolve().parent.parent

    def src_of(rel):
        return (root / rel).read_text(encoding="utf-8")

    # 1) is_elevated 未定义名（恒 False 回归：提权重启成功也报 WARN）
    from hexa.core import mouse_ledger
    fn_src = inspect.getsource(mouse_ledger.is_elevated)
    check("is_elevated 无未定义 wt 引用（恒 False 回归）",
          "wt." not in fn_src and "ctypes.wintypes." in fn_src)
    check("is_elevated 探针可用（返回布尔）",
          isinstance(mouse_ledger.is_elevated(), bool))

    # 2) LivePoller 单帧异常不杀轮询线程（脏数据 → 300s 误判终局回归）
    poller = LivePoller(kb, summoner_name_fn=lambda: "")
    poller.POLL_INTERVAL = 0.01
    hits = []

    def _boom_poll():
        hits.append(1)
        if len(hits) >= 3:
            poller._running = False
        raise RuntimeError("脏字段")

    poller._poll_once = _boom_poll
    poller._in_game.set()
    t = _threading.Thread(target=poller.run, daemon=True)
    t.start()
    t.join(timeout=10)
    check("Live 轮询单帧异常不杀线程（3 连炸后仍按需退出）",
          not t.is_alive() and len(hits) >= 3, f"hits={len(hits)}")

    # 3) overlay 刷新链防断（try/finally 续约，同主窗口 _poll_ui 口径）
    ov_src = src_of("hexa/ui/overlay.py")
    check("overlay _refresh 异常不冒出且 finally 续约",
          "def _refresh_once" in ov_src
          and "finally:\n            self.win.after(500, self._refresh)" in ov_src)

    # 4) settings 原子写 + 损坏备份（截断 → 配置蒸发回归）
    from hexa.config import DEFAULTS, Settings
    sdir = _SMOKE_BASE / "cfg_stability"
    sdir.mkdir(parents=True, exist_ok=True)
    sp = sdir / "settings.json"
    st = Settings(sp)
    st.set("ai", "enabled", True)
    check("settings 原子写（无 .tmp 残留）",
          sp.exists() and not sp.with_suffix(".json.tmp").exists())
    check("settings 写读一致",
          _json.loads(sp.read_text(encoding="utf-8"))["ai"]["enabled"] is True)
    sp.write_text("{broken", encoding="utf-8")
    st2 = Settings(sp)
    check("损坏 settings 备份为 .bak（配置可救）",
          sp.with_suffix(".json.bak").exists())
    check("损坏 settings 回退默认不崩",
          st2.get("ai", "enabled", default=False) is False)

    # 5) DEFAULTS 漂移键补齐（settings 全删重建后配置面不散落硬编码）
    check("DEFAULTS 补齐 ai.min_interval（成本守门 20s）",
          DEFAULTS["ai"].get("min_interval") == 20)
    check("DEFAULTS 补齐 fallback_model 两槽位",
          DEFAULTS["system1"].get("fallback_model") == ""
          and DEFAULTS["system2"].get("fallback_model") == "")
    check("DEFAULTS 补齐 diagnostics 开关",
          DEFAULTS["diagnostics"].get("elevate_auto") is True
          and DEFAULTS["diagnostics"].get("click_capture") is True)

    # 6) kb 损坏 JSON 不崩启动（champions/pinyin 降级为空）
    kdd = _SMOKE_BASE / "kb_corrupt_d"
    kdd.mkdir(parents=True, exist_ok=True)
    (kdd / "champions.json").write_text("{bad", encoding="utf-8")
    (kdd / "pinyin_map.json").write_text("[bad", encoding="utf-8")
    kb3 = KnowledgeBase(data_dir=kdd,
                        know_dir=_SMOKE_BASE / "kb_corrupt_k")
    check("kb 损坏 champions/pinyin 降级不崩启动",
          kb3.cn_to_en == {} and kb3.en_to_cn == {})
    kk3 = _SMOKE_BASE / "kb_corrupt_profile_k"
    kk3.mkdir(parents=True, exist_ok=True)
    (kk3 / "champ_damage_profile.json").write_text("{bad", encoding="utf-8")
    (kk3 / "augment_names.json").write_text("[bad", encoding="utf-8")
    kb4 = KnowledgeBase(data_dir=kdd, know_dir=kk3)
    check("kb 损坏画像/白名单 JSON 安全降级不崩启动",
          kb4.champ_profile == {} and kb4.augment_names == set())

    # 7) OCR 初始化失败可重试（原 available=False 永不恢复回归）
    from hexa.core.ocr_engine import OcrEngine
    oe = OcrEngine(kb)
    boom_n = []

    def _boom_ocr():
        boom_n.append(1)
        raise RuntimeError("init fake fail")

    oe._get_ocr = _boom_ocr
    probe = object()
    check("OCR 初始化失败首帧降级且不改 available",
          oe.recognize(probe) == [] and oe.available and oe._init_fail_ts > 0)
    oe.recognize(probe)
    check("OCR 退避期内不重复初始化", len(boom_n) == 1)
    oe._init_fail_ts -= OcrEngine.INIT_RETRY_INTERVAL + 1

    def _fake_ocr(img):
        result = [([[0, 0], [5, 0], [5, 5], [0, 5]], "测试文本", 0.9)]
        return result, None

    oe._get_ocr = lambda: _fake_ocr
    out = oe.recognize(probe)
    check("OCR 退避期满自动重试恢复", len(out) == 1 and out[0][0] == "测试文本"
          and len(boom_n) == 1)

    # 8) 钩子回调零 print（系统鼠标路径不碰控制台锁）
    ml_src = src_of("hexa/core/mouse_ledger.py")
    hp = ml_src[ml_src.index("def _hook_proc"):ml_src.index("def _run_hook")]
    check("钩子回调不再 print（留痕投队列由处理线程打）",
          "print(" not in hp and '("log",' in hp)
    check("处理线程识别 log 投递",
          'item[0] == "log"' in ml_src)

    # 9) lcu lockfile 句柄 with 关闭
    check("lcu lockfile 句柄 with 关闭",
          "with open(lockfile)" in src_of("hexa/core/lcu.py"))

    # 10) C1 卡面描述贯通 System2 候选名单（隔离目录防污染真实知识库）
    from hexa.ai import system2 as _s2
    kd2 = _SMOKE_BASE / "s2desc_d"
    kk2 = _SMOKE_BASE / "s2desc_k"
    kd2.mkdir(parents=True, exist_ok=True)
    kk2.mkdir(parents=True, exist_ok=True)
    shutil.copy(kb.data_dir / "hero_augments.csv", kd2 / "hero_augments.csv")
    kb2 = KnowledgeBase(data_dir=kd2, know_dir=kk2)
    hero_cn = next((h for h, m in kb2.hero_augments.items() if m), "")
    check("C1 前置：先验英雄可用", bool(hero_cn), hero_cn)
    a0 = kb2.top_augments(hero_cn, 1)[0]
    kb2.record_augment_desc(a0, "测试描述原文：技能花费返还加强效果")
    out_line = _s2._fmt_augments(kb2, hero_cn)
    check("C1 卡面描述进 System2 候选名单（原文: 前缀）",
          "原文:测试描述原文" in out_line, out_line[:80])
    # 同一海克斯可出现在多英雄先验里，按"条目段"断言：只有已录描述的
    # a0 条目带原文段，其余条目不带
    segs = out_line.split("；")
    check("C1 仅已录描述条目带原文段",
          all("原文:" in s for s in segs if s.startswith(a0 + "（"))
          and all("原文:" not in s for s in segs if not s.startswith(a0 + "（")),
          out_line[:100])

    # 11) C2 刷新数据按钮接线（主窗口按钮 + app 后台脚本链）
    mw_src = src_of("hexa/ui/main_window.py")
    app_src = src_of("app.py")
    check("C2 刷新数据按钮接线",
          "on_refresh_data" in mw_src and "刷新数据" in mw_src
          and "_on_refresh_data" in mw_src
          and "_start_data_refresh" in app_src
          and "fetch_opgg_builds" in app_src
          and "gen_champ_profile" in app_src)


# ── 18. 升级型海克斯局内联动（升级联动案 20261013） ──────────────

def test_upgrade_augment_link():
    """升级型海克斯（『升级：X』强化基础海克斯效果）此前选中后零联动：
    建议不刷新、军师不出声。本组断言：①KB 升级型判定（is_upgrade
    字段 + 前缀双保险）；②升级型记账成功 → 恰好一次事件式建议刷新
    （同 _suggest_next_items(reason="event")，引擎侧不受 periodic 20s
    min_interval 守门）+ 军师纯事实提示（不带出装结论，走 _push_coach
    去重/冷却）；③同轮防重复触发 / 撤销后台账与状态一致 / 出门装在屏
    不覆盖（KIND_CTX 口径）/ AI 模式 System1 真被派发且回写；④已选
    海克斯描述进 System1 prompt（升级：无尽之刃案 20261014，OCR 原文
    数据直出，先出哪件归模型判断）。"""
    print("\n[17] 升级型海克斯局内联动（升级联动案）")
    import json as _json

    # ① KB 判定：标签库字段全命中 + 前缀双保险（标签库滞后不漏判）
    ups = [n for n, v in kb.augment_tags.items() if v.get("is_upgrade")]
    check("升级型判定：is_upgrade 字段全命中",
          len(ups) >= 10 and all(kb.augment_is_upgrade(n) for n in ups),
          str(ups[:3]))
    check("升级型判定：『升级：』前缀双保险（库外名）",
          kb.augment_is_upgrade("升级：标签库滞后的新海克斯") is True)
    check("升级型判定：非升级型/库外名/空名判否",
          kb.augment_is_upgrade(REAL_AUG) is False
          and kb.augment_is_upgrade("不存在的海克斯") is False
          and kb.augment_is_upgrade("") is False)

    def tl_count(s, event):
        return sum(1 for e in s.timeline if e[1] == event)

    upgrade_name = "升级：中娅"
    hero = "暗裔剑魔"
    base_aug = next(n for n in sorted(kb.augment_names)
                    if not kb.augment_is_upgrade(n))
    non_up = next(n for n in sorted(kb.augment_names)
                  if n not in (base_aug, upgrade_name)
                  and not kb.augment_is_upgrade(n))

    # ② 规则模式主链：升级型记账 → 恰好一次事件式刷新 + 军师纯事实
    # （本组规则场景全程零异常即"纯规则模式零异常"断言本身）
    s = GameSession(kb, rules)
    check("纯规则模式", s.engine.mode == "rule")
    s.on_game_start({"ally": [hero], "enemy": ["黑暗之女"],
                     "my_hero": hero, "source": "test"})
    s.on_in_progress()
    s.record_augment(base_aug, tier="棱彩")
    s.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["多兰之刃"]))
    check("主线模式就位", s.opening_state == "bypassed"
          and s.suggestion.kind == "next_items")
    check("升级型记账成功",
          s.record_augment(upgrade_name, card_idx=2, round_id=20) is True)
    check("升级型记账触发恰好一次事件刷新",
          tl_count(s, "upgrade_refresh") == 1
          and tl_count(s, "upgrade_refresh_skip") == 0,
          str([e[2] for e in s.timeline if e[1].startswith("upgrade")]))
    check("刷新后建议即时重算为出装主线",
          s.suggestion.kind == "next_items", s.suggestion.kind)
    coach = {c["key"]: c["text"] for c in s.coach_notes}
    check("军师纯事实提示（不带出装结论，走 _push_coach）",
          coach.get(f"upgrade:{upgrade_name}")
          == f"已选升级型海克斯 {upgrade_name}：基础效果强化", str(coach))

    # 非升级型记账：零触发
    n_ref = tl_count(s, "upgrade_refresh")
    check("非升级型记账成功但不触发",
          s.record_augment(non_up, round_id=21) is True
          and tl_count(s, "upgrade_refresh") == n_ref)

    # 撤销 → 台账与状态一致（幂等撤/首海克斯回退/建议仍在）
    check("撤销后台账与状态一致",
          s.revoke_augment(upgrade_name) is True
          and all(a["name"] != upgrade_name for a in s.augments)
          and s.first_augment == base_aug
          and s.suggestion is not None
          and s.revoke_augment(upgrade_name) is False)
    check("同轮重记不重复触发",
          s.record_augment(upgrade_name, round_id=20) is True
          and tl_count(s, "upgrade_refresh") == n_ref)
    check("换轮重记照常触发一次",
          s.revoke_augment(upgrade_name) is True
          and s.record_augment(upgrade_name, round_id=23) is True
          and tl_count(s, "upgrade_refresh") == n_ref + 1)

    # ③ 首海克斯即升级型且未购装备：出门装建议在屏不覆盖
    # （KIND_CTX 口径：opening 本就结合首海克斯生成，刷新只会打乱流程）
    s2 = GameSession(kb, rules)
    s2.on_game_start({"ally": [hero], "enemy": ["黑暗之女"],
                      "my_hero": hero, "source": "test"})
    s2.on_in_progress()
    check("首海克斯即升级型：出门装在屏、跳过刷新",
          s2.record_augment(upgrade_name, tier="棱彩") is True
          and s2.suggestion.kind == "opening"
          and tl_count(s2, "upgrade_refresh") == 0
          and tl_count(s2, "upgrade_refresh_skip") == 1,
          s2.suggestion.kind)
    check("升级型首海克斯仍推军师事实",
          any(c["key"] == f"upgrade:{upgrade_name}" for c in s2.coach_notes))
    s2.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["多兰之刃"]))
    check("出门装期购物后周期刷新照常接管（无升级刷新残留）",
          s2.opening_state == "bypassed"
          and s2.suggestion.kind == "next_items"
          and tl_count(s2, "upgrade_refresh") == 0)

    # ④ AI 模式：升级记账派发 System1 精修——先证 min_interval 对 periodic
    # 类确实拦得住（对照），再证升级记账的 event 类派发照样放行；结果按
    # serial 覆盖回写（防旧覆新机制不被新路径绕过）。
    # 注：_last_refine 初始 0 使本局首个 periodic 必然放行（time.time()-0
    # ≥ min_iv），第二次起才被拦——正好构成"守门对 periodic 有效、对
    # event 无效"的对照组。
    def ctx_json():
        pool = kb.core_item_pool(hero) or ["长剑"]
        return _json.dumps({
            "augment_affinity": [{"name": n, "bias": "ad", "note": "t"}
                                 for n in kb.top_augments(hero, 8)],
            "opening_items": [{"combo": pool[:1], "when": "标准"},
                              {"combo": ["多兰之刃"], "when": "进攻"},
                              {"combo": ["红水晶"], "when": "防守"}],
            "builds": [{"name": "爆杀流", "path": "ad", "items": pool[:3],
                        "note": "主线"}],
            "skill_order": "主Q副E",
            "component_rules": [],
            "augment_item_links": []})

    eng_ai, fc1, _fc2 = build_ai_engine(
        script_s2=[ctx_json()],
        # 三段按序弹出：①首海克斯出门装精修 ②首快照 periodic 下一件精修
        #（picks 首位=焚天，与升级段区分开）③升级记账后事件式下一件精修
        script_s1=[_json.dumps({"picks": [
                        {"name": "红水晶", "reason": "出门防守"}]}),
                   _json.dumps({"picks": [
                       {"name": "焚天", "reason": "periodic 版本答案"}]}),
                   _json.dumps({"picks": [
                       {"name": "星蚀",
                        "reason": "升级型海克斯强化攻击特效，优先成型"},
                       {"name": "焚天", "reason": "次选"}]})],
        min_interval=9999.0)
    s3 = GameSession(kb, rules, settings=FakeSettings(min_interval=9999.0),
                     engine=eng_ai)
    s3.on_game_start({"ally": [hero], "enemy": ["黑暗之女"],
                      "my_hero": hero, "source": "test"})
    s3.on_in_progress()
    deadline = time.time() + 6
    while time.time() < deadline and eng_ai.cache.get() is None:
        time.sleep(0.02)
    check("AI ctx 就绪", eng_ai.cache.get() is not None
          and not eng_ai.cache.pending)
    s3.record_augment(base_aug, tier="棱彩")        # 出门装精修派发（段①）
    s3.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["多兰之刃"],
                             my_gold=4000))          # 首个 periodic 派发（段②）
    deadline = time.time() + 6
    while time.time() < deadline and eng_ai._last_refine["next_items"] == 0:
        time.sleep(0.02)   # 等 refine 时间戳异步落位（落位后拦截窗口才生效）
    n_calls0 = len(fc1.calls)
    s3.on_snapshot(make_snap(my_hero_en="Aatrox", my_items=["多兰之刃"],
                             my_gold=4250))          # 金币跨档：periodic 再试
    check("periodic 类被 min_interval 拦下（对照组：守门有效）",
          len(fc1.calls) == n_calls0,
          f"{len(fc1.calls)} vs 基线 {n_calls0}")
    check("升级型记账触发事件式刷新（AI 模式）",
          s3.record_augment(upgrade_name, round_id=30) is True
          and tl_count(s3, "upgrade_refresh") == 1)
    target_serial = s3.suggestion.serial   # 升级刷新 synchronous 落位的 serial
    deadline = time.time() + 6
    while time.time() < deadline and not (
            s3.suggestion.serial == target_serial
            and s3.suggestion.source == "ai"):
        time.sleep(0.02)
    check("System1 恰好多派发一次（event 类绕开 min_interval 锁）",
          len(fc1.calls) == n_calls0 + 1,
          f"{len(fc1.calls)} vs 基线 {n_calls0}")
    check("AI 精修按 serial 覆盖回写（防旧覆新不被新路径绕过）",
          s3.suggestion.serial == target_serial
          and s3.suggestion.source == "ai"
          and s3.suggestion.kind == "next_items"
          and s3.suggestion.candidates[0].name == "星蚀",
          f"serial={s3.suggestion.serial}/{target_serial} "
          f"source={s3.suggestion.source} "
          f"cands={[c.name for c in s3.suggestion.candidates]}")

    # ⑤ 已选海克斯描述进 System1 prompt（升级：无尽之刃案 20261014）：
    # 真机实锤——台账记了升级：无尽之刃（收益以持有无尽为前提），System1
    # 只见名字不见效果，精修军师仍说"先收集者成装"。描述是描述自举库
    # （20261013）的 OCR 原文，数据直出喂给模型，先出哪件归模型判断。
    from hexa.ai import engine as _eng
    from hexa.ai import system1 as _s1x
    check("快照带描述段（共识优先/官方回退直出）",
          "已选海克斯描述（卡面 OCR 共识优先，无则官方描述）" in _s1x._fmt_snapshot(
              ["多兰之刃"], 500, "ad", "物伤×3", [upgrade_name], enemy=[],
              augment_descs={upgrade_name: "持有无尽之刃时，暴击造成随机"
                             "额外暴击伤害"})
          and "随机额外暴击伤害" in _s1x._fmt_snapshot(
              ["多兰之刃"], 500, "ad", "物伤×3", [upgrade_name], enemy=[],
              augment_descs={upgrade_name: "持有无尽之刃时，暴击造成随机"
                             "额外暴击伤害"}))
    check("无描述/描述名与台账不符不出现描述段",
          "已选海克斯描述" not in _s1x._fmt_snapshot(
              ["多兰之刃"], 500, "ad", "物伤×3", [upgrade_name], enemy=[])
          and "已选海克斯描述" not in _s1x._fmt_snapshot(
              ["多兰之刃"], 500, "ad", "物伤×3", [upgrade_name], enemy=[],
              augment_descs={base_aug: "名不在台账的描述不入快照"}))
    # 真实描述库随对局自增长（真名可能已录描述），kb 相关断言一律换上
    # 受控字典再跑，保证封闭性
    _saved_descs = dict(kb.augment_descs)
    kb.augment_descs.clear()
    try:
        check("引擎侧取描述：未收录返回 None（不编造）",
              _eng._augment_descs(kb, [upgrade_name, base_aug]) is None)
        kb.augment_descs[upgrade_name] = \
            "持有中娅沙漏时，金身效果翻倍（测试原文）"
        check("引擎侧取描述：命中返回 {名: 原文}",
              _eng._augment_descs(kb, [upgrade_name, base_aug])
              == {upgrade_name: "持有中娅沙漏时，金身效果翻倍（测试原文）"})
        eng5, fc5, _fc5b = build_ai_engine(
            script_s2=[ctx_json()],
            # 三段按序弹出：①首海克斯出门装精修 ②首快照 periodic 下一件
            # 精修 ③升级记账后事件式下一件精修（描述随本次进 prompt）
            script_s1=[_json.dumps({"picks": [
                            {"name": "红水晶", "reason": "出门防守"}]}),
                       _json.dumps({"picks": [
                           {"name": "焚天", "reason": "periodic 版本答案"}]}),
                       _json.dumps({"picks": [
                           {"name": "中娅沙漏", "reason": "升级目标先出"}]})],
            min_interval=9999.0)
        s5 = GameSession(kb, rules,
                         settings=FakeSettings(min_interval=9999.0),
                         engine=eng5)
        s5.on_game_start({"ally": [hero], "enemy": ["黑暗之女"],
                          "my_hero": hero, "source": "test"})
        s5.on_in_progress()
        deadline = time.time() + 6
        while time.time() < deadline and eng5.cache.get() is None:
            time.sleep(0.02)
        s5.record_augment(base_aug, tier="棱彩")
        s5.on_snapshot(make_snap(my_hero_en="Aatrox",
                                 my_items=["多兰之刃"], my_gold=4000))
        deadline = time.time() + 6
        while time.time() < deadline and len(fc5.calls) < 2:
            time.sleep(0.02)   # 等出门装+periodic 两次调用落位
        check("无升级海克斯时快照不带描述段",
              len(fc5.calls) >= 2
              and all("已选海克斯描述" not in c
                      for c in fc5.calls[:2]),
              str(len(fc5.calls)))
        check("升级型记账照常触发事件刷新",
              s5.record_augment(upgrade_name, round_id=40) is True
              and tl_count(s5, "upgrade_refresh") == 1)
        deadline = time.time() + 6
        while time.time() < deadline and len(fc5.calls) < 3:
            time.sleep(0.02)   # 等升级后事件精修进 FakeClient
        check("升级海克斯入账后快照带描述原文",
              len(fc5.calls) >= 3
              and "已选海克斯描述（卡面 OCR 共识优先，无则官方描述）" in fc5.calls[2]
              and "金身效果翻倍（测试原文）" in fc5.calls[2],
              fc5.calls[2][-120:] if len(fc5.calls) >= 3 else "缺第三次调用")
    finally:
        kb.augment_descs.clear()
        kb.augment_descs.update(_saved_descs)


def test_prompt_copy():
    """提示语优化（20261013 开局定调案）三件套：

    ① 识别等待态操作指引——OCR 未识别成功/疑似误记时，浮窗直接给出
       纠错入口（主窗口台账 / F9 撤销最近一条），玩家不再对着
       "识别中…"干等无处下手；文案单源 theme.py（契约断言在
       test_ui_design_system 6b，这里断组合正文）。
    ② 规则评级理由带先验依据——kb.augment_prior_rank 的 (档位, 档内
       位次) 统计直出（"先验黄金位第2"），不是新语义表；榜外 C 档
       无据不编。
    ③ ChampionContext.briefing 开局定调（<=40 字）——System2 prompt
       要求生成、校验超长截断；降级 rule_context 用威胁画像/阵容缺口
       组事实句；KIND_CTX 就绪推军师（同 key 去重，overlay 经
       coach_latest 常驻展示）；System1 prompt 消费。
    """
    print("\n[18] 提示语优化（失败指引/先验依据/开局定调）")
    import json as _json
    from hexa.ai import system1 as _s1
    from hexa.ai import system2 as _s2
    from hexa.core.rules_engine import Candidate as _Cand
    hero = "暗裔剑魔"

    # ---- ① 识别等待态正文 = 状态行 + 操作指引 ----
    from hexa.ui import overlay as _ov
    from hexa.ui import theme as _theme
    check("识别等待态正文拼接指引（状态行；台账/F9 指引）",
          _ov.DETECT_BODY == _theme.DETECT_TEXT + "；" + _theme.UNRECOGNIZED_HINT
          and "F9" in _ov.DETECT_BODY and "台账" in _ov.DETECT_BODY,
          _ov.DETECT_BODY)

    # ---- ② 评级理由带先验依据（kb 统计直出，非语义表） ----
    top3 = kb.top_augments(hero, 3)
    ranks = rules.rank_augments(hero, top3)
    ok_prior = True
    for r in ranks:
        prior = kb.augment_prior_rank(hero, r["name"])
        if prior is None or f"先验{prior[0]}位第{prior[1]}" not in r["reason"]:
            ok_prior = False
    check("评级理由含先验依据（先验X位第N，与库逐条同源）",
          ranks and ok_prior, str(ranks))
    t0 = kb.augment_prior_rank(hero, top3[0])
    check("kb 先验位次查询与 CSV 同源（tier+档内位次）",
          t0 == (kb.hero_augments[hero][top3[0]]["tier"],
                 kb.hero_augments[hero][top3[0]]["t_rank"])
          and kb.augment_prior_rank(hero, "不存在的海克斯名") is None,
          str(t0))
    offmeta = sorted(kb.augment_names - set(kb.top_augments(hero, 40)))[0]
    r_c = rules.rank_augments(hero, [offmeta])[0]
    check("榜外 C 档不带先验位次文案（无据不编，「先验榜外」字样不受影响）",
          r_c["grade"] == "C" and "位第" not in r_c["reason"], str(r_c))

    # ---- ③ briefing：校验截断 / 降级事实句 / KIND_CTX 推送去重 ----
    base_ctx = {
        "briefing": "敌方坦克偏多，优先破甲开局",
        "augment_affinity": [{"name": n, "bias": "ad", "note": "t"}
                             for n in kb.top_augments(hero, 8)],
        "opening_items": [{"combo": ["长剑"], "when": "标准"},
                          {"combo": ["多兰之刃"], "when": "进攻"}],
        "builds": [{"name": "爆杀流", "path": "ad",
                    "items": ["焚天", "星蚀", "死亡之舞"], "note": "主线"}],
        "skill_order": "主Q副E", "augment_item_links": []}
    cleaned = _s2.validate_and_clean(_json.loads(_json.dumps(base_ctx)),
                                     kb, hero)
    check("briefing 校验保留", cleaned["briefing"] == "敌方坦克偏多，优先破甲开局",
          str(cleaned.get("briefing")))
    cleaned_long = _s2.validate_and_clean(
        {**base_ctx, "briefing": "超" * 60}, kb, hero)
    check("briefing 超长截断 40 字", len(cleaned_long["briefing"]) == 40,
          str(len(cleaned_long["briefing"])))
    no_brief = {k: v for k, v in base_ctx.items() if k != "briefing"}
    check("briefing 缺失不炸校验（空串容忍）",
          _s2.validate_and_clean(no_brief, kb, hero)["briefing"] == "")

    # 降级 rule_context：威胁画像 / 阵容缺口两条现成事实句（数据直出）
    ally5 = [hero, "九尾妖狐", "皎月女神", "盲僧", "众星之子"]
    enemy5 = ["深海泰坦", "雷霆咆哮", "牛头酋长", "蒸汽机器人", "众星之子"]
    rc = _s2.rule_context(kb, hero, rules, ally=ally5, enemy=enemy5)
    expect_bits = []
    ts = rules.threat_profile(enemy5).summary()
    if ts and ts != "暂无数据":
        expect_bits.append("敌方" + ts)
    gs = rules.ally_gap(ally5, hero).summary()
    if gs and gs != "暂无数据":
        expect_bits.append("我方" + gs)
    check("降级 briefing 与规则层事实逐字同源（<=40 字）",
          rc["briefing"] == "；".join(expect_bits)[:40]
          and 0 < len(rc["briefing"]) <= 40, rc["briefing"])
    check("降级无名单不出声（空串不编造）",
          _s2.rule_context(kb, hero)["briefing"] == "")

    class _Boom2:
        """恒返回坏 JSON：打穿 generate() 两连败 → 降级路径"""

        configured = True
        usage = UsageStats()

        def __init__(self):
            self.calls = []

        def chat(self, system, user, max_tokens=None, json_mode=True,
                 purpose=""):
            self.calls.append(user)
            return "not a json", {}

    boom = _Boom2()
    ctx_dg = _s2.generate(kb, rules, boom, hero, ally5, enemy5)
    check("System2 降级路径 briefing 兜底（事实句非空）",
          ctx_dg.source == "rule" and ctx_dg.briefing
          and len(ctx_dg.briefing) <= 40,
          f"{ctx_dg.source} {ctx_dg.briefing!r}")

    # KIND_CTX 就绪 → 军师推送（引擎 payload 携带 → 会话推送 → ui_state）
    eng = build_ai_engine(script_s2=[_json.dumps(base_ctx)])[0]
    session = GameSession(kb, rules)
    session.engine = eng
    eng.bind(session._on_engine_result)
    session.on_game_start({"ally": [hero, "九尾妖狐"],
                           "enemy": ["黑暗之女"],
                           "my_hero": hero, "source": "test"})
    # 等待条件必须是断言对象本身（ctx_briefing 军师入列），不能是
    # eng.cache.get()——cache.set 与 KIND_CTX 回调是 gen 线程里相邻
    # 两步，等前者断言后者是竞态（20261015 冒烟复现：主线程 20ms 轮询
    # 恰落在两步之间时，coach_notes 尚空，三连误报）
    deadline = time.time() + 6
    while time.time() < deadline and not any(
            c["key"] == "ctx_briefing" for c in session.coach_notes):
        time.sleep(0.02)
    check("KIND_CTX 就绪推开局定调进军师（key=ctx_briefing）",
          session.coach_notes
          and session.coach_notes[-1]["key"] == "ctx_briefing"
          and session.coach_notes[-1]["text"] == "敌方坦克偏多，优先破甲开局",
          str([(c["key"], c["text"]) for c in session.coach_notes]))
    check("overlay 消费链贯通（coach_latest=briefing）",
          session.ui_state()["coach_latest"] == "敌方坦克偏多，优先破甲开局")
    n_brief = len(session.coach_notes)
    session._on_engine_result(KIND_CTX,
                              {"source": "ai",
                               "briefing": "敌方坦克偏多，优先破甲开局"}, 0)
    session._on_engine_result(KIND_CTX, {"source": "error"}, 0)
    check("开局定调推送同 key 去重 + 空 briefing 不推",
          len(session.coach_notes) == n_brief)

    # System1 prompt 消费（随 ctx 免费进 prompt，零新增调用）
    ctx_b = _s2.ChampionContext(_s2.validate_and_clean(
        _json.loads(_json.dumps(base_ctx)), kb, hero), hero)

    class _Cap:
        configured = True
        usage = UsageStats()

        def __init__(self):
            self.user = ""

        def chat(self, system, user, max_tokens=None, json_mode=True,
                 purpose=""):
            self.user = user
            return _json.dumps({"picks": []}), {}

    cap = _Cap()
    _s1.suggest_next(cap, ctx_b, ["长剑"], 900, "ad", "威胁", [],
                     [_Cand("焚天", "r", price=3300)])
    check("System1 下一件 prompt 带本局定调",
          "《本局定调》敌方坦克偏多" in cap.user, cap.user[:120])
    cap2 = _Cap()
    _s1.rank_augments(cap2, ctx_b, hero, top3, [], [], "威胁",
                      rules.rank_augments(hero, top3))
    check("System1 评级 prompt 带本局定调",
          "《本局定调》" in cap2.user, cap2.user[:120])
    check("_briefing_line 空上下文安全（无 briefing 不占位）",
          _s1._briefing_line(None) == ""
          and _s1._briefing_line(_s2.ChampionContext(no_brief, hero)) == "")


def test_review_panel():
    """上局回顾面板（20261013 回顾面板案）：复盘 JSON 局终落盘早已存在
    （game_state._write_review_log → log/games/*.json）但玩家看不到——
    主窗口增『上局回顾』区只读渲染最近一份。断言数据准备纯函数
    （hexa.ui.review.format_review）对完整/缺字段/类型异常样例不炸且
    字段映射正确；latest_review_path 按 mtime 选最新（空/缺目录 None）；
    load_review 坏 JSON/顶层非 dict 安全 None；真局落盘读回渲染行吻合
    （落盘格式零改动的兼容证明）；主窗口走 theme card_frame 体系 +
    strip_emoji 渲染边界 + 限频/缓存接线（源级断言，无 Tk 窗口）。"""
    import os as _os
    import json as _json
    from hexa.ui.review import format_review, latest_review_path, load_review

    print("\n[19] 上局回顾面板（复盘 JSON 只读渲染）")

    # 1) 完整样例：字段映射正确（含台账空名/非 dict 条目剔除）
    full = {
        "hero": "寒冰",
        "started_at": "2026-10-13 21:07:00",
        "duration_s": 1404.0,
        "ally": ["寒冰", "黑暗之女"], "enemy": ["盲僧"],
        "augments": [{"name": "心之刚", "tier": "S", "ts": 1.0},
                     {"name": "冲击波", "tier": "A", "ts": 2.0},
                     {"name": "", "tier": "B", "ts": 3.0},
                     "垃圾条目"],
        "final_items": ["暴风之剑", "无尽之刃", "幻影之舞"],
        "current_path": "ad",
        "suggestions": [{"ts": 10.0, "kind": "opening",
                         "text": "① 出门装三选\n② 备选"},
                        {"ts": 99.0, "kind": "next_items",
                         "text": "① 无尽之刃"}],
    }
    lines = format_review(full)
    check("完整样例：头行 英雄·时刻·时长 映射",
          len(lines) == 5 and "寒冰" in lines[0]
          and "2026-10-13 21:07:00" in lines[0]
          and "23.4 分钟" in lines[0], str(lines))
    check("完整样例：海克斯台账行 序号+档位，空名/垃圾条目剔除",
          "1. S 心之刚" in lines[1] and "2. A 冲击波" in lines[1]
          and "垃圾" not in lines[1] and "B" not in lines[1], lines[1])
    check("完整样例：建议次数=列表长度，最近一条取首行",
          lines[2] == "建议 2 次（最近: ① 无尽之刃）", lines[2])
    check("完整样例：终局出装顿号连接",
          lines[3] == "终局出装: 暴风之剑、无尽之刃、幻影之舞", lines[3])
    check("完整样例：主线(终局) 原值直出", lines[4] == "主线(终局): ad",
          lines[4])

    # 2) 缺字段/空 dict/类型异常样例：不炸且占位
    ls = format_review({"hero": "寒冰"})
    check("缺字段样例：占位不炸（时长/台账/建议/出装/主线全占位）",
          len(ls) == 5 and "寒冰" in ls[0] and "-" in ls[0]
          and ls[1] == "海克斯台账: -" and ls[2] == "建议 0 次"
          and ls[3] == "终局出装: -" and ls[4] == "主线(终局): -", str(ls))
    ls = format_review({})
    check("空 dict 样例：全占位（英雄回落 -）",
          len(ls) == 5 and ls[0].startswith("- ") and ls[1] == "海克斯台账: -",
          str(ls))
    try:
        ls = format_review({"augments": "oops", "suggestions": None,
                            "final_items": 42, "current_path": ["x"],
                            "duration_s": "abc", "started_at": 7,
                            "hero": 3})
        check("类型异常样例：不炸且按占位处理",
              len(ls) == 5 and ls[0].startswith("- ")
              and ls[2] == "建议 0 次" and ls[3] == "终局出装: -"
              and ls[4] == "主线(终局): -", str(ls))
    except Exception as e:  # noqa: BLE001
        check("类型异常样例：不炸且按占位处理", False, repr(e))

    # 3) latest_review_path：mtime 最新（非文件名字典序）；空/缺目录 None
    rdir = _SMOKE_BASE / "review_panel"
    gdir = rdir / "log" / "games"
    gdir.mkdir(parents=True, exist_ok=True)
    check("无复盘文件 → None", latest_review_path(rdir) is None)
    old = gdir / "20260101_080000_寒冰.json"
    new = gdir / "20260102_090000_安妮.json"
    old.write_text("{}", encoding="utf-8")
    new.write_text("{}", encoding="utf-8")
    _os.utime(old, (1000, 1000))
    _os.utime(new, (2000, 2000))
    check("最近一份按 mtime 选取（文件名更旧但写得更晚者胜）",
          latest_review_path(rdir) == new,
          str(latest_review_path(rdir)))
    _os.utime(old, (3000, 3000))
    check("mtime 翻转后选取跟随", latest_review_path(rdir) == old)
    check("目录不存在 → None", latest_review_path(
        _SMOKE_BASE / "review_no_such_dir") is None)

    # 4) load_review：坏 JSON/顶层非 dict/缺文件 一律 None，不抛
    bad = gdir / "bad.json"
    bad.write_text("{broken", encoding="utf-8")
    check("load_review 坏 JSON → None", load_review(bad) is None)
    arr = gdir / "arr.json"
    arr.write_text("[1,2]", encoding="utf-8")
    check("load_review 顶层非 dict → None", load_review(arr) is None)
    check("load_review 缺文件 → None",
          load_review(gdir / "nope.json") is None)

    # 5) 真写一局读回（GameSession flush 链不因本功能改动 → 落盘格式
    #    零改动的兼容证明：写出的文件 format_review 直接可渲染）
    s = GameSession(kb, rules)
    s._game_t0 = time.time() - 60
    s.stage = "in_game"
    s.my_hero = "寒冰"
    s.augments.append({"name": "心之刚", "tier": "S", "ts": time.time()})
    # N2 复盘分层案：history 按 kind 分桶，opening 属决策桶（全量保留）
    s.history["decision"].append(
        (time.time(), "opening", "① 出门装 A\n② 出门装 B"))
    s.log_click({"x": 1, "y": 2, "card": 0, "branch": "direct",
                 "result": "recorded", "name": "心之刚"})
    games_dir = _SMOKE_BASE / "log" / "games"
    n_before = len(list(games_dir.glob("*.json"))) if games_dir.exists() else 0
    s.flush_pending_review()
    games = list(games_dir.glob("*.json"))
    check("真局落盘 +1（flush 兜底链行为不变）",
          len(games) == n_before + 1, f"{n_before} -> {len(games)}")
    doc = load_review(max(games, key=lambda p: p.stat().st_mtime))
    ls = format_review(doc) if doc is not None else None
    check("真局复盘读回渲染：英雄/台账/建议与 _write_review_log 字段吻合",
          ls is not None and "寒冰" in ls[0] and "S 心之刚" in ls[1]
          and ls[2].startswith("建议 1 次")
          and _json.dumps(doc.get("clicks", []), ensure_ascii=False)
          .count("recorded") == 1, str(ls))

    # 6) 主窗口接线（源级断言，无 Tk 窗口——同 C2 刷新按钮口径）
    root = Path(__file__).resolve().parent.parent
    mw_src = (root / "hexa" / "ui" / "main_window.py").read_text(
        encoding="utf-8")
    # N4 本局账本案 20261019：复盘卡升级『上局账本』一屏（format_review
    # 摘要 + format_ledger 采纳对账同卡渲染）
    check("主窗口『上局账本』卡走 _card/card_frame 体系（不另立样式）",
          '"上局账本"' in mw_src and "self.card_review" in mw_src
          and 'self._card(review, "上局账本"' in mw_src)
    rv_seg = mw_src[mw_src.index("def _render_review"):]
    check("主窗口渲染链：review 四函数接入 + strip_emoji 渲染边界",
          "latest_review_path(" in rv_seg and "load_review(" in rv_seg
          and "format_review(" in rv_seg and "format_ledger(" in rv_seg
          and "strip_emoji(" in rv_seg)
    check("主窗口轮询接线：_poll_ui 调 _render_review",
          "self._render_review()" in mw_src)
    check("上局回顾扫描限频 + (路径, mtime) 缓存（台账同款惯例）",
          "self._review_checked" in rv_seg and "self._review_cache" in rv_seg)
    rv_src = (root / "hexa" / "ui" / "review.py").read_text(encoding="utf-8")
    check("review 数据准备模块零 Tk 依赖（纯函数离线可断言）",
          "tkinter" not in rv_src)
    check("review 缺字段占位不放宽读取面（只读，不写 log/games）",
          "write_text" not in rv_src and "mkdir" not in rv_src)


# ── main ─────────────────────────────────────────────────────────

def test_desc_consensus_and_ai_ledger():
    """描述入库校验链 + AI 调用台账（20261015 描述共识案）五件套：
    ①kb 覆盖共识边界（交替噪声凑不齐/票仓换槽语义）；②字符健康门
    （CJK 占比，两处描述出口共用）；③DescValidator（判坏拒收/verdict
    缓存零调用/异常放行/未配置禁用/每局上限+new_game 归零）；
    ④UsageLedger JSONL 落盘（成功/失败行+ctx+写盘失败不外抛）；
    ⑤LLMClient 埋点（成功/降级重试各一行）+ purpose 贯通调用点。"""
    print("\n[20] 描述入库共识 + AI 调用台账（描述共识案）")
    import json as _json
    from pathlib import Path as _Path

    # ---- ① kb 覆盖共识边界 ----
    kbc = KnowledgeBase(data_dir=_SMOKE_BASE / "kb_cons_d",
                        know_dir=_SMOKE_BASE / "kb_cons_k")
    name = sorted(kb.augment_names)[5]
    t_old = "旧版描述文本足够长度直接入库"
    noise_a = "噪声甲又是另一种乱码串文本"
    noise_b = "噪声乙完全不同的乱码串文本"
    check("共识：库外新名首写不受限",
          kbc.record_augment_desc(name, t_old) is True
          and kbc.augment_desc(name) == t_old)
    check("共识：一致读计票不刷盘",
          kbc.record_augment_desc(name, t_old) is False
          and kbc.augment_desc(name) == t_old)
    check("共识：交替噪声凑不齐（票仓换槽归一）",
          kbc.record_augment_desc(name, noise_a) is False
          and kbc.record_augment_desc(name, noise_b) is False
          and kbc.record_augment_desc(name, noise_a) is False
          and kbc.augment_desc(name) == t_old)
    check("共识：两票一致才覆盖",
          kbc.record_augment_desc(name, noise_a) is True
          and kbc.augment_desc(name) == noise_a)
    kbc_r = KnowledgeBase(data_dir=_SMOKE_BASE / "kb_cons_d",
                          know_dir=_SMOKE_BASE / "kb_cons_k")
    check("共识：覆盖随 hits 快照持久化",
          kbc_r.augment_desc(name) == noise_a
          and kbc_r.record_augment_desc(name, noise_a) is False)

    # ---- ② 字符健康门（真实卡面样本口径） ----
    from hexa.core.screen_detect import desc_healthy
    check("健康门：正常中文描述放行（含数字标点）",
          desc_healthy("获得100攻击距离，并且强化你的技能效果。"))
    check("健康门：结尾截断的中文仍放行（截断归校验器管）",
          desc_healthy("对附近的敌人们造成魔法伤害并减速"))
    check("健康门：拉丁/数字噪声拒收",
          not desc_healthy("abcdef gh12345678")
          and not desc_healthy("12 34 56 78 90 ab cd"))
    check("健康门：过短拒收", not desc_healthy("太短了"))
    check("健康门：空串拒收", not desc_healthy("") and not desc_healthy(None))

    # ---- ③ DescValidator（先切默认台账到临时目录，防测试行污染真 log） ----
    import tempfile as _tempfile
    from hexa.ai import desc_validator as _dv
    from hexa.ai import usage_ledger as _ul
    from hexa.ai.client import LLMClient as _LLM

    _default_saved = _ul.get()
    _tmp_led = _Path(_tempfile.mkdtemp(prefix="smoke_ledger_"))
    _ul.set_default(_ul.UsageLedger(log_dir=_tmp_led))
    _ul.get().new_game("20261016_110000_盖伦", hero="盖伦")   # 开局轮转：③ 起的调用落本局文件

    class _ValSettings:
        """desc_check 槽位协议子集（configured 可切）"""

        def __init__(self, configured=True):
            self._d = {"desc_check": ({"model": "fake-check",
                                       "api_key": "sk-test"}
                                      if configured else {})}

        def get(self, *keys, default=None):
            node = self._d
            for k in keys:
                if not isinstance(node, dict) or k not in node:
                    return default
                node = node[k]
            return node

        def get_float(self, *keys, default):
            return default

        def resolve_api_key(self, slot):
            return self.get(slot, "api_key", default="")

    def _mk_validator(script_ok=True, configured=True):
        """validator + 桩 transport（_call_once 打桩，零网络；
        validator 与 client 共用同一 settings，未配置分支才真实生效）"""
        st = _ValSettings(configured=configured)
        val = _dv.DescValidator(st)
        c = _LLM(st, "desc_check")
        calls = []

        def fake_once(model, system, user, max_tokens, temperature,
                      json_mode):
            calls.append(user)
            if script_ok is None:
                raise RuntimeError("transport boom")
            return _json.dumps({"ok": script_ok}), {
                "model": model, "latency": 0.01,
                "tokens_in": 10, "tokens_out": 1}

        c._call_once = fake_once
        val._client = c
        return val, calls

    try:
        val, calls = _mk_validator(script_ok=False)
        check("校验器：判坏拒收", val.check("乱码文本样例足长入参") is False
              and len(calls) == 1)
        check("校验器：verdict 缓存零调用",
              val.check("乱码文本样例足长入参") is False and len(calls) == 1)
        val2, calls2 = _mk_validator(script_ok=True)
        check("校验器：判好放行",
              val2.check("正常通顺的描述文本样例") is True)
        val3, calls3 = _mk_validator(script_ok=None)
        check("校验器：transport 异常放行（兜底不误杀）",
              val3.check("随便什么文本都足长") is None and len(calls3) == 2,
              f"calls={len(calls3)}")   # chat 内建重试一次，两炸才 LLMError
        val4, calls4 = _mk_validator(script_ok=True, configured=False)
        check("校验器：槽位未配置禁用（纯共识模式）",
              val4.check("未配置也要能问") is None and len(calls4) == 0
              and val4.check("再问一次还是禁用") is None and len(calls4) == 0)
        # 每局上限：净新文本调用封顶，new_game 归零恢复
        _saved_cap = _dv.CALLS_PER_GAME
        _dv.CALLS_PER_GAME = 2
        try:
            val5, calls5 = _mk_validator(script_ok=True)
            r = [val5.check(f"逐条不同文本第{i}条足够长") for i in range(4)]
            check("校验器：每局调用上限封顶后放行",
                  r[:2] == [True, True] and r[2] is None and r[3] is None
                  and len(calls5) == 2)
            val5.new_game()
            check("校验器：new_game 计数归零恢复",
                  val5.check("新一局的新文本足够长度") is True)
        finally:
            _dv.CALLS_PER_GAME = _saved_cap

        # ---- ④ 台账按对局分文件 + 提示词/返回原文 + 过期清理 ----
        _game0 = "20261016_110000_盖伦"
        _rd = lambda p: [ _json.loads(l) for l in
                          (_tmp_led / p).read_text(encoding="utf-8")
                          .strip().splitlines() ]
        rows = _rd(f"{_game0}.jsonl")
        check("台账：校验调用落对局文件（purpose/slot/model）",
              len(rows) >= 1 and rows[0]["purpose"] == "desc_check"
              and rows[0]["slot"] == "desc_check"
              and rows[0]["ok"] is True and rows[0]["model"] == "fake-check")
        # 开局前调用缓冲 → new_game 随本局文件落盘（选人期 ctx 归属不丢）
        _game1 = "20261016_120000_暗裔剑魔"
        led = _ul.UsageLedger(log_dir=_tmp_led)
        led.record("ctx", "system2", True, model="m2",
                   tokens_in=9, tokens_out=1,
                   system="S2系统提示", user="S2用户提示", response="S2返回")
        check("台账：开局前调用缓冲不落盘",
              not (_tmp_led / f"{_game1}.jsonl").exists())
        led.new_game(_game1, hero="暗裔剑魔")
        rows_b = _rd(f"{_game1}.jsonl")
        check("台账：缓冲随开局落盘且带提示词/返回全文",
              len(rows_b) == 1 and rows_b[0]["hero"] == ""   # hero 记录时刻快照，开局前为空；对局归属看文件名
              and rows_b[0]["purpose"] == "ctx"
              and rows_b[0]["system"] == "S2系统提示"
              and rows_b[0]["user"] == "S2用户提示"
              and rows_b[0]["response"] == "S2返回")
        led.record("next", "system1", False, model="fake-flash",
                   latency=1.2, error="超时爆炸",
                   system="S1系统", user="S1用户", response="")
        led.record("ranks", "system1", True, model="fake-flash",
                   latency=0.123, tokens_in=100, tokens_out=50,
                   cost=0.000215)
        rows_c = _rd(f"{_game1}.jsonl")
        tail = rows_c[-2:]
        check("台账：失败行带错误摘要（response 置空不误当结果）",
              tail[0]["ok"] is False and tail[0]["purpose"] == "next"
              and "超时爆炸" in tail[0]["error"]
              and tail[0]["system"] == "S1系统" and tail[0]["response"] == "")
        check("台账：账单行 tokens/cost 齐全",
              tail[1]["ok"] is True and tail[1]["purpose"] == "ranks"
              and tail[1]["model"] == "fake-flash"
              and tail[1]["tokens_in"] == 100 and tail[1]["tokens_out"] == 50
              and abs(tail[1]["cost"] - 0.000215) < 1e-9)
        # 定时清除：每局轮转时按 mtime 清 keep_days 前的台账文件
        import os as _os
        _old = _tmp_led / "20200101_000000_远古对局.jsonl"
        _kept = _tmp_led / "20990101_000000_保留期内.jsonl"
        _old.write_text("x", encoding="utf-8")
        _kept.write_text("x", encoding="utf-8")
        _os.utime(_old, (0, 0))   # mtime → 1970，14 天阈值外必删
        led.new_game("20261016_130000_九尾妖狐", hero="九尾妖狐")
        check("台账：过期文件轮转时清除（保留期内不动）",
              not _old.exists() and _kept.exists())
        led_fail = _ul.UsageLedger(log_dir=_tmp_led / "not_a_dir" / "f")
        (_tmp_led / "not_a_dir").write_text("占位文件，mkdir 必炸",
                                            encoding="utf-8")
        try:
            led_fail.record("ctx", "system2", True, model="m")
            check("台账：写盘失败不外抛（限频 WARN）", True)
        except Exception as e:  # noqa: BLE001
            check("台账：写盘失败不外抛（限频 WARN）", False, str(e))

        # ---- ⑤ LLMClient 埋点 + purpose 贯通（默认实例轮转到新对局） ----
        _game5 = "20261016_140000_莫甘娜"
        _ul.get().new_game(_game5, hero="莫甘娜")
        client = _LLM(_ValSettings(configured=True), "system1")
        client._call_once = (lambda model, system, user, max_tokens,
                             temperature, json_mode: (
                "x", {"model": "m1", "latency": 0.05,
                      "tokens_in": 7, "tokens_out": 3}))
        out, _meta = client.chat("sys", "user", max_tokens=10, purpose="next")
        rows5 = _rd(f"{_game5}.jsonl")
        check("台账埋点：成功行带发送提示词与返回原文",
              out == "x" and rows5[-1]["purpose"] == "next"
              and rows5[-1]["ok"] is True and rows5[-1]["model"] == "m1"
              and rows5[-1]["tokens_in"] == 7
              and rows5[-1]["tokens_out"] == 3
              and rows5[-1]["slot"] == "system1"
              and rows5[-1]["system"] == "sys" and rows5[-1]["user"] == "user"
              and rows5[-1]["response"] == "x")

        def _boom(*a, **k):
            raise RuntimeError("net down")
        client2 = _LLM(_ValSettings(configured=True), "system1")
        client2._call_once = _boom
        raised = False
        n_before = len(rows5)
        try:
            client2.chat("sys", "user", max_tokens=10, purpose="ctx")
        except Exception:  # noqa: BLE001 —— 预期 LLMError（两次尝试全败）
            raised = True
        rows5b = _rd(f"{_game5}.jsonl")
        check("台账埋点：降级重试逐次落失败行（提示词留痕）",
              raised and len(rows5b) == n_before + 2
              and rows5b[-2]["ok"] is False and rows5b[-1]["ok"] is False
              and rows5b[-2]["purpose"] == "ctx"
              and rows5b[-1]["user"] == "user"
              and "net down" in rows5b[-1]["error"])
        fc = FakeClient([])
        try:
            fc.chat("s", "u", purpose="next")
            check("purpose 贯通：FakeClient 协议兼容（调用点不炸）", True)
        except TypeError as e:
            check("purpose 贯通：FakeClient 协议兼容（调用点不炸）",
                  False, str(e))
    finally:
        _ul.set_default(_default_saved)


# ── 21. 海克斯先验数据流水线（N6 断链修复案 20261020） ────────────

def test_fetch_hero_augments_pipeline():
    """data/hero_augments.csv 上游断链修复（N6）：此前 31k 行先验资产
    是 2026-09-25 手工导入、无生成脚本，设置面板也不监控它的新鲜度。
    本组断言：①抓取脚本纯逻辑（目录解析 / rank 稠密自检 / 等级内序号 /
    校验门槛 / 原子写 BOM+CRLF）——全部合成 fixture 不联网；②刷新任务体
    入链且派生脚本排在其后（augment_names 白名单必须晚于 CSV 重生成）；
    ③设置面板数据面板把先验抓取日期纳入 >7 天黄标监控。"""
    print("\n[21] 海克斯先验数据流水线（N6 断链修复案）")
    import csv as _csv
    import importlib.util
    import json as _json

    root = Path(__file__).resolve().parent.parent
    spec = importlib.util.spec_from_file_location(
        "fetch_hero_augments", root / "scripts" / "fetch_hero_augments.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    # ---- ① 纯逻辑：目录解析（rarity 0白银/1黄金/2棱彩，站点原文） ----
    catalog = mod.parse_catalog({
        "2077": {"displayName": "贪欲束缚", "rarity": 1},
        "2157": {"displayName": "升级：死亡之舞", "rarity": 0},
        "1007": {"displayName": "渴血", "rarity": 0},
        "bad":  {"displayName": "", "rarity": 1},      # 空名剔除
        "bad2": {"displayName": "X", "rarity": 9},     # 非法 rarity 剔除
    }, min_entries=3)
    check("目录解析：rarity 映射 + 坏条目剔除",
          catalog == {"2077": ("贪欲束缚", "黄金"),
                      "2157": ("升级：死亡之舞", "白银"),
                      "1007": ("渴血", "白银")}, str(catalog))
    try:
        mod.parse_catalog({})
        ok = False
    except ValueError:
        ok = True
    check("目录解析：空目录抛错（宁旧勿坏）", ok)
    try:
        mod.parse_catalog({"a": {"displayName": "名", "rarity": 0}}, min_entries=100)
        ok = False
    except ValueError:
        ok = True
    check("目录解析：规模下限默认 100（防改版半截目录）", ok)

    def _detail(rank_of, total=None):
        """合成 champion-details：entry=[id, json_str, patch, 日期]"""
        total = total or len(rank_of)
        augs = {aid: {"rank": str(r), "total": str(total)}
                for aid, r in rank_of.items()}
        return {"championAugments": [["266", _json.dumps({"augments": augs}),
                                      "16.20", "2026-10-19"]]}

    parsed = mod.parse_champion_detail(
        _detail({"2077": 1, "2157": 2, "1007": 3}), catalog)
    rows = mod.rows_for_champion("暗裔剑魔", "Aatrox", parsed)
    check("行装配：总排名升序 + 等级内序号同稀有度内计数（与旧资产 t_rank 同义）",
          rows == [["暗裔剑魔", "Aatrox", "黄金", 1, 1, "贪欲束缚"],
                   ["暗裔剑魔", "Aatrox", "白银", 2, 1, "升级：死亡之舞"],
                   ["暗裔剑魔", "Aatrox", "白银", 3, 2, "渴血"]], str(rows))
    check("detail 元信息：patch/日期透出", mod.detail_meta(
        _detail({"2077": 1})) == ("16.20", "2026-10-19"))
    # rank 不稠密 = 半截数据，硬失败保旧文件
    try:
        mod.parse_champion_detail(_detail({"2077": 1, "2157": 3}), catalog)
        ok = False
    except ValueError:
        ok = True
    check("rank 稠密自检：跳号即抛错", ok)
    # 目录缺名超 1% = catalog 与 detail 脱钩（catalog 只覆盖 100 个真 id）
    many = {f"id{i}": i for i in range(1, 101)}
    many["ghost1"] = 101
    many["ghost2"] = 102
    try:
        mod.parse_champion_detail(_detail(many),
                                  {f"id{i}": ("名", "白银") for i in range(1, 101)})
        ok = False
    except ValueError:
        ok = True
    check("目录缺名超 1% 抛错（防静默丢名）", ok)

    # ---- ① 校验门槛：不过即抛，调用方不落盘 ----
    def _big_rows(n_champs=170, per=100):
        rows = []
        for c in range(n_champs):
            for r in range(1, per + 1):
                rows.append(["英雄", f"H{c}", "棱彩" if r % 3 == 0
                             else ("黄金" if r % 3 == 1 else "白银"),
                             r, r, f"海克斯{c}-{r}"])
        return rows

    mod.validate_rows(_big_rows(), 170)
    check("校验门槛：全量大表通过", True)
    for name, rows_bad, champs in (
            ("英雄覆盖不足", _big_rows(), 100),
            ("行数过少", _big_rows(n_champs=170, per=50), 170),
            ("等级值域混入非法档", _big_rows()[:1] + _big_rows()[1:], 170)):
        bad = rows_bad
        if name.startswith("等级值域"):
            bad[0][2] = "铂金"
        try:
            mod.validate_rows(bad, champs)
            ok = False
        except ValueError:
            ok = True
        check(f"校验门槛：{name}抛错", ok)
    bad = _big_rows()
    bad[7][5] = "？？？"
    try:
        mod.validate_rows(bad, 170)
        ok = False
    except ValueError:
        ok = True
    check("校验门槛：占位名混入抛错（防 ？？？ 复发入库）", ok)

    # ---- ① 原子写：BOM + CRLF + 表头，与既有资产字节风格一致 ----
    out = _SMOKE_BASE / "n6_out" / "hero_augments.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    mod.atomic_write_csv(rows, out)
    raw = out.read_bytes()
    back = list(_csv.reader(open(out, encoding="utf-8-sig")))
    check("原子写：BOM+CRLF+表头+行内容（CSV 回读均字符串）",
          raw[:3] == b"\xef\xbb\xbf" and b"\r\n" in raw
          and back[0] == mod.HEADER
          and back[1] == [str(c) for c in rows[0]], str(back[:2]))

    # ---- ② 刷新任务体入链（fetch → gen 派生次序不可倒） ----
    app_src = (root / "app.py").read_text(encoding="utf-8")
    body = app_src[app_src.index("def _run_data_refresh")
                   :app_src.index("def _start_data_refresh")]
    check("刷新链入链 fetch_hero_augments（天级刷新）",
          "fetch_hero_augments" in body, body[:120])
    jobs_block = body[body.index("jobs = ["):]
    jobs_block = jobs_block[:jobs_block.index("]]") + 2]
    check("刷新链次序：CSV 重抓在 gen_champ_profile 派生之前（白名单随新 CSV 重生成）",
          jobs_block.index("fetch_hero_augments")
          < jobs_block.index("gen_champ_profile"), jobs_block)

    # ---- ③ 设置面板：先验新鲜度纳入监控（>7 天黄标） ----
    sw_src = (root / "hexa" / "ui" / "settings_window.py").read_text(encoding="utf-8")
    panel = sw_src[sw_src.index("def _render_data_panel"):]
    check("数据面板：hero_augments.csv mtime 纳入监控",
          "hero_augments.csv" in panel and "> 7" in panel, panel[:200])


def test_n1_tier_probe():
    """海克斯阶级全链路（N1 20261019，台账 43/43 条 tier 为空断链接通）：
    卡框色环 HSV 探针（合成定标 fixture 三档 + 垃圾画面拒判）/记账链
    tier_src 来源标注 + round_id 入账/kb.augment_tier 直查查空稳/
    台账行先验标注 + 轮序号 round_id 直读/System1 上下文「已选【棱彩】」
    数据直出/app 记账链接线。阈值定标自 20261012~15 真机 41 张点击定格
    帧 + 48 张激活整帧（experiments/repro_n1_tier_probe.py 可复跑）。"""
    import numpy as _np
    import cv2 as _cv2
    import json as _json
    from hexa.ui.theme import ledger_line

    print("\n[22] 海克斯阶级全链路（N1 色环探针 + 台账 tier 来源 + 模型上下文）")

    def _hsv_bgr(h, s, v):
        return _cv2.cvtColor(
            _np.uint8([[[h, s, v]]]), _cv2.COLOR_HSV2BGR)[0, 0]

    def _synth(h, s, v, band_h, band_s, band_v, band_px=24, size=(704, 424)):
        """合成单卡定格帧：底色 (h,s,v) + 四边 band_px 厚 (band_h,band_s,
        band_v) 色带——近似真机卡框（无彩底 + 有彩框沿）的色环结构。"""
        img = _np.full((size[0], size[1], 3), _hsv_bgr(h, s, v), _np.uint8)
        if band_px:
            band = _hsv_bgr(band_h, band_s, band_v)
            img[:band_px, :] = band
            img[-band_px:, :] = band
            img[:, :band_px] = band
            img[:, -band_px:] = band
        return img

    # ---- ① 色环探针：三档阶级 + 置信不足留空（不硬猜） ----
    # 定标真值（真机簇）：白银 框沿无彩亮灰(S≈2,V≈237)；黄金 冰蓝框
    # (H≈108,S≈170 色带)；棱彩 粉紫虹彩(H≈170,S≈150 色带+暖白底)
    check("探针：白银（无彩亮框）",
          card_tier_from_crop(_synth(60, 2, 237, 60, 2, 237, band_px=0))
          == "白银")
    check("探针：黄金（冰蓝框沿）",
          card_tier_from_crop(_synth(108, 31, 250, 108, 170, 225))
          == "黄金")
    check("探针：棱彩（粉紫框沿）",
          card_tier_from_crop(_synth(170, 25, 245, 170, 150, 230))
          == "棱彩")
    check("探针：暗画面拒判（误路由地图/商店，留空走先验）",
          card_tier_from_crop(_synth(21, 207, 35, 21, 207, 35, band_px=0))
          == "")
    check("探针：暗无彩拒判（V 守卫，不把黑图判白银）",
          card_tier_from_crop(_synth(60, 5, 80, 60, 5, 80, band_px=0))
          == "")
    check("探针：中饱和亮图拒判（死区不硬猜）",
          card_tier_from_crop(_synth(108, 45, 250, 108, 45, 250, band_px=0))
          == "")
    check("探针：None/过小 crop 安全返回空",
          card_tier_from_crop(None) == ""
          and card_tier_from_crop(_np.zeros((10, 10, 3), _np.uint8)) == "")

    # ---- ② 记账链：tier_src 来源标注 + round_id 入账 ----
    s = GameSession(kb, rules)
    s.stage = "in_game"
    hero_prior = next(h for h, aug in sorted(kb.hero_augments.items())
                      if REAL_AUG in aug)   # 动态取含 REAL_AUG 先验的英雄
    s.my_hero = hero_prior
    check("前置：先验英雄含 REAL_AUG", kb.augment_tier(hero_prior,
                                                       REAL_AUG) != "")
    s.record_augment(REAL_AUG, tier="棱彩", tier_src="ocr", card_idx=0,
                     round_id=3)
    e0 = s.ui_state()["augments"][0]
    check("台账条目带 tier_src=ocr + round_id 直出",
          e0["tier"] == "棱彩" and e0["tier_src"] == "ocr"
          and e0["round_id"] == 3, str(e0))
    # 先验兜底链（app._record_click 等效）：OCR 查空回 kb.augment_tier
    prior_tier = kb.augment_tier(hero_prior, REAL_AUG)
    s.record_augment(sorted(kb.augment_names)[2], tier=prior_tier,
                     tier_src="prior", round_id=4)
    e1 = s.ui_state()["augments"][1]
    check("台账条目带 tier_src=prior（先验≠实抽，复盘可辨）",
          e1["tier_src"] == "prior" and e1["round_id"] == 4, str(e1))
    check("成功记账登记轮次（round_recorded 闸门语义不变）",
          s.round_recorded(3) and s.round_recorded(4))
    check("kb.augment_tier：查空（无此英雄/无此海克斯）稳返回空串",
          kb.augment_tier("不存在的英雄", REAL_AUG) == ""
          and kb.augment_tier("暗裔剑魔", "不存在的海克斯") == "")
    # 升级型记账军师带实测阶级（N1）：「已选【棱彩】升级：X」事实直出，
    # 棱彩额外收益值不值得调整路线归模型判断
    up = next(n for n in sorted(kb.augment_names)
              if kb.augment_is_upgrade(n))
    s_up = GameSession(kb, rules)
    s_up.stage = "in_game"
    s_up.record_augment(up, tier="棱彩", tier_src="ocr", round_id=7)
    coach = {c["key"]: c["text"] for c in s_up.coach_notes}
    check("升级型记账军师带【棱彩】（System1 可见事实提示）",
          coach.get(f"upgrade:{up}")
          == f"已选【棱彩】升级型海克斯 {up}：基础效果强化", str(coach))

    # ---- ③ 台账行：轮序号 round_id+1 + 先验标注（theme 单源） ----
    check("ledger_line：round_no 直读『③ 名字（棱彩）』",
          ledger_line(0, REAL_AUG, "棱彩", round_no=3)
          == f"③ {REAL_AUG}（棱彩）",
          ledger_line(0, REAL_AUG, "棱彩", round_no=3))
    # 20261020 轮次直出案：首次出现即第 1 轮，round_no=1 直传必须仍渲染
    # 圈数字『①』（漏测分支恰是本 bug 显示位；直传防 +1 复发）
    check("ledger_line：round_no=1 首轮直传『① 名字（棱彩）』",
          ledger_line(0, "贪欲束缚", "棱彩", round_no=1)
          == "① 贪欲束缚（棱彩）",
          ledger_line(0, "贪欲束缚", "棱彩", round_no=1))
    check("ledger_line：round_no=None 回退下标（旧快照兼容）",
          ledger_line(1, "x", "", round_no=None) == "② x")
    check("ledger_line：先验档位标『先验』",
          ledger_line(0, REAL_AUG, "黄金", round_no=4, tier_src="prior")
          == f"④ {REAL_AUG}（先验黄金）",
          ledger_line(0, REAL_AUG, "黄金", round_no=4, tier_src="prior"))
    check("ledger_line：ocr 来源不加先验标",
          ledger_line(0, REAL_AUG, "黄金", round_no=4, tier_src="ocr")
          == f"④ {REAL_AUG}（黄金）")
    check("ledger_line：超带圈数字表回退 N.（round_no 路径同口径）",
          ledger_line(0, "x", "", round_no=11) == "11. x")

    # ---- ④ System1 上下文：「已选【棱彩】升级：XXX」数据直出 ----
    from hexa.ai import system1 as _s1
    snap = _s1._fmt_snapshot(["多兰之刃"], 300, "ad", "敌方威胁", [REAL_AUG],
                             [], augment_tiers={REAL_AUG: "棱彩"})
    check("快照行带【棱彩】前缀（模型自判是否调整路线）",
          f"我英雄已选海克斯：【棱彩】{REAL_AUG}" in snap, snap.splitlines()[0])
    snap2 = _s1._fmt_snapshot([], 0, "", "", [REAL_AUG], [],
                              augment_tiers={})
    check("快照行：查不到阶级原样列出不编造",
          f"我英雄已选海克斯：{REAL_AUG}" in snap2,
          snap2.splitlines()[0])
    # 评级 prompt 头行（FakeClient，不联网）
    top = kb.top_augments("暗裔剑魔", 3)
    from types import SimpleNamespace as _NS
    fctx = _NS(augment_affinity=[{"name": top[0], "bias": "ad", "note": "t"}],
               briefing="")
    fc = FakeClient(['{"grades": []}'])
    ranks = _s1.rank_augments(fc, fctx, "暗裔剑魔", top[:2], [REAL_AUG], [],
                              "威胁", [{"name": top[0], "grade": "A",
                                        "reason": "r"}],
                              augment_tiers={REAL_AUG: "黄金"})
    check("评级 prompt 头行带【黄金】已拿海克斯",
          f"已拿海克斯：【黄金】{REAL_AUG}" in fc.calls[-1]
          and ranks and ranks[0]["grade"] == "A", fc.calls[-1][:120])

    # ---- ⑤ 引擎透传（next_candidates augments 条目 → prompt） ----
    from hexa.ai.engine import KIND_NEXT as _KN2
    hero = "暗裔剑魔"
    top8 = kb.top_augments(hero, 8)
    pool = kb.core_item_pool(hero) or ["长剑"]
    ctx_json = {
        "augment_affinity": [{"name": n, "bias": "ad", "note": "t"}
                             for n in top8],
        "opening_items": [{"combo": pool[:1], "when": "标准"},
                          {"combo": ["多兰之刃"], "when": "进攻"},
                          {"combo": ["红水晶"], "when": "防守"}],
        "builds": [{"name": "爆杀流", "path": "ad", "items": pool[:3],
                    "note": "主线"}],
        "skill_order": "主Q副E",
        "augment_item_links": []}
    eng, c1, _c2 = build_ai_engine(script_s2=[_json.dumps(ctx_json)])
    results = []
    eng.bind(lambda kind, payload, serial: results.append((kind, payload,
                                                           serial)))
    eng.start_game(hero, [], ["黑暗之女"])
    deadline = time.time() + 6
    while eng.cache.get() is None and time.time() < deadline:
        time.sleep(0.02)
    check("测试前置：ctx 就绪", eng.cache.get() is not None)
    threat = ThreatProfile(ap_count=1)
    c1.script.append(_json.dumps({"picks": [
        {"name": pool[0], "reason": "r1"},
        {"name": pool[1] if len(pool) > 1 else "焚天", "reason": "r2"}]}))
    eng.next_candidates(["多兰之刃"], 0, "ad", threat, serial=41,
                        reason="event",
                        augments=[{"name": REAL_AUG, "tier": "棱彩",
                                   "tier_src": "ocr", "round_id": 1,
                                   "ts": 1.0}])
    deadline = time.time() + 6
    while not any(k == _KN2 for k, _p, _s in results) and time.time() < deadline:
        time.sleep(0.02)
    check("下一件 prompt 带已选【棱彩】事实（数据直出）",
          f"我英雄已选海克斯：【棱彩】{REAL_AUG}" in c1.calls[-1],
          c1.calls[-1][:150])

    # ---- ⑥ app 记账链接线（源码断言：真机链路离线不可跑） ----
    app_src = (Path(__file__).resolve().parent.parent / "app.py").read_text(
        encoding="utf-8")
    seg_rec = app_src[app_src.index("def _record_click")
                      :app_src.index("def _on_reroll")]
    check("app 记账链：色环探针优先 + 查空回 kb.augment_tier 先验",
          "card_tier_from_crop(crop)" in seg_rec
          and "kb.augment_tier(" in seg_rec and 'tier_src' in seg_rec,
          seg_rec[:80])
    check("app 记账链：tier/tier_src 进 record_augment 与 clicks 黑匣子",
          "session.record_augment(name, tier=tier, tier_src=tier_src" in seg_rec
          and '"tier": tier, "tier_src": tier_src' in seg_rec)
    check("screen_detect 导出名挂载（app import 探针函数）",
          "card_tier_from_crop" in app_src.split("def _open_settings")[0])


def test_strategies_decrypt_kat():
    """套路数据层（T1 20261130）：hero-payloads 为 OpenSSL 口令格式
    （Salted__ + EVP_BytesToKey(MD5 单次迭代) 派生 key/iv + AES-256-CBC/
    PKCS7，即 CryptoJS.AES.decrypt(密文, 口令字符串) 的默认行为）。
    已知答案向量锁算法兼容性：换实现/换库时向量不过即报警。"""
    print("\n[23] 套路数据层：payload 解密 KAT")
    import importlib.util
    import json as _json

    root = Path(__file__).resolve().parent.parent
    spec = importlib.util.spec_from_file_location(
        "fetch_strategies", root / "scripts" / "fetch_strategies.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    kat_cipher = ("U2FsdGVkX1/gBDXw8Sje9nYPSsugUMF1LqXZaVmuaTr59TQgzhob4EEsvxo"
                  "LB7WQrAJy3uRE4ch/cEx+wTd5HMYArclVlTOsVpaQc1HaJ44=")
    pt = mod.decrypt_payload(kat_cipher, "hexa-kat-passphrase")
    check("解密 KAT：CryptoJS 兼容向量解出明文",
          _json.loads(pt.decode("utf-8"))
          == {"probe": "hexaramhelper cryptojs-compat vector", "n": [1, 2, 3]},
          pt[:60].decode("utf-8", "replace"))
    # 口令错 → PKCS7 干净抛错，且异常文本绝不回显口令（安全语义）
    try:
        mod.decrypt_payload(kat_cipher, "wrong-pass-绝不回显")
        ok, msg = False, ""
    except ValueError as e:
        ok, msg = True, str(e)
    check("解密失败路径：坏口令抛 ValueError 且异常文本不含口令",
          ok and "wrong-pass" not in msg and "绝不回显" not in msg, msg[:80])
    try:
        mod.decrypt_payload("bm90LXNhbHRlZA==", "x")    # 无 Salted__ 前缀
        ok = False
    except ValueError:
        ok = True
    check("解密失败路径：缺 Salted__ 前缀拒绝", ok)
    k, iv = mod.evp_bytes_to_key(b"p", b"12345678")
    check("EVP_BytesToKey：32B key + 16B iv", len(k) == 32 and len(iv) == 16)


def test_strategies_normalize():
    """套路数据层（T1）：payload 归一化纯变换（合成样本，不联网）——
    名字链 customName||title||name、未知海克斯 id 进 dropped 统计、
    无海克斯模块的套路保留且 augment_groups==[]、** 去标记、id 转字符串、
    analysis（广告门槛块）绝不出现在产物。"""
    print("\n[24] 套路数据层：payload 归一化（合成样本）")
    import importlib.util
    import json as _json

    root = Path(__file__).resolve().parent.parent
    spec = importlib.util.spec_from_file_location(
        "fetch_strategies", root / "scripts" / "fetch_strategies.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    id2name = {1001: "海克斯甲", 1058: "海克斯乙"}   # 合成表：normalize 只查表不校验
    payload = {
        "hero_id": "157",
        "balance_buffs": [{"type": "ability", "prop": "W"}],     # 契约外字段不用
        "linkages": [
            {"hextechIds": [1001, 888888], "rating": "S",
             "remark": "Q可**触发**秘术冲拳"},
            {"hextechIds": [777777], "rating": "A",
             "remark": "全未知 id → 整条丢弃"},
        ],
        "strategies": [
            {   # 全字段套路
                "id": 333, "title": "装甲冲击亚索", "rating": "S",
                "isPublicGameplay": False, "isOneImageFlow": False,
                "heroTips": " Q可以**直接**触发装甲冲击。 ",
                "hextechPatch": {"version": 1, "augments": [{"id": "3048"}]},
                "content": {"modules": [
                    {"type": "header",
                     "data": {"summonerSpells": ["mark", "flash"],
                              "skillOrder": "E > W > Q",
                              "customName": "装甲冲击亚索"}},
                    {"type": "equipment",
                     "data": {"title": "推荐出装",
                              "note": "出装note **加粗**尾随空格  ",
                              "groups": [{"title": "推荐",
                                          "items": [{"itemId": 3075}]}]}},
                    {"type": "hextech_recommendation",
                     "data": {"title": "海克斯推荐",
                              "groups": [{"title": "必选", "items": [{"id": 1001}]},
                                         {"title": "可选", "items": [{"id": 1058},
                                                                      {"id": 999999}]}]}},
                    {"type": "note", "data": {"content": "**静态**分析备注"}},
                ]},
            },
            {   # 无海克斯模块 + 名字只有 title（无 customName）→ 保留
                "id": 354, "title": "秘术冲拳", "rating": "A",
                "content": {"modules": [
                    {"type": "header", "data": {"skillOrder": "Q > E > W"}},
                ]},
            },
            {   # 全空名字 → 整条丢弃
                "id": 12, "title": "", "rating": "B",
                "content": {"modules": []},
            },
            {   # 名字兜底链第三级：旧字段 name（customName 全空白）
                "id": "public:1156:1151195", "title": "", "name": "默认流派",
                "rating": "",
                "content": {"modules": [
                    {"type": "header", "data": {"customName": "  "}},
                ]},
            },
        ],
        # 广告门槛块：抓取侧绝不读取，产物必须不存在该键
        "analysis": {"items": [{"id": "123430"}], "augments": [], "hasLowPick": True},
    }
    out = mod.normalize_payload(payload, id2name)
    sts = out["strategies"]
    check("归一化：无名套路整条丢弃（4 条进 3 条）", len(sts) == 3, str(len(sts)))
    check("归一化：id 转字符串",
          [s["id"] for s in sts] == ["333", "354", "public:1156:1151195"],
          str([s["id"] for s in sts]))
    check("归一化：名字链 customName||title||name",
          [s["name"] for s in sts] == ["装甲冲击亚索", "秘术冲拳", "默认流派"],
          str([s["name"] for s in sts]))
    check("归一化：heroTips 去 ** 标记并 trim",
          sts[0]["tips"] == "Q可以直接触发装甲冲击。", repr(sts[0]["tips"]))
    check("归一化：分组解析 + 未知 id 从组内剔除（组保留）",
          sts[0]["augment_groups"] == [{"title": "必选", "augments": ["海克斯甲"]},
                                       {"title": "可选", "augments": ["海克斯乙"]}],
          str(sts[0]["augment_groups"]))
    check("归一化：无海克斯模块套路保留且 augment_groups==[]",
          sts[1]["augment_groups"] == [] and sts[1]["augment_note"] == ""
          and sts[1]["rating"] == "A", str(sts[1]))
    check("归一化：notes 依模块序收 equipment.note 与 note.content 且去 **",
          sts[0]["notes"] == ["出装note 加粗尾随空格", "静态分析备注"],
          str(sts[0]["notes"]))
    check("归一化：skill_order/summoner_spells 透传",
          sts[0]["skill_order"] == "E > W > Q"
          and sts[0]["summoner_spells"] == ["mark", "flash"], str(sts[0]))
    check("归一化：缺省字段兜底空值",
          sts[1]["tips"] == "" and sts[1]["summoner_spells"] == []
          and sts[2]["rating"] == "", str(sts[2]))
    check("归一化：linkages 单个可解析即保留、全未知整条丢弃",
          out["linkages"] == [{"augments": ["海克斯甲"], "rating": "S",
                               "remark": "Q可触发秘术冲拳"}], str(out["linkages"]))
    check("归一化：dropped_augment_ids 去重升序（套路+联动两来源）",
          out["dropped_augment_ids"] == [777777, 888888, 999999],
          str(out["dropped_augment_ids"]))
    check("归一化：analysis 广告门槛块绝不入产物",
          "analysis" not in out
          and set(out) == {"strategies", "linkages", "dropped_augment_ids"},
          str(set(out)))
    check("文本归一：html 去标签/br 换行/实体还原/合并空白（hextechs.json 用）",
          mod.html_to_plain("<keyword>A</keyword><br>B&nbsp;C<br/> <b>x</b>")
          == "A B C x",
          repr(mod.html_to_plain("<keyword>A</keyword><br>B&nbsp;C<br/> <b>x</b>")))
    check("文本归一：实体还原后的残留标签二次清洗",
          mod.html_to_plain("&lt;b&gt;粗体&lt;/b&gt; 文本") == "粗体 文本",
          repr(mod.html_to_plain("&lt;b&gt;粗体&lt;/b&gt; 文本")))
    dropped = set()
    check("ID 归一：非数字/坏值逐条跳过不击穿",
          mod._resolve_ids([1001, "abc", None, True, "1058"], id2name, dropped)
          == ["海克斯甲", "海克斯乙"] and dropped == set(),
          str(dropped))
    check("关联发布门：失败率 20% 放行、超过 20% 拦截",
          mod.assoc_publish_ok(73, 14) and not mod.assoc_publish_ok(73, 15)
          and mod.assoc_publish_ok(0, 0))
    import tempfile as _tf
    with _tf.TemporaryDirectory(prefix="smoke_strat_release_") as _td:
        _p = Path(_td) / "x.json"
        check("release 读取：缺文件/坏 JSON → 空串",
              mod._stored_release(_p) == "")
        _p.write_text("{bad", encoding="utf-8")
        check("release 读取：坏 JSON → 空串", mod._stored_release(_p) == "")
        _p.write_text(_json.dumps({"release": "r-ok"}), encoding="utf-8")
        check("release 读取：正常产物 → release", mod._stored_release(_p) == "r-ok")


def test_strategy_whitelist_generation():
    """白名单生成：？？？ 占位名不回灌；套路缓存损坏时保留旧产物。"""
    print("\n[24.5] 套路白名单生成：占位名与坏缓存保护")
    import csv as _csv
    import importlib.util
    import json as _json
    import tempfile

    root = Path(__file__).resolve().parent.parent
    spec = importlib.util.spec_from_file_location(
        "gen_champ_profile", root / "scripts" / "gen_champ_profile.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    with tempfile.TemporaryDirectory(prefix="smoke_strat_gen_") as td:
        base = Path(td)
        data, know = base / "data", base / "know"
        data.mkdir()
        know.mkdir()
        with open(data / "hero_augments.csv", "w", encoding="utf-8-sig",
                  newline="") as f:
            w = _csv.writer(f)
            w.writerow(["a", "b", "c", "d", "e", "augment"])
            w.writerow(["1", "2", "3", "4", "5", "？？？"])
            w.writerow(["1", "2", "3", "4", "5", "榜单真名"])
        (know / "augments.json").write_text(
            _json.dumps({"augments": {"标签真名": {}}}, ensure_ascii=False),
            encoding="utf-8")
        old = _json.dumps({"count": 1, "names": ["旧产物真名"]}, ensure_ascii=False)
        (know / "augment_names.json").write_text(old, encoding="utf-8")
        cache = data / "cache" / "strategies"
        cache.mkdir(parents=True)
        (cache / "hextechs.json").write_text("{bad", encoding="utf-8")
        mod.DATA, mod.KNOW = data, know
        mod.gen_augment_names()
        check("白名单生成：套路缓存损坏保留旧产物",
              (know / "augment_names.json").read_text(encoding="utf-8") == old)
        (cache / "hextechs.json").write_text(_json.dumps({
            "hextechs": {"套路真名": {"status": "enabled"},
                         "GoH_Blank": {"status": "enabled"},
                         "  GoH_Whitespace  ": {"status": "enabled"}}},
            ensure_ascii=False), encoding="utf-8")
        mod.gen_augment_names()
        names = set(_json.loads(
            (know / "augment_names.json").read_text(encoding="utf-8"))["names"])
        check("白名单生成：？？？/GoH（含空白前缀）占位名不入集，三源真名并入",
              "？？？" not in names and "GoH_Blank" not in names
              and "GoH_Whitespace" not in names
              and {"榜单真名", "标签真名", "套路真名"} <= names,
              str(sorted(names)))


def test_strategies_loader():
    """套路数据层（T1）：只读加载器（临时目录造 index+英雄文件）——
    for_hero 白名单过滤 + 过滤后空组剔除/未知英雄与缺目录安全空值/
    enabled 名单剔除 GoH_ 占位名与 disabled；结束 finally 切回冒烟套路
    基线目录（套路接入案 20261130，不再 reset 回真实缓存目录）。"""
    print("\n[25] 套路数据层：只读加载器（临时目录）")
    import json as _json
    import tempfile

    from hexa.knowledge import strategies as strat

    good1, good2 = sorted(kb.augment_names)[:2]     # 库内真实白名单名
    tmp = Path(tempfile.mkdtemp(prefix="smoke_strategies_"))
    try:
        (tmp / "index.json").write_text(_json.dumps({
            "schema": 1, "release": "r-test", "fetched_at": "2026-11-30",
            "source": "hex.ldmoce.top/v4",
            "heroes": {"疾风剑豪": 157, "幽灵英雄": 999}}, ensure_ascii=False),
            encoding="utf-8")
        (tmp / "157.json").write_text(_json.dumps({
            "schema": 1, "release": "r-test", "fetched_at": "2026-11-30",
            "hero_id": 157, "hero_cn": "疾风剑豪",
            "strategies": [{"id": "333", "name": "装甲冲击亚索", "rating": "S",
                            "augment_groups": [
                                {"title": "必选",
                                 "augments": [good1, "绝不存在的假海克斯"]},
                                {"title": "全假组", "augments": ["假名一", "假名二"]},
                                {"title": "可用", "augments": [good2]}],
                            "augment_note": "n", "tips": "t", "notes": ["x"],
                            "skill_order": "E > W > Q",
                            "summoner_spells": ["mark", "flash"]}],
            "linkages": [{"augments": [good1, "假名"], "rating": "S",
                          "remark": "r"}],
            "dropped_augment_ids": []}, ensure_ascii=False),
            encoding="utf-8")
        (tmp / "hextechs.json").write_text(_json.dumps({
            "schema": 1, "release": "r-test", "fetched_at": "2026-11-30",
            "hextechs": {"正选甲": {"id": 1001, "rarity": 2, "status": "enabled",
                                    "tooltip": "t", "description_plain": "d",
                                    "role_groups": [], "effect_groups": []},
                         "GoH_PentakillAug_Generic_BlankName": {
                             "id": 1099, "rarity": 1, "status": "enabled",
                             "tooltip": "", "description_plain": "",
                             "role_groups": [], "effect_groups": []},
                         "禁用乙": {"id": 1002, "rarity": 0, "status": "disabled",
                                    "tooltip": "", "description_plain": "",
                                    "role_groups": [], "effect_groups": []}}},
            ensure_ascii=False), encoding="utf-8")
        (tmp / "associations.json").write_text(_json.dumps({
            "schema": 1, "release": "r-test", "fetched_at": "2026-11-30",
            "hero_ratings": {"疾风剑豪": [
                {"name": good2, "rating": "A", "remark": "尖端加快叠泪"},
                {"name": "假名", "rating": "B", "remark": "r"}]}},
            ensure_ascii=False), encoding="utf-8")

        strat.set_dir(tmp)
        check("加载器：available/release 读 index",
              strat.available() and strat.release() == "r-test")
        sts = strat.for_hero("疾风剑豪", kb)
        g = sts[0]["augment_groups"] if sts else []
        check("加载器：for_hero 白名单过滤 + 过滤后空组剔除",
              len(sts) == 1
              and g == [{"title": "必选", "augments": [good1]},
                        {"title": "可用", "augments": [good2]}], str(g))
        check("加载器：归一化形状保持（id 字符串/字段齐）",
              sts and sts[0]["id"] == "333"
              and sts[0]["summoner_spells"] == ["mark", "flash"]
              and sts[0]["notes"] == ["x"], str(sts[:1]))
        notes = strat.hero_augment_notes("疾风剑豪", kb)
        check("加载器：联动备注 linkages 先 associations 后且均过白名单",
              notes == [{"name": good1, "rating": "S", "remark": "r",
                         "source": "linkage"},
                        {"name": good2, "rating": "A", "remark": "尖端加快叠泪",
                         "source": "association"}], str(notes))
        check("加载器：augment_meta 查表/查空稳",
              (strat.augment_meta("正选甲") or {}).get("id") == 1001
              and strat.augment_meta("没有的名") is None)
        hero_path = tmp / "157.json"
        hero_doc = _json.loads(hero_path.read_text(encoding="utf-8"))
        hero_doc["release"] = "r-old"
        hero_path.write_text(_json.dumps(hero_doc, ensure_ascii=False), encoding="utf-8")
        strat.clear_cache()
        check("加载器：release 错位英雄文件拒消费，关联同版本仍可读",
              strat.for_hero("疾风剑豪", kb) == []
              and [e["source"] for e in strat.hero_augment_notes("疾风剑豪", kb)]
              == ["association"])
        hero_doc["release"] = "r-test"
        hero_path.write_text(_json.dumps(hero_doc, ensure_ascii=False), encoding="utf-8")
        strat.clear_cache()
        check("加载器：clear_cache 保留目录且重读新产物",
              strat._dir == tmp and len(strat.for_hero("疾风剑豪", kb)) == 1)
        check("加载器：enabled 名单剔除 GoH_ 占位名与 disabled（占位名案）",
              strat.enabled_augment_names() == ["正选甲"],
              str(strat.enabled_augment_names()))
        check("加载器：未知英雄 → 空（for/notes 双接口）",
              strat.for_hero("从未听过", kb) == []
              and strat.hero_augment_notes("从未听过", kb) == [])
        check("加载器：index 有但英雄文件缺失 → []",
              strat.for_hero("幽灵英雄", kb) == [])
        strat.set_dir(tmp / "no_such_dir")
        check("加载器：缺目录安全空值不抛",
              not strat.available() and strat.release() == ""
              and strat.for_hero("疾风剑豪", kb) == []
              and strat.enabled_augment_names() == []
              and strat.augment_meta("正选甲") is None)
    finally:
        # 套路接入案 20261130：切回冒烟套路基线目录而非 reset()——后者
        # 会回到真实缓存目录，重新引入「本机有没有缓存」的机器差异
        strat.set_dir(_SMOKE_STRAT_DIR)
    strat.reset()      # reset() 语义本身仍要验证（恢复默认目录+清缓存）
    check("加载器：reset 恢复默认目录并清缓存",
          strat._dir == strat.DEFAULT_DIR)
    strat.set_dir(_SMOKE_STRAT_DIR)      # 验证完立即切回基线，防真实缓存泄漏进后续测试


def test_strategies_kb_official_desc_and_whitelist():
    """套路数据层接入 kb（T2 20261130）：官方描述回退 + 白名单并集防回退 +
    OCR 自匹配回归。①augment_desc_with_source 三级来源（ocr 共识 >
    official description_plain→tooltip > 双空），augment_desc 语义不变；
    ②重生成后的 augment_names.json ⊇ CSV ∪ 标签库（并集逻辑回退会删名，
    此断言拦住）；③白名单全量名 OcrEngine.match_augment 自匹配回本体
    （OCR 链防糊名；RapidOCR 懒加载，实例化廉价，直接用真引擎不另写复刻）。"""
    print("\n[26] 套路数据层接入 kb：官方描述回退 + 白名单 + OCR 自匹配")
    import csv as _csv
    import json as _json
    import tempfile

    from hexa.core.ocr_engine import OcrEngine
    from hexa.knowledge import strategies as strat

    root = Path(__file__).resolve().parent.parent
    only_official = "套路源官方海克斯甲"      # 不在 OCR 库、只在临时官方表

    # ---- ① 官方描述回退（临时 kb + 临时 strategies 目录，不碰真实资产：
    #         record_augment_desc 落盘走临时 know_dir，官方描述绝不写进
    #         真实 augment_descs.json（OCR 回写文件）） ----
    tmp = Path(tempfile.mkdtemp(prefix="smoke_strat_kb_"))
    (tmp / "data").mkdir()
    (tmp / "know").mkdir()
    kb_tmp = KnowledgeBase(data_dir=tmp / "data", know_dir=tmp / "know")

    def _write_official(desc_plain, tooltip):
        (tmp / "hextechs.json").write_text(_json.dumps({
            "schema": 1, "release": "r-test", "fetched_at": "2026-11-30",
            "hextechs": {only_official: {
                "id": 9001, "rarity": 2, "status": "enabled",
                "tooltip": tooltip, "description_plain": desc_plain,
                "role_groups": [], "effect_groups": []}}},
            ensure_ascii=False), encoding="utf-8")

    try:
        _write_official("官方长描述文本", "短句tooltip")
        strat.set_dir(tmp)
        check("官方回退：官方-only 名 augment_desc 语义不变（仍空串）",
              kb_tmp.augment_desc(only_official) == "")
        check("官方回退：with_source 落 description_plain（official）",
              kb_tmp.augment_desc_with_source(only_official)
              == ("官方长描述文本", "official"))
        _write_official("", "短句tooltip")
        strat.reset()
        strat.set_dir(tmp)      # 清缓存重读
        check("官方回退：description_plain 空则退 tooltip（official）",
              kb_tmp.augment_desc_with_source(only_official)
              == ("短句tooltip", "official"))
        check("官方回退：库里彻底没有的名 → 双空",
              kb_tmp.augment_desc_with_source("彻底不存在的名字") == ("", ""))
        kb_tmp.record_augment_desc(only_official, "真机卡面原文")
        check("官方回退：OCR 共识优先且来源标 ocr",
              kb_tmp.augment_desc_with_source(only_official)
              == ("真机卡面原文", "ocr"))
        check("官方回退：共识后 with_source 与 augment_desc 同文本",
              kb_tmp.augment_desc(only_official) == "真机卡面原文")
    finally:
        # 套路接入案 20261130：切回冒烟套路基线目录（不 reset 回真实缓存）
        strat.set_dir(_SMOKE_STRAT_DIR)

    # ---- ② 白名单并集防回退（对真实重生成产物断言） ----
    names_doc = _json.loads(
        (root / "hexa" / "knowledge" / "augment_names.json")
        .read_text(encoding="utf-8"))
    names = names_doc.get("names") or []
    csv_names = set()
    with open(root / "data" / "hero_augments.csv", encoding="utf-8-sig") as f:
        rd = _csv.reader(f)
        next(rd, None)
        for row in rd:
            if len(row) >= 6 and row[5].strip():
                csv_names.add(row[5].strip())
    tags = _json.loads(
        (root / "hexa" / "knowledge" / "augments.json")
        .read_text(encoding="utf-8")).get("augments", {})
    base = csv_names | {k.strip() for k in tags if k.strip()}
    check("白名单：augment_names.json ⊇ CSV ∪ 标签库（只增不删）",
          set(names) >= base,
          f"缺 {sorted(base - set(names))[:5]}")

    # ---- ③ OCR 自匹配回归：白名单全量名 match_augment 必须回本体 ----
    # 口径（20261130 实测两例固有歧义，非白名单缺陷，注释留痕）：
    # - 「罪恶快感」/「罪恶快感！」：官方目录标点变体并存，按引擎同款
    #   清洗后同串，extractOne 平分必取其一——OCR 本就无法区分标点，
    #   匹配到同清洗形变体即算命中；
    # - 「邦！」：清洗后单字，OcrEngine 主动拒判（len<2 防噪守卫，
    #   match_augment 文档化行为），名单侧无法修复。
    def _clean(t):
        return "".join(ch for ch in t
                       if ch.isalnum() or "\u4e00" <= ch <= "\u9fff")
    oe = OcrEngine(kb)
    bad, collided, too_short = [], [], []
    for n in names:
        got = (oe.match_augment(n) or (None, 0))[0]
        if got == n:
            continue
        if len(_clean(n)) < 2:
            too_short.append(n)
        elif got and _clean(got) == _clean(n):
            collided.append(n)
        else:
            bad.append(n)
    check(f"OCR 自匹配回归：白名单 {len(names)} 名回本体/同清洗形变体",
          not bad,
          f"bad={bad[:5]} 短字拒判={too_short} 标点变体={collided}")


# 输出 JSON schema 段快照（套路接入案 20261130 第 0 项）：从 system2
# SYSTEM_PROMPT 的「输出 JSON schema」起逐字抄录——防 schema 段漂移的
# 锚从「git show HEAD」换成测试内字面量（无 .git 环境不红，提交后不会
# 自己比自己）。改 schema 段时必须同步改这里。
_S2_SCHEMA_SNAPSHOT = '''输出 JSON schema（字段缺一不可）：
{
 "briefing":         "<=40字开局定调",                                                      // 一句话概括本局要点：敌方构成威胁/我方阵容缺口/出装大方向，供局内常驻展示
 "augment_affinity": [{"name":"海克斯名","bias":"ad|ap|tank|none","note":"<=18字"}],   // 12~20 个，按该英雄适配度降序
 "opening_items":    [{"combo":["装备名"],"when":"<=10字适用场景"}],                    // 恰好 3 组
 "builds":           [{"name":"<=8字流派名","path":"ap|ad|tank","items":["装备名"],      // 2~4 个方案
                       "note":"<=24字本局适配理由"}],
 "skill_order":      "主X副Y",
 "augment_item_links":[{"augment":"海克斯名","shift":"出装影响<=20字","reason":"<=24字"}] // 0~5 条
}'''


def test_strategies_system2_context():
    """套路接入 System2 上下文（T3 套路接入案 20261130）：①ChampionContext
    透传 kb 装载 .strategies/.augment_notes，AI 路径与规则降级路径同源同参
    （两个构造点同一 kb 实参）；②prompt《套路参考》块只在有缓存时出现
    （无缓存不追加任何字节），套路里非白名单名被装载端过滤；③候选名单
    描述来源标注——OCR 库缺席的 top20 名回落官方描述并触发标题追加说明；
    ④铁律 6 进 SYSTEM_PROMPT 且「输出 JSON schema」段与内嵌快照逐字一致
    （无 .git 环境（GitHub zip）里 git show 会失败，提交后又会自己比
    自己永远绿——改为测试内字面量快照，两个问题一起断根）；
    结束 finally 切回冒烟套路基线目录。"""
    print("\n[27] 套路接入 System2：上下文透传 + prompt 套路参考块")
    import json as _json
    import tempfile

    from hexa.ai import system2 as _s2
    from hexa.knowledge import strategies as strat

    hero = "暗裔剑魔"          # 与 test_ai_engine canned ctx_json 同英雄
    good1, good2 = sorted(kb.augment_names)[:2]     # 库内真实白名单名
    bad_name = "绝不存在的假海克斯"                  # valid_augment 为假
    title_plain = ("《海克斯候选名单》（该英雄先验 top20；含档位与语义标签："
                   "bias=路线倾向，tags=玩法标签，升级型=升级已购装备；"
                   "带「原文」的是卡面 OCR 直出事实，与标签冲突时以原文为准）")
    tmp = Path(tempfile.mkdtemp(prefix="smoke_strat_s2_"))
    tmp_empty = Path(tempfile.mkdtemp(prefix="smoke_strat_s2_empty_"))
    atexit.register(shutil.rmtree, tmp, ignore_errors=True)
    atexit.register(shutil.rmtree, tmp_empty, ignore_errors=True)
    try:
        top20 = kb.top_augments(hero, 20)
        off_name = next((n for n in top20 if not kb.augment_desc(n)), "")
        check("fixture 前置：top20 存在无 OCR 描述名（官方描述可挂钩）",
              bool(off_name), str([n for n in top20
                                   if not kb.augment_desc(n)][:3]))
        # ---- fixture：index + 英雄文件 + hextechs + associations ----
        (tmp / "index.json").write_text(_json.dumps({
            "schema": 1, "release": "r-t3", "fetched_at": "2026-11-30",
            "source": "test", "heroes": {"暗裔剑魔": 266}},
            ensure_ascii=False), encoding="utf-8")
        (tmp / "266.json").write_text(_json.dumps({
            "schema": 1, "release": "r-t3", "fetched_at": "2026-11-30",
            "hero_id": 266, "hero_cn": "暗裔剑魔",
            "strategies": [{
                "id": "333", "name": "破甲重装剑魔", "rating": "S",
                "augment_groups": [
                    {"title": "必选", "augments": [good1, bad_name]},
                    {"title": "可选", "augments": [good2]}],
                "augment_note": "Q可以直接触发联动海克斯（测试说明）",
                "tips": "对拼期卡Q斩杀线（测试提示）",
                "notes": ["先手E拉满怒气", "大除外都走破甲线"],
                "skill_order": "Q > E > W",
                "summoner_spells": ["mark", "flash"]}],
            "linkages": [{"augments": [good1, "假名"], "rating": "S",
                          "remark": "Q可触发联动（测试）"}],
            "dropped_augment_ids": []}, ensure_ascii=False),
            encoding="utf-8")
        ht = {good1: {"id": 1001, "rarity": 2, "status": "enabled",
                      "tooltip": "t1", "description_plain": "d1",
                      "role_groups": [], "effect_groups": []}}
        if off_name:
            ht[off_name] = {"id": 9002, "rarity": 2, "status": "enabled",
                            "tooltip": "",
                            "description_plain":
                                "官方目录描述（测试）：造成额外真实伤害",
                            "role_groups": [], "effect_groups": []}
        (tmp / "hextechs.json").write_text(_json.dumps(
            {"schema": 1, "release": "r-t3", "hextechs": ht},
            ensure_ascii=False), encoding="utf-8")
        (tmp / "associations.json").write_text(_json.dumps({
            "schema": 1, "release": "r-t3", "fetched_at": "2026-11-30",
            "hero_ratings": {"暗裔剑魔": [
                {"name": good2, "rating": "A", "remark": "尖端加快叠泪（测试）"},
                {"name": bad_name, "rating": "B", "remark": "假名须被过滤"}]}},
            ensure_ascii=False), encoding="utf-8")

        # ---- 有缓存：AI 路径 prompt 与 ctx 透传 ----
        strat.set_dir(tmp)
        canned = _make_ctx_json(hero)
        cap = FakeClient([canned])
        ctx_ai = _s2.generate(kb, rules, cap, hero, [hero], ["黑暗之女"])
        user = cap.calls[0]
        check("System2 prompt 带《套路参考》块与套路名（AI 路径）",
              ctx_ai.source == "ai" and "《套路参考》" in user
              and "破甲重装剑魔" in user, user[:80])
        blk = user[user.index("《套路参考》"):user.index("\n\n数据版本")]
        check("套路块渲染组/说明/提示/玩法/联动点评（白名单名，假名被滤）",
              f"必选：{good1}" in blk and f"可选：{good2}" in blk
              and "海克斯说明：Q可以直接触发联动海克斯（测试说明）" in blk
              and "提示：对拼期卡Q斩杀线（测试提示）" in blk
              and "玩法：先手E拉满怒气／大除外都走破甲线" in blk
              and f"{good1}(S)：Q可触发联动（测试）" in blk
              and f"{good2}(A)：尖端加快叠泪（测试）" in blk
              and bad_name not in blk, blk)
        check("套路块不渲染召唤师技能/加点（出装加点仍锚 OP.GG）",
              "Q > E > W" not in blk and "mark" not in blk
              and "flash" not in blk, blk[:80])
        check("《套路参考》块无胜率/百分号（数据层没存，保持没有）",
              "%" not in blk and "胜率" not in blk, blk[:80])
        st_names = [n for st in ctx_ai.strategies
                    for g in st.get("augment_groups") or []
                    for n in g.get("augments") or []]
        note_names = [e.get("name") for e in ctx_ai.augment_notes]
        check("ctx.strategies/augment_notes 非空且名字全过白名单",
              ctx_ai.strategies and st_names
              and all(kb.valid_augment(n) for n in st_names)
              and bad_name not in st_names and bad_name not in user
              and ctx_ai.augment_notes and note_names
              and all(kb.valid_augment(n) for n in note_names)
              and bad_name not in note_names, str(note_names))

        # ---- 官方描述标注（2d）：OCR 库缺席名渲染「官方描述:」+标题追加 ----
        aug_line = _s2._fmt_augments(kb, hero)
        check("候选名单：官方-only 名渲染「官方描述:」（ocr 缺席回退）",
              bool(off_name) and "官方描述:官方目录描述（测试）" in aug_line,
              aug_line[:120])
        check("候选名单标题追加了官方描述说明（仅当出现官方条目）",
              "；带「官方描述」的是官方目录文本，同样以描述为准）" in user
              and title_plain not in user, "")

        # ---- 同源同参：模型两连败 → 降级路径套路事实与 AI 路径相等 ----
        cap_rule = FakeClient([])      # 空 script → "{}"×2 → 降级
        ctx_rule = _s2.generate(kb, rules, cap_rule, hero, [hero],
                                ["黑暗之女"])
        check("降级路径同源同参（strategies/augment_notes 与 AI 路径相等）",
              ctx_rule.source == "rule"
              and ctx_rule.strategies == ctx_ai.strategies
              and ctx_rule.augment_notes == ctx_ai.augment_notes,
              f"{ctx_rule.source} {len(ctx_rule.strategies)}")

        # ---- 无缓存：prompt 不追加《套路参考》，标题保持改动前原文 ----
        strat.set_dir(tmp_empty)
        cap_none = FakeClient([canned])
        ctx_none = _s2.generate(kb, rules, cap_none, hero, [hero],
                                ["黑暗之女"])
        user_none = cap_none.calls[0]
        check("无缓存：prompt 无《套路参考》/官方描述且候选名单标题原文",
              "《套路参考》" not in user_none
              and "官方描述:" not in user_none
              and "官方目录文本" not in user_none
              and title_plain in user_none
              and ctx_none.source == "ai", user_none[:80])
        check("无缓存：ctx.strategies/augment_notes 为空列表",
              ctx_none.strategies == [] and ctx_none.augment_notes == [])
        check("无缓存：_fmt_augments 无描述前缀（官方回退静默缺席）",
              "官方描述:" not in _s2._fmt_augments(kb, hero))

        # ---- 铁律 6 进 SYSTEM_PROMPT；schema 段与 HEAD 逐字一致 ----
        check("SYSTEM_PROMPT 含铁律 6 关键句（仅作参考/已过白名单/不破锚点）",
              "《套路参考》" in _s2.SYSTEM_PROMPT
              and "已过白名单" in _s2.SYSTEM_PROMPT
              and "锚点（《出装事实》）" in _s2.SYSTEM_PROMPT)
        new_schema = _s2.SYSTEM_PROMPT[
            _s2.SYSTEM_PROMPT.index("输出 JSON schema"):]
        check("输出 JSON schema 段与快照逐字一致（schema 段防漂移）",
              new_schema == _S2_SCHEMA_SNAPSHOT, new_schema[:80])
    finally:
        # 切回冒烟套路基线目录（套路接入案 20261130：不 reset 回真实缓存）
        strat.set_dir(_SMOKE_STRAT_DIR)


def test_strategies_system1_fit_and_overlay():
    """套路接入 System1 选卡贴合 + 引擎/状态/overlay 贯通（套路接入案
    20261130 T4）：①rank_augments_with_fit 输出 {grades, fit_strategy}，
    fit_strategy 逐字对上 ctx.strategies 名字（不存在/空串/LLMError →
    None），rank_augments 薄包装协议不变（list 且与 grades 一致）；②
    《套路参考》块在《本轮卡片描述》之前、无 %/胜率、不渲染
    notes/加点/召唤师技能；无套路 ctx 的 prompt 不含「套路参考」
    「fit_strategy」且 max_tokens 仍 260（有块 320）；③引擎 rank_cards
    整形 {"ranks","fit"}：fit.augments 取必选组（白名单外假名已被装载端
    滤掉）/无必选组取第一组/无组取空/s1 旧口径 list 兼容整形；
    ④_augment_descs 走 augment_desc_with_source 取文本（旧 kb 退
    augment_desc，两头皆无 → None）；⑤GameSession card_fit 生命周期
    （dict 回包入位/迟到 serial 不写入/同结论精修 fit 仍刷新/旧 list
    回包 fit 清空/新一轮先清/None 失败信号不残留/reroll 与 clear 清空/
    复盘行带贴合套路）；⑥overlay _fit_line 三态 + 内容签名对 card_fit
    敏感。结束 finally 切回冒烟套路基线目录。"""
    print("\n[28] 套路接入 System1 贴合 + 引擎/状态/overlay 贯通")
    import json as _json
    import tempfile

    from hexa.ai import system1 as _s1
    from hexa.ai.client import LLMError as _LLMError
    from hexa.ai.engine import _augment_descs
    from hexa.ai.system2 import ChampionContext as _CC
    from hexa.core.fit_text import format_fit_line
    from hexa.knowledge import strategies as strat
    from hexa.ui.overlay import (_fit_line as _fitline,
                                 overlay_content_signature as _sig)

    hero = "暗裔剑魔"
    good1, good2 = sorted(kb.augment_names)[:2]
    bad_name = "绝不存在的假海克斯"          # valid_augment 为假
    fit_name = "破甲重装剑魔"

    class _TokClient(FakeClient):
        """记录 max_tokens 的 FakeClient（260/320 降额断言用）"""

        def __init__(self, script):
            super().__init__(script)
            self.max_tokens_seen = []

        def chat(self, system, user, max_tokens=None, json_mode=True,
                 purpose=""):
            self.max_tokens_seen.append(max_tokens)
            return super().chat(system, user, max_tokens=max_tokens,
                                json_mode=json_mode, purpose=purpose)

    tmp = Path(tempfile.mkdtemp(prefix="smoke_strat_s1_"))
    atexit.register(shutil.rmtree, tmp, ignore_errors=True)
    try:
        # ---- fixture：index + 英雄文件（3 套：必选组/无必选组/空组）----
        (tmp / "index.json").write_text(_json.dumps({
            "schema": 1, "release": "r-t4", "fetched_at": "2026-11-30",
            "source": "test", "heroes": {"暗裔剑魔": 266}},
            ensure_ascii=False), encoding="utf-8")
        (tmp / "266.json").write_text(_json.dumps({
            "schema": 1, "release": "r-t4", "fetched_at": "2026-11-30",
            "hero_id": 266, "hero_cn": "暗裔剑魔",
            "strategies": [
                {"id": "901", "name": fit_name, "rating": "S",
                 "augment_groups": [
                     {"title": "必选", "augments": [good1, bad_name]},
                     {"title": "可选", "augments": [good2]}],
                 "augment_note": "Q可直接触发联动海克斯（测试说明）",
                 "tips": "对拼期卡Q斩杀线（测试提示）",
                 "notes": ["先手E拉满怒气"], "skill_order": "Q > E > W",
                 "summoner_spells": ["mark", "flash"]},
                {"id": "902", "name": "大招流", "rating": "A",
                 "augment_groups": [{"title": "可选", "augments": [good2]}],
                 "augment_note": "", "tips": "大招流（测试）", "notes": [],
                 "skill_order": "", "summoner_spells": []},
                {"id": "903", "name": "空组套", "rating": "B",
                 "augment_groups": [{"title": "必选", "augments": [bad_name]}],
                 "augment_note": "", "tips": "", "notes": [],
                 "skill_order": "", "summoner_spells": []}],
            "linkages": [{"augments": [good1, bad_name], "rating": "S",
                          "remark": "Q可触发联动（测试）"}],
            "dropped_augment_ids": []}, ensure_ascii=False), encoding="utf-8")
        (tmp / "associations.json").write_text(_json.dumps({
            "schema": 1, "release": "r-t4", "fetched_at": "2026-11-30",
            "hero_ratings": {"暗裔剑魔": [
                {"name": good2, "rating": "A", "remark": "尖端加快叠泪"}]}},
            ensure_ascii=False), encoding="utf-8")

        strat.set_dir(tmp)
        ctx = _CC(_json.loads(_make_ctx_json(hero)), hero, kb=kb)
        cards = [good1, good2,
                 next(n for n in sorted(kb.augment_names)
                      if n not in (good1, good2))]
        rule_ranks = [{"name": n, "grade": "B", "reason": "基准档"}
                      for n in cards]
        check("fixture：ctx 带套路（假名被装载端滤掉）与联动点评",
              len(ctx.strategies) == 3
              and ctx.strategies[0]["name"] == fit_name
              and ctx.strategies[0]["augment_groups"][0]["augments"] == [good1]
              and ctx.strategies[2]["augment_groups"] == []
              and ctx.augment_notes
              and all(e["name"] in (good1, good2) for e in ctx.augment_notes),
              str([s["name"] for s in ctx.strategies]))

        # ---- ① with_fit：命中 / 不存在 / 空串 / LLMError / 薄包装 ----
        c1 = _TokClient([_json.dumps({
            "grades": [{"name": cards[0], "grade": "S", "reason": "贴合套路"}],
            "fit_strategy": fit_name})])
        res = _s1.rank_augments_with_fit(
            c1, ctx, hero, cards, [good1], ["多兰之刃"], "威胁摘要", rule_ranks)
        check("with_fit：命中套路名逐字透传",
              res["fit_strategy"] == fit_name and res["grades"]
              and res["grades"][0]["name"] == cards[0]
              and res["grades"][0]["grade"] == "S", str(res)[:120])
        u1 = c1.calls[-1]
        blk = u1[u1.index("套路参考"):]
        check("套路块带 套路名/必选组/可选组/提示/联动点评（假名不出现）",
              fit_name in u1 and f"必选：{good1}" in blk
              and f"可选：{good2}" in blk
              and "提示：对拼期卡Q斩杀线（测试提示）" in blk
              and f"{good1}(S)：Q可触发联动（测试）" in blk
              and f"{good2}(A)：尖端加快叠泪" in blk
              and bad_name not in blk, blk[:160])
        check("套路块无 %/胜率，不渲染 notes/加点/召唤师技能",
              "%" not in blk and "胜率" not in blk
              and "先手E拉满怒气" not in blk and "Q > E > W" not in blk
              and "mark" not in blk, blk[:80])
        check("with_fit：有套路块 max_tokens=320；套路块在原文描述段之前",
              c1.max_tokens_seen[-1] == 320, str(c1.max_tokens_seen))
        c_d = _TokClient([_json.dumps({
            "grades": [], "fit_strategy": fit_name})])
        _s1.rank_augments_with_fit(c_d, ctx, hero, cards, [], [], "",
                                   rule_ranks,
                                   descriptions={cards[0]: "测试描述原文"})
        u_d = c_d.calls[-1]
        check("套路块位于《本轮卡片描述》之前",
              0 <= u_d.index("套路参考") < u_d.index("本轮卡片描述"), "")

        c2 = _TokClient([_json.dumps({
            "grades": [], "fit_strategy": "不存在的套路"})])
        res2 = _s1.rank_augments_with_fit(
            c2, ctx, hero, cards, [], [], "", rule_ranks)
        check("with_fit：不存在的套路名置 None（grades 仍保规则基准）",
              res2["fit_strategy"] is None
              and [g["name"] for g in res2["grades"]] == cards, str(res2)[:120])
        c3 = _TokClient([_json.dumps({"grades": [], "fit_strategy": ""})])
        res3 = _s1.rank_augments_with_fit(
            c3, ctx, hero, cards, [], [], "", rule_ranks)
        check("with_fit：空串置 None", res3["fit_strategy"] is None, "")

        irrelevant = [n for n in sorted(kb.augment_names)
                      if n not in (good1, good2)][:3]
        c_rel = _TokClient([_json.dumps({"grades": [], "fit_strategy": fit_name})])
        rel = _s1.rank_augments_with_fit(
            c_rel, ctx, hero, irrelevant, [], [], "",
            [{"name": n, "grade": "B", "reason": "基准"} for n in irrelevant])
        check("相关性过滤：无交集套路不进 prompt 且 fit 强制 None",
              "套路参考" not in c_rel.calls[-1]
              and c_rel.max_tokens_seen[-1] == 260
              and rel["fit_strategy"] is None, str(rel)[:120])

        class _ErrClient(FakeClient):
            def chat(self, *a, **k):
                raise _LLMError("boom")

        res4 = _s1.rank_augments_with_fit(
            _ErrClient([]), ctx, hero, cards, [], [], "", rule_ranks)
        check("with_fit：LLMError 降级 {rule_ranks, fit None}",
              res4 == {"grades": rule_ranks, "fit_strategy": None},
              str(res4)[:120])

        c5 = _TokClient([_json.dumps({
            "grades": [{"name": cards[0], "grade": "S", "reason": "贴合套路"}],
            "fit_strategy": fit_name})])
        grades = _s1.rank_augments(c5, ctx, hero, cards, [], [], "", rule_ranks)
        check("rank_augments 薄包装：仍返回 list 且与 grades 一致",
              isinstance(grades, list) and grades == res["grades"],
              str(grades[:1]))

        # ---- ② 无套路 ctx：prompt/max_tokens 与接入前逐字节一致 ----
        ctx_none = _CC(_json.loads(_make_ctx_json(hero)), hero)    # 不传 kb → 双空列表
        c6 = _TokClient([_json.dumps({
            "grades": [{"name": cards[0], "grade": "S", "reason": "r"}]})])
        _s1.rank_augments_with_fit(c6, ctx_none, hero, cards, [], [], "",
                                   rule_ranks)
        u6 = c6.calls[-1]
        check("无套路 ctx：prompt 无「套路参考」「fit_strategy」，260",
              "套路参考" not in u6 and "fit_strategy" not in u6
              and c6.max_tokens_seen[-1] == 260,
              f"{c6.max_tokens_seen} {u6[:60]}")

        # ---- ③ 引擎 rank_cards 整形 {"ranks","fit"} ----
        eng, c1e, _c2e = build_ai_engine(script_s2=[_make_ctx_json(hero)])
        results = []
        eng.bind(lambda kind, payload, serial:
                 results.append((kind, payload, serial)))
        eng.start_game(hero, [hero], ["黑暗之女"])
        deadline = time.time() + 5
        while eng.cache.get() is None and time.time() < deadline:
            time.sleep(0.02)
        check("fixture：引擎 ctx 带套路", bool(eng.cache.get().strategies))

        def _wait_pay(serial, timeout=5.0):
            end = time.time() + timeout
            while time.time() < end:
                hits = [p for k, p, sr in results
                        if k == KIND_RANKS and sr == serial]
                if hits:
                    return hits[-1]
                time.sleep(0.02)
            return None

        c1e.script.append(_json.dumps({
            "grades": [{"name": cards[0], "grade": "S", "reason": "r"}],
            "fit_strategy": fit_name}))
        eng.rank_cards(hero, cards, [], [], None, serial=41)
        pay = _wait_pay(41)
        check("引擎整形：fit=必选组（假名已被滤）且 ranks 保模型档",
              pay and pay["fit"] == {"name": fit_name, "group_title": "必选",
                                     "augments": [good1],
                                     "tip": "对拼期卡Q斩杀线（测试提示）"}
              and pay["ranks"][0] == {"name": cards[0], "grade": "S",
                                      "reason": "r"}, str(pay)[:160])
        c1e.script.append(_json.dumps({"grades": [], "fit_strategy": "大招流"}))
        eng.rank_cards(hero, cards, [], [], None, serial=42)
        pay = _wait_pay(42)
        check("引擎整形：无必选组取第一组并保留真实组名",
              pay and pay["fit"] == {"name": "大招流", "group_title": "可选",
                                     "augments": [good2],
                                     "tip": "大招流（测试）"},
              str(pay and pay["fit"]))
        c1e.script.append(_json.dumps({"grades": [], "fit_strategy": "空组套"}))
        eng.rank_cards(hero, cards, [], [], None, serial=43)
        pay = _wait_pay(43)
        check("引擎整形：无组/无事实交集 → fit None（不硬拐）",
              pay and pay["fit"] is None, str(pay and pay["fit"]))
        c1e.script.append(_json.dumps({"grades": [], "fit_strategy": "不存在的套路"}))
        eng.rank_cards(hero, cards, [], [], None, serial=44)
        pay = _wait_pay(44)
        check("引擎防幻觉：fit 名不在 ctx → fit None",
              pay and pay["fit"] is None, str(pay and pay["fit"]))
        # 旧口径兼容：s1 仍返回 list → {"ranks": list, "fit": None}
        _orig_fit = _s1.rank_augments_with_fit
        _s1.rank_augments_with_fit = (
            lambda *a, **k: [{"name": cards[0], "grade": "S",
                              "reason": "旧口径"}])
        try:
            eng.rank_cards(hero, cards, [], [], None, serial=45)
            pay = _wait_pay(45)
        finally:
            _s1.rank_augments_with_fit = _orig_fit
        check("引擎兼容：旧口径 list → {ranks, fit None}",
              isinstance(pay, dict) and pay["fit"] is None
              and pay["ranks"] == [{"name": cards[0], "grade": "S",
                                    "reason": "旧口径"}], str(pay)[:120])

        # ---- ④ _augment_descs：with_source 取文本（旧 kb 退级） ----
        exp = {n: kb.augment_desc_with_source(n)[0] for n in [good1]
               if kb.augment_desc_with_source(n)[0]}
        check("_augment_descs：OCR 共识优先/官方回退（with_source 取文本）",
              _augment_descs(kb, [good1]) == (exp or None), str(exp))

        class _LegacyKB:
            def augment_desc(self, n):
                return {"旧名": "旧描述"}.get(n, "")

        check("_augment_descs：旧 kb 无 with_source 接口退 augment_desc",
              _augment_descs(_LegacyKB(), ["旧名"]) == {"旧名": "旧描述"})
        check("_augment_descs：两头皆无 → None（不编造）",
              _augment_descs(kb, [bad_name]) is None)

        # ---- ⑤ GameSession card_fit 生命周期 ----
        s = GameSession(kb, rules)
        s.on_game_start({"ally": [hero], "enemy": ["黑暗之女"],
                         "my_hero": hero, "source": "test"})
        s.on_in_progress()
        s.on_hex_ui(True)
        s.rank_augment_cards(cards)
        check("GameSession：规则基准入位且无 fit",
              s.ui_state()["card_fit"] is None and len(s.card_ranks) == 3, "")
        changed = [dict(r, grade=("A" if r["grade"] != "A" else "S"))
                   for r in s.card_ranks]
        fit_obj = {"name": fit_name, "group_title": "必选",
                   "augments": [good1],
                   "tip": "对拼期卡Q斩杀线（测试提示）"}
        s._on_engine_result(KIND_RANKS,
                            {"ranks": changed, "fit": dict(fit_obj)},
                            s._card_serial)
        st = s.ui_state()
        check("GameSession：dict 回包 → ranks+fit 入位",
              st["card_ranks"] == changed and st["card_fit"] == fit_obj,
              str(st["card_fit"]))
        his = [t for _, k, t in s.history["decision"] if k == "card_ranks"]
        n_his = len(his)
        check("GameSession：复盘行带朋友式套路短评",
              his and format_fit_line(fit_obj) in his[-1],
              his[-1] if his else "")
        s._on_engine_result(KIND_RANKS,
                            {"ranks": [dict(r, grade="C") for r in changed],
                             "fit": {"name": "另一套", "augments": []}},
                            s._card_serial + 9)
        st = s.ui_state()
        check("GameSession：serial 不匹配的迟到回包不写入",
              st["card_fit"] == fit_obj and st["card_ranks"] == changed
              and len([1 for _, k, _t in s.history["decision"]
                       if k == "card_ranks"]) == n_his, str(st["card_fit"]))
        s._on_engine_result(KIND_RANKS,
                            {"ranks": [dict(r) for r in changed],
                             "fit": {"name": "大招流", "group_title": "可选",
                                     "augments": [good2], "tip": "大招流（测试）"}},
                            s._card_serial)
        st = s.ui_state()
        check("GameSession：同结论精修不重写评级但 fit 刷新",
              st["card_ranks"] == changed
              and st["card_fit"] == {"name": "大招流", "group_title": "可选",
                                     "augments": [good2],
                                     "tip": "大招流（测试）"}
              and len([1 for _, k, _t in s.history["decision"]
                       if k == "card_ranks"]) == n_his, str(st["card_fit"]))
        changed2 = [dict(r, grade=("B" if r["grade"] != "B" else "C"))
                    for r in changed]
        s._on_engine_result(KIND_RANKS, changed2, s._card_serial)
        st = s.ui_state()
        check("GameSession：旧 list 回包仍正常应用且 card_fit=None",
              st["card_ranks"] == changed2 and st["card_fit"] is None,
              str(st["card_fit"]))
        s.rank_augment_cards(cards)
        check("GameSession：新一轮评级先清 card_fit（等 AI 回包）",
              s.ui_state()["card_fit"] is None, "")
        s.card_ranks_pending = True
        s._on_engine_result(KIND_RANKS, None, s._card_serial)
        st = s.ui_state()
        check("GameSession：None 失败信号清等待态且 fit 不残留",
              st["card_ranks_pending"] is False and st["card_fit"] is None, "")
        s._on_engine_result(KIND_RANKS,
                            {"ranks": changed, "fit": dict(fit_obj)},
                            s._card_serial)
        s.on_hex_reroll()
        check("GameSession：reroll 清 card_fit",
              s.ui_state()["card_fit"] is None, "")
        s._on_engine_result(KIND_RANKS,
                            {"ranks": changed, "fit": dict(fit_obj)},
                            s._card_serial)
        s.clear_card_ranks()
        check("GameSession：clear_card_ranks 清 card_fit",
              s.ui_state()["card_fit"] is None, "")

        # ---- ⑥ overlay：_fit_line 三态 + 内容签名敏感度 ----
        check("_fit_line：必选/非必选/无提示/None/空 dict",
              _fitline({"name": fit_name, "group_title": "必选",
                        "augments": [good1, good2], "tip": "卡Q斩杀线"})
              == f"可以顺「{fit_name}」玩：卡Q斩杀线（核心：{good1}、{good2}）"
              and _fitline({"name": fit_name, "group_title": "可选",
                            "augments": [good2], "tip": ""})
              == f"可以顺「{fit_name}」玩（可配：{good2}）"
              and _fitline({"name": fit_name, "augments": []})
              == f"可以顺「{fit_name}」玩"
              and _fitline(None) == "" and _fitline({}) == "",
              _fitline({"name": fit_name, "group_title": "必选",
                        "augments": [good1], "tip": "卡Q斩杀线"}))
        base_state = {"card_ranks": [{"grade": "S", "name": "甲", "reason": "r"}],
                      "card_fit": {"name": fit_name, "group_title": "必选",
                                   "augments": [good1], "tip": "卡Q斩杀线"}}
        alt_state = dict(base_state,
                         card_fit={"name": "另一套", "group_title": "可选",
                                   "augments": [good2], "tip": "另一套提示"})
        tip_state = dict(base_state,
                         card_fit={"name": fit_name, "group_title": "必选",
                                   "augments": [good1], "tip": "新的短评"})
        same_state = dict(base_state,
                          card_fit={"name": fit_name, "group_title": "必选",
                                    "augments": [good1], "tip": "卡Q斩杀线"})
        check("签名：card_fit 名称/组/短评变化 → 签名不同；相同 → 一致",
              _sig(base_state) != _sig(alt_state)
              and _sig(base_state) != _sig(tip_state)
              and _sig(base_state) == _sig(same_state))
        check("签名：无 fit 与空 fit 占位形状一致（可比）",
              _sig(dict(base_state, card_fit=None))
              == _sig(dict(base_state, card_fit={})))
    finally:
        # 切回冒烟套路基线目录（套路接入案 20261130：不 reset 回真实缓存）
        strat.set_dir(_SMOKE_STRAT_DIR)


def test_strategies_refresh_chain_and_desc_fallback():
    """套路接入收尾回归（套路接入案 20261130）：刷新链入链 + 卡面描述库
    缓存兜底改带来源接口 + System1 描述段标题随来源实况更新 + README 关键
    文案。①刷新任务体 jobs 含 fetch_strategies.py，且次序
    fetch_hero_augments < fetch_strategies < gen_champ_profile（后者把套路
    源里启用的海克斯并入白名单，必须排在其后）；②_desc_fetcher 兜底支经
    augment_desc_with_source 取文本且不写回（_accept_desc 仍只在 OCR 分支，
    官方描述绝不进 OCR 共识库）；③System1 卡片描述段新标题提到 OCR 与
    官方目录；④README 含 STRATEGY_PAYLOAD_KEY / hex.ldmoce.top / 贴合套路
    三处关键文本。沿用读源码文本断言的既有写法（不执行 app 主流程）。"""
    print("\n[29] 套路接入收尾：刷新链入链 + 描述兜底带来源 + 标题/README")
    root = Path(__file__).resolve().parent.parent

    # ---- ① 刷新链：fetch_strategies 入链，次序在 gen_champ_profile 之前 ----
    app_src = (root / "app.py").read_text(encoding="utf-8")
    body = app_src[app_src.index("def _run_data_refresh")
                   :app_src.index("def _start_data_refresh")]
    jobs_block = body[body.index("jobs = ["):]
    jobs_block = jobs_block[:jobs_block.index("]]") + 2]
    check("刷新链入链 fetch_strategies（套路数据源）",
          "fetch_strategies" in jobs_block, jobs_block)
    check("刷新链次序：fetch_hero_augments < fetch_strategies < "
          "gen_champ_profile（套路源启用的海克斯并入白名单须在 gen 派生前）",
          jobs_block.index("fetch_hero_augments")
          < jobs_block.index("fetch_strategies")
          < jobs_block.index("gen_champ_profile"), jobs_block)

    # ---- ② 描述兜底：带来源接口 + 写回路径不变（_accept_desc 只在 OCR 支）----
    fn = app_src[app_src.index("def _desc_fetcher")
                 :app_src.index("ranks = session.rank_augment_cards")]
    check("描述兜底支改经 augment_desc_with_source 取文本",
          "augment_desc_with_source" in fn, fn[-300:])
    src_lines = [ln for ln in fn.splitlines()
                 if "augment_desc_with_source" in ln]
    check("含 augment_desc_with_source 的语句不含 _accept_desc"
          "（兜底文本只进 prompt 不写回）",
          len(src_lines) == 1 and "_accept_desc" not in src_lines[0],
          str(src_lines))
    accept_lines = [ln for ln in fn.splitlines() if "_accept_desc(" in ln]
    check("_accept_desc 仍只在 OCR 分支（写回路径不变）",
          len(accept_lines) == 1
          and fn.index("_accept_desc(") < fn.index("augment_desc_with_source"),
          str(accept_lines))

    # ---- ③ System1 卡片描述段标题：来源实况（OCR 直出优先 + 库内兜底）----
    s1_src = (root / "hexa" / "ai" / "system1.py").read_text(encoding="utf-8")
    check("System1 卡片描述段新标题提到 OCR 与官方目录",
          "本轮卡片描述" in s1_src and "OCR" in s1_src and "官方目录" in s1_src
          and "本轮卡片原文描述" not in s1_src, s1_src[s1_src.index("本轮卡片描述"):][:80])

    # ---- ④ README：套路数据源/口令/界面文案关键文本 ----
    readme = (root / "README.md").read_text(encoding="utf-8")
    check("README 含 STRATEGY_PAYLOAD_KEY / hex.ldmoce.top / 朋友式套路提示",
          "STRATEGY_PAYLOAD_KEY" in readme and "hex.ldmoce.top" in readme
          and "可以顺" in readme)


def _write_haidou_fixture(tmp) -> dict:
    """海斗出装夹具（海斗为主案 20261207，[30]/[31] 两节共用）：写临时目录。

    夹具英雄取 data/champions.json 真实存在的英雄（回退英雄可与「无海斗
    缓存」的模块级 kb 逐字段对比）：
    - 疾风剑豪 yasuo：2 流派（暴击流 50000 / 法术流 20000）→ 海斗为主。
      暴击流出门 4×长剑重复件、鞋标 routeBoots、常配海克斯三档（假名与
      查无 id 跳过）；winRate/pickRate 原样放夹具里，装载必须剥离。
    - 寒冰射手 ashe：1 流派、不在特玩 index → 默认数据回退 OP.GG。
    - 迅捷斥候 teemo：1 流派但在特玩 index → 海斗为主；特玩必备海克斯
      真名（混 1 假名被滤）、推荐出装真实 DD 装备名（混 1 假名被滤）。
    - 黑暗之女 annie：英雄文件坏 JSON → 回退且不崩构造。
    - 九尾妖狐 ahri：唯一流派核心全非法 → 整套丢弃 → 无合法流派回退。
    - 皎月女神 diana：2 流派同一套出门（去重后仅 1 组）+ 平票核心 →
      海斗主源（[31] 出门兜底补足与 path 平票口径断言用）。
    返回真名/假名清单（good1..good5 / prio_pool / fake_aug / fake_aug2 /
    fake_item），供两节断言取用。
    """
    import json as _json
    names = sorted(kb.augment_names)
    good1, good2, good3, good4, good5 = names[:5]
    prio_pool = names[5:14]          # 9 个真名：过滤 1 假名后剩 8，吃满 ≤8 上限
    fake_aug = "海斗不在白名单的假海克斯甲"
    fake_aug2 = "海斗不在白名单的假海克斯乙"
    fake_item = "海斗不存在的假装备甲"

    def _dump(rel, obj):
        path = tmp / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_json.dumps(obj, ensure_ascii=False), encoding="utf-8")

    def _e(name, source=None):
        entry = {"id": 1, "name": name}
        if source is not None:
            entry["source"] = source
        return entry

    _dump("index.json", {
        "schemaVersion": 1,
        "site": {"title": "海斗一图流", "version": "16.99",
                 "dataDate": "2026-12-06", "guideCount": 6},
        "guides": [
            {"id": 1, "slug": "yasuo", "riotId": "Yasuo", "name": "亚索",
             "title": "疾风剑豪"},
            {"id": 2, "slug": "ashe", "riotId": "Ashe", "name": "艾希",
             "title": "寒冰射手"},
            {"id": 3, "slug": "teemo", "riotId": "Teemo", "name": "提莫",
             "title": "迅捷斥候"},
            {"id": 4, "slug": "annie", "riotId": "Annie", "name": "安妮",
             "title": "黑暗之女"},
            {"id": 5, "slug": "ahri", "riotId": "Ahri", "name": "阿狸",
             "title": "九尾妖狐"},
            {"id": 6, "slug": "diana", "riotId": "Diana", "name": "黛安娜",
             "title": "皎月女神"},
        ],
        "_fetched_at": "2026-12-07",
    })
    _dump("special_plays/index.json", {
        "schemaVersion": 1, "designVersion": "v0.1.0",
        "heroCount": 2, "methodCount": 2,
        "entries": [
            {"slug": "teemo", "entrySubtitle": "平A流提莫", "methodCount": 1},
            {"slug": "ahri", "entrySubtitle": "假核心九尾", "methodCount": 1},
        ]})
    _dump("resources/augments.json", {
        "9001": {"id": 9001, "name": good1, "rarity": "prismatic", "icon": ""},
        "9002": {"id": 9002, "name": good2, "rarity": "gold", "icon": ""},
        "9003": {"id": 9003, "name": good3, "rarity": "silver", "icon": ""},
        "9004": {"id": 9004, "name": good4, "rarity": "gold", "icon": ""},
        "9005": {"id": 9005, "name": good5, "rarity": "prismatic", "icon": ""},
        "9006": {"id": 9006, "name": fake_aug, "rarity": "prismatic", "icon": ""},
    })
    # 甲（疾风剑豪/yasuo）：2 流派 → 海斗为主；暴击流出门装 4×长剑重复件，
    # 鞋标 routeBoots；winRate/pickRate 原样放在夹具里，装载必须剥离
    _dump("heroes/yasuo.json", {
        "schemaVersion": 1,
        "hero": {"id": 157, "slug": "yasuo", "riotId": "Yasuo", "name": "亚索",
                 "title": "疾风剑豪", "aliases": [], "roles": [],
                 "abilities": [
                     {"key": "Q", "name": "斩钢闪", "description": "", "icon": ""},
                     {"key": "W", "name": "风之障壁", "description": "", "icon": ""},
                     {"key": "E", "name": "踏前斩", "description": "", "icon": ""},
                     {"key": "R", "name": "狂风绝息斩", "description": "", "icon": ""}]},
        "ranking": {}, "build": {}, "defaultBuildKey": "crit",
        "builds": [
            {"key": "crit", "name": "暴击流", "sampleCount": 50000,
             "lowSampleWarning": False, "pickRate": 0.5, "winRate": 0.5,
             "coreProfile": {"itemIds": [1, 2, 3]}, "starter": {},
             "skillOrder": "Q>W>E", "estimated": None,
             "items": {
                 "starter": [_e("长剑"), _e("长剑"), _e("长剑"), _e("长剑")],
                 "core": [_e("无尽之刃", "coreProfile"), _e("饮血剑", "coreProfile"),
                          _e("收集者", "coreProfile")],
                 "recommended": [_e("无尽之刃", "coreProfile"), _e("饮血剑", "coreProfile"),
                                 _e("收集者", "coreProfile"), _e("疾行之靴", "routeBoots"),
                                 _e("守护天使", "routeLater"), _e("裂隙制造者", "routeLater")]},
             "augments": {"prismatic": []},
             "augmentScores": {"segment": "all", "minGames": 300, "flowMin": 100,
                               "prismatic": [{"id": 9003, "rank": 3},
                                             {"id": 9001, "rank": 1},
                                             {"id": 9006, "rank": 2},
                                             {"id": 9002, "rank": 4}],
                               "gold": [{"id": 9999, "rank": 1},
                                        {"id": 9004, "rank": 2}],
                               "silver": [{"id": 9005, "rank": 1}]}},
            {"key": "ap", "name": "法术流", "sampleCount": 20000,
             "skillOrder": "Q>E>W",
             "items": {
                 "starter": [_e("遗失的章节")],
                 "core": [_e("卢登的回声", "coreProfile"), _e("影焰", "coreProfile"),
                          _e("灭世者的死亡之帽", "coreProfile")],
                 "recommended": [_e("卢登的回声", "coreProfile"), _e("影焰", "coreProfile"),
                                 _e("灭世者的死亡之帽", "coreProfile"),
                                 _e("法师之靴", "routeBoots"),
                                 _e("虚空之杖", "routeLater")]},
             "augmentScores": {"prismatic": [{"id": 9002, "rank": 1}],
                               "gold": [], "silver": []}},
        ],
        "summonerSpells": [], "skillOrder": "Q>W>E", "items": {},
        "augments": {}, "gameplay": {}, "legacy": {},
    })
    # 乙（寒冰射手/ashe）：1 流派、不在特玩 index → 默认数据回退 OP.GG
    _dump("heroes/ashe.json", {
        "schemaVersion": 1,
        "hero": {"id": 22, "slug": "ashe", "riotId": "Ashe", "name": "艾希",
                 "title": "寒冰射手", "aliases": [], "roles": [], "abilities": []},
        "ranking": {}, "build": {}, "defaultBuildKey": "crit",
        "builds": [{"key": "crit", "name": "暴击流", "sampleCount": 20000,
                    "skillOrder": "Q>W>E",
                    "items": {"starter": [_e("多兰之刃")],
                              "core": [_e("无尽之刃", "coreProfile"),
                                       _e("饮血剑", "coreProfile"),
                                       _e("守护天使", "coreProfile")],
                              "recommended": [_e("无尽之刃", "coreProfile"),
                                              _e("饮血剑", "coreProfile"),
                                              _e("守护天使", "coreProfile"),
                                              _e("狂徒铠甲", "routeLater")]},
                    "augmentScores": {"prismatic": [{"id": 9001, "rank": 1}],
                                      "gold": [], "silver": []}}],
        "summonerSpells": [], "skillOrder": "Q>W>E", "items": {},
        "augments": {}, "gameplay": {}, "legacy": {},
    })
    # 丙（迅捷斥候/teemo）：1 流派但在特玩 index → 海斗为主；推荐出装与
    # 特玩清单里混非法名，装载必须过滤
    _dump("heroes/teemo.json", {
        "schemaVersion": 1,
        "hero": {"id": 17, "slug": "teemo", "riotId": "Teemo", "name": "提莫",
                 "title": "迅捷斥候", "aliases": [], "roles": [], "abilities": []},
        "ranking": {}, "build": {}, "defaultBuildKey": "on_hit",
        "builds": [{"key": "on_hit", "name": "攻速特效流", "sampleCount": 30000,
                    "skillOrder": "E>Q>W",
                    "items": {"starter": [_e("多兰之戒")],
                              "core": [_e("纳什之牙", "coreProfile"),
                                       _e("卢登的回声", "coreProfile"),
                                       _e("灭世者的死亡之帽", "coreProfile")],
                              "recommended": [_e("纳什之牙", "coreProfile"),
                                              _e("卢登的回声", "coreProfile"),
                                              _e("灭世者的死亡之帽", "coreProfile"),
                                              _e("法师之靴", "routeBoots"),
                                              _e(fake_item, "routeLater"),
                                              _e("虚空之杖", "routeLater")]},
                    "augmentScores": {"prismatic": [{"id": 9001, "rank": 1}],
                                      "gold": [], "silver": []}}],
        "summonerSpells": [], "skillOrder": "E>Q>W", "items": {},
        "augments": {}, "gameplay": {}, "legacy": {},
    })
    _dump("special_plays/teemo.json", {
        "schemaVersion": 1, "designVersion": "v0.1.0",
        "hero": {"id": 17, "slug": "teemo", "name": "提莫", "title": "迅捷斥候"},
        "entrySubtitle": "平A流提莫", "status": "confirmed",
        "categories": [{"id": "confirmed-special", "label": "特殊玩法",
                        "methods": [{"id": "method-01", "name": "平A流提莫",
                                     "tabLabel": "平A流提莫",
                                     "summary": "特效流打法说明",
                                     "requiredAugments": [good1, fake_aug2],
                                     "priorityAugments": prio_pool + [fake_aug2],
                                     "recommendedItems": ["纳什之牙", fake_item,
                                                          "虚空之杖"]}]}]})
    # 丁（黑暗之女/annie）：英雄文件坏 JSON → 回退，构造不抛异常
    (tmp / "heroes" / "annie.json").write_text("{oops corrupt", encoding="utf-8")
    # 戊（九尾妖狐/ahri）：1 流派核心全非法 → 整套丢弃 → 无合法流派 → 回退
    _dump("heroes/ahri.json", {
        "schemaVersion": 1,
        "hero": {"id": 103, "slug": "ahri", "riotId": "Ahri", "name": "阿狸",
                 "title": "九尾妖狐", "aliases": [], "roles": [], "abilities": []},
        "ranking": {}, "build": {}, "defaultBuildKey": "burst",
        "builds": [{"key": "burst", "name": "爆发流", "sampleCount": 10000,
                    "skillOrder": "Q>W>E",
                    "items": {"starter": [_e("布甲")],
                              "core": [_e("海斗假核心甲", "coreProfile"),
                                       _e("海斗假核心乙", "coreProfile"),
                                       _e("海斗假核心丙", "coreProfile")],
                              "recommended": [_e("海斗假核心甲", "coreProfile"),
                                              _e("海斗假核心乙", "coreProfile"),
                                              _e("海斗假核心丙", "coreProfile"),
                                              _e("法师之靴", "routeBoots")]},
                    "augmentScores": {"prismatic": [{"id": 9001, "rank": 1}],
                                      "gold": [], "silver": []}}],
        "summonerSpells": [], "skillOrder": "Q>W>E", "items": {},
        "augments": {}, "gameplay": {}, "legacy": {},
    })
    # 己（皎月女神/diana）：2 流派同一套出门（去重后仅 1 组）→ 海斗主源，
    # T3 CR 修复案的出门兜底与 path 平票口径断言用；流派 1 核心
    # [红水晶(坦), 卢登的回声(法), 法师之靴(无倾向)] 平票——插入序计票
    # 取 tank（与锚门同口径；旧预置 dict 口径平票恒取 ap）
    _dump("heroes/diana.json", {
        "schemaVersion": 1,
        "hero": {"id": 131, "slug": "diana", "riotId": "Diana",
                 "name": "黛安娜", "title": "皎月女神", "aliases": [],
                 "roles": [], "abilities": []},
        "ranking": {}, "build": {}, "defaultBuildKey": "voting",
        "builds": [
            {"key": "voting", "name": "平票流", "sampleCount": 30000,
             "skillOrder": "Q>W>E",
             "items": {"starter": [_e("长剑")],
                       "core": [_e("红水晶", "coreProfile"),
                                _e("卢登的回声", "coreProfile"),
                                _e("法师之靴", "coreProfile")],
                       "recommended": [_e("红水晶", "coreProfile"),
                                       _e("卢登的回声", "coreProfile"),
                                       _e("法师之靴", "routeBoots"),
                                       _e("虚空之杖", "routeLater")]},
             "augmentScores": {"prismatic": [{"id": 9001, "rank": 1}],
                               "gold": [], "silver": []}},
            {"key": "std", "name": "标准流", "sampleCount": 8000,
             "skillOrder": "Q>E>W",
             "items": {"starter": [_e("长剑")],
                       "core": [_e("卢登的回声", "coreProfile"),
                                _e("影焰", "coreProfile"),
                                _e("灭世者的死亡之帽", "coreProfile")],
                       "recommended": [_e("卢登的回声", "coreProfile"),
                                       _e("影焰", "coreProfile"),
                                       _e("灭世者的死亡之帽", "coreProfile"),
                                       _e("法师之靴", "routeBoots")]},
             "augmentScores": {"prismatic": [{"id": 9001, "rank": 1}],
                               "gold": [], "silver": []}}],
        "summonerSpells": [], "skillOrder": "Q>W>E", "items": {},
        "augments": {}, "gameplay": {}, "legacy": {},
    })
    return {"good1": good1, "good2": good2, "good3": good3, "good4": good4,
            "good5": good5, "prio_pool": prio_pool, "fake_aug": fake_aug,
            "fake_aug2": fake_aug2, "fake_item": fake_item}


def test_haidou_build_source():
    """海斗出装主源（海斗为主案 20261207，docstring 覆盖清单第 26 条）：
    临时目录夹具（_write_haidou_fixture 两节共用；夹具英雄取
    data/champions.json 真实存在的英雄，回退英雄可与「无海斗缓存」的
    模块级 kb 逐字段对比）——
    ①加载器本体：available/version/special_play_slugs/is_primary 口径
      （≥2 流派或有特玩页；单流派且无特玩=默认数据回退 OP.GG，用户拍板）；
    ②kb 叠加装载：甲（2 流派，出门装 4×长剑重复件 + routeBoots 鞋）海斗
      为主——core_builds 样本量降序且组内=items.core 序 / 出门装重复件
      保留+流派序去重+sources 对齐 / boots 取 routeBoots / skill_priority
      由默认流派 "Q>W>E" 推导「主Q副W」/ 常配海克斯 rank 升序取 4、经
      resources/augments.json 解析名并过白名单（假名与查无 id 跳过）；
    ③丙（1 流派但在特玩 index）：特玩必备海克斯过白名单 / 常配过滤假名后
      吃满 ≤8 上限 / 推荐出装剔除非法装备名 / flow.items 剔除非法件；
    ④回退：乙（单流派无特玩）与无缓存取数逐字段一致；丁（坏 JSON 英雄
      文件）不崩构造；戊（唯一流派核心全非法整套丢弃→无合法流派）回退；
    ⑤builds_patch/builds_fetched 仍只反映 OP.GG；版本字段取夹具；计数
      正确；归一化结果递归无胜率/选取率键；set_dir(空目录) 重建后全部
      build_source 为空且取数与无缓存一致。结束 finally 切回冒烟海斗
      基线目录（海斗为主案 20261207：不 reset 回真实缓存目录）。"""
    print("\n[30] 海斗出装主源（海斗为主案 20261207，覆盖清单第 26 条）")
    import tempfile

    from hexa.knowledge import haidou as hd
    from hexa.knowledge.kb import KnowledgeBase as _KB

    tmp = Path(tempfile.mkdtemp(prefix="smoke_haidou_"))
    fx = _write_haidou_fixture(tmp)
    good1, good2, good3, good4, good5 = (fx["good1"], fx["good2"],
                                         fx["good3"], fx["good4"], fx["good5"])
    prio_pool = fx["prio_pool"]

    # 模块级 kb 构造于海斗隔离基线（空目录）＝「无海斗缓存」参照
    base = {
        "ashe_build": kb.build_for("寒冰射手"),
        "ashe_pool": kb.core_item_pool("寒冰射手"),
        "ashe_starters": kb.starter_combos("寒冰射手"),
        "ashe_skill": kb.skill_advice("寒冰射手"),
        "annie_build": kb.build_for("黑暗之女"),
        "ahri_build": kb.build_for("九尾妖狐"),
        "patch": kb.builds_patch,
        "fetched": kb.builds_fetched,
    }
    hd.reset_stats()
    try:
        hd.set_dir(tmp)
        kb_h = _KB()

        # ---- ① 加载器本体 ----
        check("加载器：available/version 读夹具 index（含 _fetched_at）",
              hd.available() and hd.version() == {"version": "16.99",
                                                  "data_date": "2026-12-06",
                                                  "fetched_at": "2026-12-07"},
              str(hd.version()))
        check("加载器：special_play_slugs 读特玩 index",
              hd.special_play_slugs() == {"teemo", "ahri"},
              str(hd.special_play_slugs()))
        check("加载器：is_primary 口径（≥2 流派或有特玩页；单流派无特玩=默认数据）",
              hd.is_primary({"builds": [{}, {}]}, False)
              and hd.is_primary({"builds": [{}]}, True)
              and not hd.is_primary({"builds": [{}]}, False)
              and not hd.is_primary({}, False))
        check("加载器：slug 不在 index → build_facts None",
              hd.build_facts("nunu", kb.valid_item, kb.valid_augment) is None)

        # ---- ② 甲：海斗为主，归一化事实 ----
        check("装载：甲（2 流派）海斗为主 + 标签",
              kb_h.build_source("疾风剑豪") == "haidou"
              and kb_h.build_source_label("疾风剑豪") == "海斗",
              kb_h.build_source("疾风剑豪"))
        facts = kb_h.haidou_facts("疾风剑豪")
        check("归一化：来源/版本/日期/键名齐全（builds 键内同引用）",
              facts is not None
              and facts.get("source") == "haidou"
              and facts.get("patch") == "16.99"
              and facts.get("fetched_at") == "2026-12-06"
              and facts.get("hero_cn") == "疾风剑豪"
              and facts.get("slug") == "yasuo"
              and kb_h.build_for("疾风剑豪") is facts,
              str(facts)[:160] if facts else "")
        check("归一化：core_builds 样本量降序且组内=items.core 顺序",
              facts is not None
              and facts.get("core_builds") == [["无尽之刃", "饮血剑", "收集者"],
                                               ["卢登的回声", "影焰",
                                                "灭世者的死亡之帽"]],
              str((facts or {}).get("core_builds")))
        check("归一化：出门装重复件保留 + 流派序去重 + sources 对齐流派名",
              facts is not None
              and facts.get("starter_items") == [["长剑", "长剑", "长剑", "长剑"],
                                                 ["遗失的章节"]]
              and facts.get("starter_sources") == ["暴击流", "法术流"],
              str((facts or {}).get("starter_items")))
        check("归一化：boots 取 routeBoots 件并按流派序去重",
              facts is not None
              and facts.get("boots") == [["疾行之靴"], ["法师之靴"]],
              str((facts or {}).get("boots")))
        advice = kb_h.skill_advice("疾风剑豪")
        check("归一化：skill_priority 由默认流派 Q>W>E 推导主Q副W + 技能名",
              advice["priority"] == "主Q副W" and advice["order"] == []
              and advice["names"] == {"Q": "斩钢闪", "W": "风之障壁",
                                      "E": "踏前斩", "R": "狂风绝息斩"},
              str(advice))
        flows = (facts or {}).get("flows") or []
        check("归一化：flows 样本量降序 + 形状齐全（重复出门装保留在内）",
              len(flows) == 2
              and flows[0]["key"] == "crit" and flows[0]["name"] == "暴击流"
              and flows[0]["sample_count"] == 50000
              and flows[0]["estimated"] is False
              and flows[0]["items"] == ["无尽之刃", "饮血剑", "收集者",
                                        "疾行之靴", "守护天使", "裂隙制造者"]
              and flows[0]["starter"] == ["长剑", "长剑", "长剑", "长剑"]
              and flows[0]["skill_order"] == "Q>W>E"
              and flows[1]["key"] == "ap" and flows[1]["sample_count"] == 20000
              and flows[1]["starter"] == ["遗失的章节"],
              str(flows)[:300])
        check("归一化：常配海克斯 rank 升序取 4、resources 解析名、过白名单"
              "（假名与查无 id 跳过）",
              flows and flows[0]["augments"] == {"prismatic": [good1, good3, good2],
                                                 "gold": [good4],
                                                 "silver": [good5]}
              and flows[1]["augments"] == {"prismatic": [good2],
                                           "gold": [], "silver": []},
              str(flows[0]["augments"]) if flows else "")

        # ---- ③ 丙：特玩过滤 ----
        tfacts = kb_h.haidou_facts("迅捷斥候")
        check("装载：丙（1 流派 + 特玩页）海斗为主",
              kb_h.build_source("迅捷斥候") == "haidou" and tfacts is not None,
              kb_h.build_source("迅捷斥候"))
        sp = (tfacts or {}).get("special_plays") or []
        check("特玩：保持站点顺序 + 必备海克斯过白名单",
              len(sp) == 1 and sp[0]["name"] == "平A流提莫"
              and sp[0]["summary"] == "特效流打法说明"
              and sp[0]["required_augments"] == [good1], str(sp))
        check("特玩：常配海克斯过滤假名后吃满 ≤8 上限",
              bool(sp) and sp[0]["priority_augments"] == prio_pool[:8],
              str(sp[0]["priority_augments"]) if sp else "")
        check("特玩：推荐出装剔除非法装备名",
              bool(sp) and sp[0]["recommended_items"] == ["纳什之牙", "虚空之杖"],
              str(sp[0]["recommended_items"]) if sp else "")
        check("归一化：flow.items 剔除非法件后余 5（core 3 件合法不弃流派）",
              tfacts is not None
              and tfacts["flows"][0]["items"] == ["纳什之牙", "卢登的回声",
                                                  "灭世者的死亡之帽", "法师之靴",
                                                  "虚空之杖"],
              str(tfacts["flows"][0]["items"]) if tfacts else "")

        # ---- ④ 回退路径 ----
        check("装载：乙（单流派无特玩=默认数据）回退 OP.GG 且取数与无缓存逐字段一致",
              kb_h.build_source("寒冰射手") == "opgg"
              and kb_h.build_source_label("寒冰射手") == "OP.GG"
              and kb_h.build_for("寒冰射手") == base["ashe_build"]
              and kb_h.core_item_pool("寒冰射手") == base["ashe_pool"]
              and kb_h.starter_combos("寒冰射手") == base["ashe_starters"]
              and kb_h.skill_advice("寒冰射手") == base["ashe_skill"],
              kb_h.build_source("寒冰射手"))
        check("装载：丁（坏 JSON 英雄文件）不崩构造且回退 OP.GG",
              kb_h.build_source("黑暗之女") == "opgg"
              and kb_h.build_for("黑暗之女") == base["annie_build"],
              kb_h.build_source("黑暗之女"))
        check("装载：戊（唯一流派核心全非法整套丢弃→无合法流派）回退 OP.GG",
              kb_h.build_source("九尾妖狐") == "opgg"
              and kb_h.build_for("九尾妖狐") == base["ahri_build"]
              and kb_h.haidou_facts("九尾妖狐") is None,
              kb_h.build_source("九尾妖狐"))

        # ---- ⑤ 版本/计数/合规 ----
        check("装载：builds_patch/builds_fetched 仍只反映 OP.GG（不变成夹具版本）",
              kb_h.builds_patch == base["patch"]
              and kb_h.builds_fetched == base["fetched"],
              f"{kb_h.builds_patch}/{kb_h.builds_fetched}")
        check("装载：版本三元组取夹具 + 主源/回退计数正确（primary=3, fallback=3）",
              kb_h.haidou_version == "16.99"
              and kb_h.haidou_data_date == "2026-12-06"
              and kb_h.haidou_fetched_at == "2026-12-07"
              and kb_h.haidou_counts == {"primary": 3, "fallback": 3},
              str(kb_h.haidou_counts))

        def _has_rate_key(obj):
            # 合规红线：归一化结果任何层级不得出现胜率/选取率/流向差键
            if isinstance(obj, dict):
                return any(any(b in str(k).lower() for b in
                               ("winrate", "pickrate", "flowdelta"))
                           or _has_rate_key(v) for k, v in obj.items())
            if isinstance(obj, list):
                return any(_has_rate_key(x) for x in obj)
            return False

        check("合规：归一化结果递归无 winRate/pickRate/flowDelta 等键"
              "（夹具原样带 0.5，装载须剥离）",
              all(not _has_rate_key(f) for f in kb_h.haidou.values()))
        stats = hd.validation_stats()
        check("装载：名字校验丢弃计数与夹具设计一致（装备 5 / 海克斯 3；"
              "查无 id 无名字可校验不计）",
              stats == {"items": 5, "augments": 3}, str(stats))

        # ---- 无缓存重建：与现状一致 ----
        hd.set_dir(Path(tempfile.mkdtemp(prefix="smoke_haidou_empty_")))
        kb_none = _KB()
        heroes5 = ("疾风剑豪", "寒冰射手", "迅捷斥候", "黑暗之女", "九尾妖狐")
        check("无缓存：无英雄标海斗源（有 OP.GG 出装者为 opgg，来源不残留）"
              " + 计数/版本归零 + 乙取数与无缓存一致",
              all(kb_none.build_source(h) == "opgg" for h in heroes5)
              and kb_none.build_source_label("疾风剑豪") == "OP.GG"
              and kb_none.haidou_counts == {"primary": 0, "fallback": 0}
              and kb_none.haidou_version == "" and kb_none.haidou_data_date == ""
              and kb_none.haidou_fetched_at == ""
              and kb_none.haidou_facts("疾风剑豪") is None
              and kb_none.build_for("寒冰射手") == base["ashe_build"]
              and kb_none.core_item_pool("寒冰射手") == base["ashe_pool"]
              and kb_none.starter_combos("寒冰射手") == base["ashe_starters"]
              and kb_none.skill_advice("寒冰射手") == base["ashe_skill"])
    finally:
        # 海斗为主案 20261207：切回冒烟海斗基线目录而非 reset()——后者会
        # 回到真实缓存目录，重新引入「本机有没有缓存」的机器差异
        hd.set_dir(_SMOKE_HAIDOU_DIR)


def test_haidou_system2_facts():
    """海斗接入 System2 + 规则引擎来源文案（海斗为主案 20261207，覆盖清单
    第 26 条）：共用 _write_haidou_fixture 夹具（临时目录注入，结束 finally
    切回冒烟海斗基线）——
    ①《海斗出装事实》块：来源行/流派名/常配海克斯/特玩名与必备齐全、无
      胜率选取率、重复出门件「名×n」、估算流派「站方标注估算」、超过 5 套
      流派只列 5 套、空段省略（_FactsKB 代理注入估算/超量事实）；
    ②回退英雄：_fmt_builds 输出与「无海斗缓存」逐字节相同，system prompt
      不拼 HAIDOU_LINK_RULE；海斗为主英雄 system prompt 拼铁律 7；
    ③generate 端到端（FakeClient canned 合法 ctx）：海斗为主 source=ai、
      user prompt 含《海斗出装事实》与「数据版本：海斗 16.99」；回退英雄
      仍《OP.GG 数据》标题；
    ④锚门（validate_and_clean）：前三件=流派核心三件 → 保留；前三件取自
      同一套特殊玩法推荐出装 → 放行（代理注入特玩事实）；混入锚外装备
      （锚池外且不属同一套特玩）→ 整条丢弃；全弃 → LLMError 且文案为
      中性「前三件未锚出装事实」；
    ⑤rule_context：海斗为主 builds=流派名+完整出装序（≤4 套）、opening
      when=流派名、links 置顶特玩必备海克斯；回退英雄输出与现状逐字节
      相同（名字仍 "OP.GG高频1"）；
    ⑥同源同参：同一夹具 kb 下 generate 成功路径与降级路径（空 script）
      的出装事实同源，降级 builds 名字全部来自海斗流派名；
    ⑦规则引擎文案：海斗为主下一件/出门组合理由「海斗 高频」且无 OP.GG，
      回退英雄仍「OP.GG 高频」；
    ⑧合规：海斗为主英雄完整 user prompt 无「数字%」胜率/选取率；
    ⑨CR 修复回归（20261207）：多流派同一套出门的英雄 rule_context 出门
      兜底补足 ≥2 组（第 1 组仍海斗组合）、平票核心 path 与锚门同口径
      （_vote_path 插入序计票）、rule_context 回灌 validate_and_clean
      不抛且方案保留。"""
    print("\n[31] 海斗接入 System2 + 规则引擎来源文案（海斗为主案 20261207）")
    import json as _json
    import re as _re
    import tempfile

    from hexa.ai import system2 as _s2
    from hexa.ai.client import LLMError as _LLMError
    from hexa.knowledge import haidou as hd
    from hexa.knowledge.kb import KnowledgeBase as _KB

    tmp = Path(tempfile.mkdtemp(prefix="smoke_haidou_s2_"))
    fx = _write_haidou_fixture(tmp)
    good1 = fx["good1"]
    hd_hero, fb_hero, sp_hero = "疾风剑豪", "寒冰射手", "迅捷斥候"

    class _SysCapClient(FakeClient):
        """记录 system prompt 的 FakeClient（铁律 7 拼接断言用）"""

        def __init__(self, script):
            super().__init__(script)
            self.systems = []

        def chat(self, system, user, max_tokens=None, json_mode=True,
                 purpose=""):
            self.systems.append(system)
            return super().chat(system, user, max_tokens, json_mode, purpose)

    class _FactsKB:
        """代理：仅替换 haidou_facts/build_for（估算/超 5 流派渲染与特玩
        放行门断言用；其余查询透传内层 kb）"""

        def __init__(self, inner, facts):
            self._i, self._f = inner, facts

        def __getattr__(self, a):
            return getattr(self._i, a)

        def haidou_facts(self, _h):
            return self._f

        def build_for(self, _h):
            return self._f

    try:
        hd.set_dir(tmp)
        kb_h = _KB()

        # ---- ① 《海斗出装事实》块 ----
        blk = _s2._fmt_builds(kb_h, hd_hero)
        check("海斗块：来源行/流派名/核心/出装/出门×n/加点/常配海克斯齐全",
              "来源：海斗数据站 版本 16.99（数据日期 2026-12-06）" in blk
              and "1. 暴击流（50000 局）：" in blk
              and "核心 无尽之刃+饮血剑+收集者" in blk
              and "出装 无尽之刃、饮血剑、收集者、疾行之靴、守护天使、"
                  "裂隙制造者" in blk
              and "出门 长剑×4" in blk and "加点 Q>W>E" in blk
              and "常配海克斯 棱彩:" in blk and "金色:" in blk
              and "白银:" in blk, blk)
        tblk = _s2._fmt_builds(kb_h, sp_hero)
        check("海斗块：特玩段（站方维护/玩法名/必备真名/推荐出装/要点）",
              "特殊玩法（站方人工维护，以必备海克斯为核心）" in tblk
              and "- 平A流提莫：必备 " + good1 + "；优先 " in tblk
              and "出装 纳什之牙、虚空之杖；要点 特效流打法说明" in tblk
              and "出装 纳什之牙、卢登的回声、灭世者的死亡之帽、法师之靴、"
                  "虚空之杖" in tblk, tblk)
        check("海斗块：无胜率/选取率字样（合规红线）",
              "胜率" not in blk and "选取率" not in blk
              and "胜率" not in tblk and "选取率" not in tblk, "")
        many_facts = {
            "patch": "16.99", "fetched_at": "2026-12-06",
            "flows": [{"name": f"流派{i}", "sample_count": 100 * (7 - i),
                       "estimated": i == 1,
                       "core": ["长剑", "多兰之刃", "红水晶"],
                       "items": ["长剑", "红水晶", "长剑", "红水晶",
                                 "长剑", "红水晶"],
                       "starter": ["多兰之刃", "多兰之刃"],
                       "skill_order": "Q>W>E",
                       "augments": {"prismatic": [good1], "gold": [],
                                    "silver": []}} for i in range(7)],
            "special_plays": []}
        many_blk = _s2._fmt_haidou(_FactsKB(kb_h, many_facts), hd_hero)
        nums = [n for n in many_blk.split("\n") if _re.match(r"^\d+\. ", n)]
        check("海斗块：估算流派带「站方标注估算」+ 重复出门件×n + 超 5 套只列 5",
              "站方标注估算" in many_blk and "出门 多兰之刃×2" in many_blk
              and len(nums) == 5, many_blk[:200])
        check("海斗块：空段省略（无特玩事实不渲染特殊玩法段）",
              "特殊玩法" not in many_blk, "")

        # ---- ② 回退英雄：OP.GG 渲染逐字节同现状 + 铁律 7 按源拼接 ----
        fb_blk = _s2._fmt_builds(kb_h, fb_hero)
        check("回退英雄：_fmt_builds 与无海斗缓存逐字节相同",
              fb_blk == _s2._fmt_builds(kb, fb_hero), fb_blk[:120])
        affinity = [{"name": n, "bias": "ad", "note": "测试"}
                    for n in kb_h.top_augments(hd_hero, 10)]
        ctx_json = {
            "briefing": "测试定调",
            "augment_affinity": affinity,
            "opening_items": [{"combo": ["长剑"], "when": "标准"},
                              {"combo": ["红水晶"], "when": "防守"}],
            "builds": [{"name": "海斗暴击", "path": "ad",
                        "items": ["无尽之刃", "饮血剑", "收集者", "守护天使"],
                        "note": "锚流派核心三件"}],
            "skill_order": "主Q副W",
            "augment_item_links": []}
        cap_hd = _SysCapClient([_json.dumps(ctx_json)])
        ctx_ai = _s2.generate(kb_h, rules, cap_hd, hd_hero, [hd_hero],
                              ["黑暗之女"])
        user_hd = cap_hd.calls[0]
        check("generate 端到端：海斗为主 source=ai + 《海斗出装事实》块与版本行",
              ctx_ai.source == "ai"
              and "《海斗出装事实》" in user_hd
              and "数据版本：海斗 16.99（数据日期 2026-12-06）" in user_hd
              and "《OP.GG 数据》" not in user_hd,
              f"{ctx_ai.source} {user_hd[:80]}")
        check("system prompt：海斗为主拼 HAIDOU_LINK_RULE（其余同常量）",
              cap_hd.systems[0] == _s2.SYSTEM_PROMPT + "\n"
              + _s2.HAIDOU_LINK_RULE, cap_hd.systems[0][-80:])
        # 回退英雄 canned：builds 取该英雄 OP.GG 首组核心（必过锚门）
        fb_combo = kb_h.build_for(fb_hero)["core_builds"][0]
        votes = {}
        for n in fb_combo:
            b = kb_h.item_path_bias(n)
            if b:
                votes[b] = votes.get(b, 0) + 1
        fb_path = max(votes, key=votes.get) if votes else "ad"
        fb_pool = kb_h.core_item_pool(fb_hero)
        fb_items = list(fb_combo) + [n for n in fb_pool
                                     if n not in fb_combo][:1]
        ctx_json_fb = {
            "briefing": "测试定调",
            "augment_affinity": [{"name": n, "bias": "ad", "note": "测试"}
                                 for n in kb_h.top_augments(fb_hero, 10)],
            "opening_items": [{"combo": ["多兰之刃"], "when": "标准"},
                              {"combo": ["红水晶"], "when": "防守"}],
            "builds": [{"name": "主线", "path": fb_path,
                        "items": fb_items, "note": ""}],
            "skill_order": "主Q副W",
            "augment_item_links": []}
        cap_fb = _SysCapClient([_json.dumps(ctx_json_fb)])
        ctx_fb = _s2.generate(kb_h, rules, cap_fb, fb_hero, [fb_hero],
                              ["黑暗之女"])
        user_fb = cap_fb.calls[0]
        check("generate 端到端：回退英雄仍《OP.GG 数据》标题且无海斗版本行",
              ctx_fb.source == "ai" and "《OP.GG 数据》" in user_fb
              and "《海斗出装事实》" not in user_fb
              and "数据版本：海斗" not in user_fb, user_fb[:80])
        check("system prompt：回退英雄不含 HAIDOU_LINK_RULE（逐字节同常量）",
              cap_fb.systems[0] == _s2.SYSTEM_PROMPT, "")

        # ---- ④ 锚门：流派核心 / 特玩推荐出装放行 / 锚外整条丢弃 ----
        base_gate = {
            "augment_affinity": [{"name": n, "bias": "ap", "note": "t"}
                                 for n in kb_h.top_augments(sp_hero, 10)],
            "opening_items": [{"combo": ["多兰之戒"], "when": "标准"},
                              {"combo": ["红水晶"], "when": "AP"}]}
        gate_core = _s2.validate_and_clean(
            {**base_gate, "builds": [{"name": "特效流", "path": "ap",
                                      "items": ["纳什之牙", "卢登的回声",
                                                "灭世者的死亡之帽", "虚空之杖"],
                                      "note": ""}]}, kb_h, sp_hero)
        check("锚门：前三件=流派核心三件 → 保留",
              [b["items"][:3] for b in gate_core["builds"]]
              == [["纳什之牙", "卢登的回声", "灭世者的死亡之帽"]],
              str(gate_core["builds"]))
        sp_facts = {
            "patch": "16.99", "fetched_at": "2026-12-06",
            "core_builds": [["长剑", "多兰之刃", "红水晶"]],
            "flows": [{"name": "核心流", "sample_count": 1000,
                       "estimated": False,
                       "core": ["长剑", "多兰之刃", "红水晶"],
                       "items": ["长剑", "多兰之刃", "红水晶", "守护天使"],
                       "starter": [], "skill_order": "Q>W>E",
                       "augments": {}}],
            "special_plays": [{"name": "特玩甲", "summary": "s",
                               "required_augments": [good1],
                               "priority_augments": [],
                               "recommended_items": ["纳什之牙",
                                                     "瑞莱的冰晶节杖",
                                                     "虚空之杖"]}]}
        kb_sp = _FactsKB(kb_h, sp_facts)
        gate_sp = _s2.validate_and_clean(
            {**base_gate, "builds": [{"name": "特玩流", "path": "ad",
                                      "items": ["纳什之牙", "瑞莱的冰晶节杖",
                                                "虚空之杖", "长剑"],
                                      "note": ""}]}, kb_sp, sp_hero)
        check("锚门：前三件取自同一套特殊玩法的推荐出装 → 放行",
              [b["name"] for b in gate_sp["builds"]] == ["特玩流"],
              str(gate_sp["builds"]))
        gate_mix = _s2.validate_and_clean(
            {**base_gate, "builds": [
                {"name": "锚外流", "path": "ap",
                 "items": ["纳什之牙", "卢登的回声", "兰顿之兆"], "note": ""},
                {"name": "合规流", "path": "ap",
                 "items": ["纳什之牙", "卢登的回声", "灭世者的死亡之帽"],
                 "note": ""}]}, kb_h, sp_hero)
        check("锚门：混入锚外装备（锚池外且不属同一套特玩）→ 整条丢弃",
              [b["name"] for b in gate_mix["builds"]] == ["合规流"],
              str(gate_mix["builds"]))
        try:
            _s2.validate_and_clean(
                {**base_gate, "builds": [{"name": "越界流", "path": "ap",
                                          "items": ["纳什之牙", "卢登的回声",
                                                    "兰顿之兆"], "note": ""}]},
                kb_h, sp_hero)
            gate_err = None
        except _LLMError as e:
            gate_err = str(e)
        check("锚门：全部越界 → LLMError 且文案中性「前三件未锚出装事实」",
              gate_err is not None and "builds" in gate_err
              and "前三件未锚出装事实" in gate_err
              and "OP.GG" not in gate_err, str(gate_err))

        # ---- ⑤ rule_context 海斗分支 ----
        rc_hd = _s2.rule_context(kb_h, hd_hero)
        facts_hd = kb_h.haidou_facts(hd_hero)
        flow_names = [f["name"] for f in facts_hd["flows"]]
        check("降级 rule_context：builds=流派名+完整出装序（≤4 套）",
              [b["name"] for b in rc_hd["builds"]] == flow_names
              and rc_hd["builds"][0]["items"]
              == facts_hd["flows"][0]["items"]
              and len(rc_hd["builds"]) <= 4, str(rc_hd["builds"])[:160])
        check("降级 rule_context：opening when=流派名（sources 对齐）",
              [o["when"] for o in rc_hd["opening_items"]]
              == ["暴击流", "法术流"], str(rc_hd["opening_items"]))
        rc_sp = _s2.rule_context(kb_h, sp_hero)
        check("降级 rule_context：links 置顶特玩必备海克斯（数据直出）",
              rc_sp["augment_item_links"]
              and rc_sp["augment_item_links"][0]["augment"] == good1
              and rc_sp["augment_item_links"][0]["reason"] == "平A流提莫核心"
              and rc_sp["augment_item_links"][0]["shift"].startswith("出装→"),
              str(rc_sp["augment_item_links"]))
        check("降级 rule_context：回退英雄输出与现状逐字节相同（名字仍 OP.GG高频1）",
              _s2.rule_context(kb_h, fb_hero) == _s2.rule_context(kb, fb_hero)
              and _s2.rule_context(kb_h, fb_hero)["builds"][0]["name"]
              == "OP.GG高频1", "")

        # ---- CR 修复回归（T3 CR 20261207）：出门兜底 + path 平票口径 ----
        rc_d = _s2.rule_context(kb_h, "皎月女神")
        check("出门兜底：多流派同一套出门的英雄补足 ≥2 组（第 1 组仍海斗）",
              len(rc_d["opening_items"]) >= 2
              and rc_d["opening_items"][0] == {"combo": ["长剑"],
                                               "when": "平票流"}
              and rc_d["opening_items"][1] == {"combo": ["多兰之刃"],
                                               "when": "标准"},
              str(rc_d["opening_items"]))
        check("path 平票口径：rule_context 与锚门同源（平票取先出现 bias）",
              rc_d["builds"][0]["path"] == "tank"
              and rc_d["builds"][0]["path"]
              == _s2._vote_path(["红水晶", "卢登的回声", "法师之靴"], kb_h),
              str(rc_d["builds"][0]))
        cleaned_d = _s2.validate_and_clean(rc_d, kb_h, "皎月女神")
        check("回灌自洽：rule_context 全量过 validate_and_clean（方案保留）",
              "平票流" in [b["name"] for b in cleaned_d["builds"]]
              and cleaned_d["opening_items"][0]["when"] == "平票流",
              str(cleaned_d["builds"]))

        # ---- ⑥ 同源同参：成功与降级同一份海斗事实源 ----
        cap_rule = FakeClient([])      # 空 script → "{}"×2 → 降级
        ctx_dg = _s2.generate(kb_h, rules, cap_rule, hd_hero, [hd_hero],
                              ["黑暗之女"])
        check("同源同参：generate 成功/降级同源，降级 builds 名全来自流派名",
              ctx_ai.source == "ai" and ctx_dg.source == "rule"
              and kb_h.build_source(hd_hero) == "haidou"
              and kb_h.haidou_facts(hd_hero) is not None
              and {b["name"] for b in ctx_dg.builds} <= set(flow_names),
              str([b["name"] for b in ctx_dg.builds]))

        # ---- ⑦ 规则引擎来源文案 ----
        re_h = RulesEngine(kb_h)
        tp = ThreatProfile()
        nc_hd = re_h.next_item_candidates([], "ad", tp, hero=hd_hero, limit=6)
        check("规则引擎：海斗为主下一件理由「海斗 高频」且无 OP.GG",
              nc_hd and any("海斗 高频" in c.reason for c in nc_hd)
              and all("OP.GG" not in c.reason for c in nc_hd),
              str([(c.name, c.reason) for c in nc_hd[:3]]))
        nc_fb = re_h.next_item_candidates([], "ad", tp, hero=fb_hero, limit=6)
        check("规则引擎：回退英雄下一件理由仍「OP.GG 高频」",
              nc_fb and any("OP.GG 高频" in c.reason for c in nc_fb),
              str([(c.name, c.reason) for c in nc_fb[:3]]))
        oc_hd = re_h.opening_candidates(hd_hero)
        check("规则引擎：海斗为主出门组合「海斗 高频出门组合」且无 OP.GG",
              oc_hd and any("海斗 高频出门组合" in c.reason for c in oc_hd)
              and all("OP.GG" not in c.reason for c in oc_hd),
              str([(c.name, c.reason) for c in oc_hd[:3]]))
        oc_fb = re_h.opening_candidates(fb_hero)
        check("规则引擎：回退英雄出门组合理由仍 OP.GG 原文",
              oc_fb and any("OP.GG 高频出门组合" in c.reason for c in oc_fb),
              str([(c.name, c.reason) for c in oc_fb[:2]]))

        # ---- ⑧ 合规守卫（卡面 OCR/官方描述里的机制百分比是数据直出
        #      事实、覆盖清单第 13 条功能，不属胜率/选取率——红线只盯
        #      出装事实块与版本行这两段海斗数据直出区） ----
        hd_slice = user_hd[user_hd.index("《海斗出装事实》")
                           :user_hd.index("《海克斯候选名单》")]
        check("合规：海斗为主 user prompt 无胜率/选取率，海斗直出区无「数字%」",
              "胜率" not in user_hd and "选取率" not in user_hd
              and not _re.search(r"\d+(\.\d+)?%", hd_slice), user_hd[:80])
    finally:
        # 与 [30] 同口径：切回冒烟海斗基线目录（不 reset 回真实缓存）
        hd.set_dir(_SMOKE_HAIDOU_DIR)


def test_refresh_haidou_and_freshness():
    """刷新链接海斗 + 双源新鲜度展示（海斗为主案 20261207，覆盖清单
    第 27 条）：沿用读源码文本断言与 check() 的既有写法（不执行 app 主
    流程，不真跑抓取脚本）——
    ①源级：app 刷新任务体（_run_data_refresh 到 _start_data_refresh 之间）
      jobs 块首位 fetch_haidou.py（不参与白名单派生，在 fetch_opgg_builds
      之前）+ 启动日志段含「海斗出装」；main_window 磁贴标签「出装数据」
      且 _render_freshness 段含「海斗」「OP.GG 兜底」「未缓存」；
      settings_window 数据面板段含「海斗出装」；
    ②行为级（无缓存，模块级 kb＝空基线）：GameSession.data_freshness()
      新键全缺省（版本/日期空、available False、primary/fallback 0、
      age None），原有键与语义不变；
    ③行为级（夹具，_write_haidou_fixture 临时目录注入）：海斗版本/数据
      日期/抓取日期直读夹具、主源 3 / 回退 3、available True、两个年龄均
      为 int 且 ≥0（相对今天，不写死具体数）；
    ④双龄口径互斥（T4 CR 第 1 轮）：把夹具 _fetched_at 改成 9 天前重建
      kb——haidou_fetch_age_days 变 >7（黄标口径盯本地抓取）而
      haidou_age_days 不变（数据日期只展示），证明两口径各取各的源。
      结束 finally 切回冒烟海斗基线目录（不 reset 回真实缓存，
      同 [30]/[31] 口径）。"""
    print("\n[32] 刷新链接海斗 + 数据新鲜度双源展示（海斗为主案 20261207）")
    import tempfile

    from hexa.knowledge import haidou as hd
    from hexa.knowledge.kb import KnowledgeBase as _KB

    root = Path(__file__).resolve().parent.parent

    # ---- ① 源级：刷新任务体 jobs + 启动日志 ----
    app_src = (root / "app.py").read_text(encoding="utf-8")
    body = app_src[app_src.index("def _run_data_refresh")
                   :app_src.index("def _start_data_refresh")]
    jobs_block = body[body.index("jobs = ["):]
    jobs_block = jobs_block[:jobs_block.index("]]") + 2]
    check("刷新链首位入链 fetch_haidou.py（在 fetch_opgg_builds 之前，"
          "不参与白名单派生）",
          "fetch_haidou.py" in jobs_block
          and jobs_block.index("fetch_haidou.py")
          < jobs_block.index("fetch_opgg_builds.py"), jobs_block)
    boot = app_src[app_src.index("# 启动服务"):app_src.index("live.start()")]
    check("启动日志含海斗出装段（版本+主源/回退 或 未缓存提示）",
          "海斗出装" in boot, boot)

    # ---- ① 源级：主窗双源文案 + 设置面板海斗行 ----
    mw_src = (root / "hexa" / "ui" / "main_window.py").read_text(
        encoding="utf-8")
    rf_seg = mw_src[mw_src.index("def _render_freshness")
                    :mw_src.index("def _poll_log")]
    check("主窗出装磁贴标签改「出装数据」",
          '("builds", "出装数据")' in mw_src, mw_src[:200])
    check("主窗 _render_freshness 双源文案（海斗 / OP.GG 兜底 / 未缓存），"
          "黄标口径引用 haidou_fetch_age_days",
          "海斗" in rf_seg and "OP.GG 兜底" in rf_seg
          and "未缓存" in rf_seg
          and "haidou_fetch_age_days" in rf_seg, rf_seg[:200])
    sw_src = (root / "hexa" / "ui" / "settings_window.py").read_text(
        encoding="utf-8")
    dp_seg = sw_src[sw_src.index("def _render_data_panel"):]
    check("设置面板数据面板段含海斗出装状态（黄标取 haidou_fetched_at、"
          "文案含缓存超 7 天）",
          "海斗出装" in dp_seg and "haidou_fetched_at" in dp_seg
          and "缓存超 7 天" in dp_seg, dp_seg[:200])

    # ---- ② 行为级：无海斗缓存（模块级 kb 构造于空基线） ----
    info = GameSession(kb, rules).data_freshness()
    check("无缓存：data_freshness 海斗新键全缺省（含 fetch_age None）",
          info.get("haidou_version") == ""
          and info.get("haidou_data_date") == ""
          and info.get("haidou_fetched_at") == ""
          and info.get("haidou_available") is False
          and info.get("haidou_primary") == 0
          and info.get("opgg_fallback") == 0
          and info.get("haidou_age_days") is None
          and info.get("haidou_fetch_age_days") is None, str(info))
    check("无缓存：原新鲜度键都在（语义不变）",
          all(k in info for k in (
              "dd_version", "date", "age_days", "builds_patch",
              "builds_date", "strategies_date", "strategies_age",
              "strategies_available")), str(sorted(info)))

    # ---- ③ 行为级：夹具 kb（临时目录注入，finally 切回基线） ----
    tmp = Path(tempfile.mkdtemp(prefix="smoke_haidou_fresh_"))
    try:
        hd.set_dir(tmp)
        _write_haidou_fixture(tmp)
        kb_h = _KB()
        info_h = GameSession(kb_h, rules).data_freshness()
        age_h = info_h.get("haidou_age_days")
        check("夹具：海斗版本/日期/计数/可用直读 kb 装载结果",
              info_h.get("haidou_version") == "16.99"
              and info_h.get("haidou_data_date") == "2026-12-06"
              and info_h.get("haidou_fetched_at") == "2026-12-07"
              and info_h.get("haidou_primary") == 3
              and info_h.get("opgg_fallback") == 3
              and info_h.get("haidou_available") is True, str(info_h))
        check("夹具：haidou_age_days 为 int 且 ≥0（数据日期相对今天）",
              isinstance(age_h, int) and age_h >= 0, str(age_h))
        fetch_h = info_h.get("haidou_fetch_age_days")
        check("夹具：haidou_fetch_age_days 为 int 且 ≥0（抓取日期相对今天）",
              isinstance(fetch_h, int) and fetch_h >= 0, str(fetch_h))

        # ---- ④ 双龄口径互斥（T4 CR 第 1 轮）：黄标盯本地抓取日期 ----
        import datetime as _dt
        import json as _json
        idx_path = tmp / "index.json"
        doc = _json.loads(idx_path.read_text(encoding="utf-8"))
        doc["_fetched_at"] = (_dt.date.today()
                              - _dt.timedelta(days=9)).isoformat()
        idx_path.write_text(_json.dumps(doc, ensure_ascii=False),
                            encoding="utf-8")
        kb_old = _KB()
        info_o = GameSession(kb_old, rules).data_freshness()
        fa = info_o.get("haidou_fetch_age_days")
        da = info_o.get("haidou_age_days")
        check("口径互斥：抓取日期改 9 天前重建 → fetch_age>7 而"
              "数据日期 age 不变（黄标口径与展示口径互不混用）",
              isinstance(fa, int) and fa > 7
              and da == info_h.get("haidou_age_days")
              and isinstance(da, int) and da >= 0, str(info_o))
    finally:
        # 与 [30]/[31] 同口径：切回冒烟海斗基线目录（不 reset 回真实缓存）
        hd.set_dir(_SMOKE_HAIDOU_DIR)


def test_fetch_haidou_script_offline():
    """海斗抓取脚本离线断言（海斗为主案 20261207，覆盖清单第 28 条）：
    fetch_haidou.py 的纯逻辑与守卫层全部离线咬住（只加载脚本模块，
    全程把 requests.Session.get 打桩成一调用即抛——任何真实网络请求
    都会让断言失败；4xx 重试另把脚本模块 time 换成 sleep 空操作桩）——
    ①needs_full_refresh 增量判断：版本/数据日期/当日抓取三分量缺一即
      全量（None/缺 site/缺版本字段/跨天/缺章各路径），齐备才 False；
    ②is_primary 与加载器同口径：builds 0/1/2/3 × 特玩有无 8 组合两边
      相等且等于「≥2 或有特玩」，退化输入（None/{}/缺失）都 False；
    ③validate_snapshot 门槛：合格快照（160/50/200/160 且 slug 一致）
      空错误、四维度各自跌破门槛各出一条对应文案、hero.slug 与请求
      不符必报、契约外输入（index/sp_index/augments 为 None）不抛异常；
    ④网络层守卫：禁访域名 ValueError 且 count==0 / _url 同 host / 302
      不跟随不重试（allow_redirects=False 直达 session）/ 4xx 退避重试
      共 4 次尝试 / SLUG_RE 白名单放行与拒绝两侧；
    ⑤磁盘层（临时目录）：write_stamped_index 盖章不丢键 / swap_in 换入
      成功（旧目录清场、.bak 与暂存不残留）与缺必要产物回滚；
    ⑥.gitignore 含一行 data/cache/（海斗缓存不入库）。"""
    print("\n[33] 海斗抓取脚本离线断言（海斗为主案 20261207）")
    import importlib.util
    import json as _json
    import time as _time_mod
    import types as _types

    import requests as _requests
    from hexa.knowledge import haidou as _hd

    root = Path(__file__).resolve().parent.parent
    spec = importlib.util.spec_from_file_location(
        "fetch_haidou_script", root / "scripts" / "fetch_haidou.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    today = "2026-12-07"

    # ---- ① needs_full_refresh（纯函数） ----
    def _idx(ver="16.23", dd="2026-12-02"):
        return {"site": {"version": ver, "dataDate": dd}}

    local, remote = _idx(), _idx()
    local["_fetched_at"] = today
    check("needs_full_refresh：版本/数据日期/当日抓取三分量齐备 → False（增量短路）",
          mod.needs_full_refresh(local, remote, today) is False)
    check("needs_full_refresh：local=None / remote=None → True（防 None==None 误判）",
          mod.needs_full_refresh(None, remote, today) is True
          and mod.needs_full_refresh(local, None, today) is True)
    check("needs_full_refresh：local 缺 site → True",
          mod.needs_full_refresh({"guides": []}, remote, today) is True)
    check("needs_full_refresh：远端 site 缺 version / 缺 dataDate → True",
          mod.needs_full_refresh(local, {"site": {"dataDate": "2026-12-02"}}, today) is True
          and mod.needs_full_refresh(local, {"site": {"version": "16.23"}}, today) is True)
    check("needs_full_refresh：version 不同 → True",
          mod.needs_full_refresh(local, _idx(ver="16.24"), today) is True)
    check("needs_full_refresh：dataDate 不同 → True",
          mod.needs_full_refresh(local, _idx(dd="2026-12-01"), today) is True)
    yday = _idx()
    yday["_fetched_at"] = "2026-12-06"
    check("needs_full_refresh：分量齐但 _fetched_at 是昨天 → True",
          mod.needs_full_refresh(yday, remote, today) is True)
    nostamp = _idx()
    check("needs_full_refresh：_fetched_at 缺失 → True",
          mod.needs_full_refresh(nostamp, remote, today) is True)

    # ---- ② is_primary 与加载器同口径（改一处必须同步另一处的咬合） ----
    bad = []
    for n in (0, 1, 2, 3):
        doc = {"builds": [{"key": str(i)} for i in range(n)]}
        for sp in (False, True):
            got_s = mod.is_primary(doc, sp)
            got_l = _hd.is_primary(doc, sp)
            expect = n >= 2 or sp
            if not (got_s == got_l == expect):
                bad.append(f"builds={n},sp={sp}: script={got_s} loader={got_l}")
    check("is_primary：与加载器 8 组合（builds 0/1/2/3 × 特玩有无）全等"
          "且等于「builds≥2 或有特玩」", not bad, "; ".join(bad))
    check("is_primary 退化输入：builds=None/{}/缺失 → 两边都 False",
          all(not f(d, False) for f in (mod.is_primary, _hd.is_primary)
              for d in ({"builds": None}, {"builds": {}}, {})))

    # ---- ③ validate_snapshot（门槛与 slug 一致性） ----
    def _snap(n_guides=160, n_entries=50, n_augs=200, n_heroes=160,
              wrong_slug=None):
        index = {"site": {"version": "16.23", "dataDate": "2026-12-02"},
                 "guides": [{"slug": f"h{i:03d}"} for i in range(n_guides)]}
        sp = {"entries": [{"slug": f"s{i:03d}"} for i in range(n_entries)]}
        augs = {f"a{i:03d}": {"id": f"a{i:03d}"} for i in range(n_augs)}
        docs = []
        for i in range(n_heroes):
            slug = f"h{i:03d}"
            hero = {"slug": wrong_slug if (i == 0 and wrong_slug) else slug}
            docs.append((slug, {"hero": hero, "builds": [{"key": "0"}]}))
        return index, sp, docs, augs

    errs = mod.validate_snapshot(*_snap())
    check("validate_snapshot：合格快照（160/50/200/160 且 slug 全一致）→ 空错误",
          errs == [], str(errs))
    errs = mod.validate_snapshot(*_snap(n_guides=159))
    check("validate_snapshot：guides 159 < 160 → 恰一条含「index.guides」",
          len(errs) == 1 and "index.guides" in errs[0], str(errs))
    errs = mod.validate_snapshot(*_snap(n_entries=49))
    check("validate_snapshot：entries 49 < 50 → 恰一条含「special-plays entries」",
          len(errs) == 1 and "special-plays entries" in errs[0], str(errs))
    errs = mod.validate_snapshot(*_snap(n_augs=199))
    check("validate_snapshot：augments 199 < 200 → 恰一条含「augments」",
          len(errs) == 1 and "augments" in errs[0], str(errs))
    errs = mod.validate_snapshot(*_snap(n_heroes=159))
    check("validate_snapshot：英雄文件 159 < 160 → 恰一条含「英雄文件成功」",
          len(errs) == 1 and "英雄文件成功" in errs[0], str(errs))
    errs = mod.validate_snapshot(*_snap(wrong_slug="h999"))
    check("validate_snapshot：hero.slug 与请求不符 → 恰一条含「hero.slug 不一致」",
          len(errs) == 1 and "hero.slug 不一致" in errs[0], str(errs))
    # hero_docs 按 main 的构造恒为本地列表（不在 isinstance 守卫契约内），
    # 故此处传空列表而非 None（20261207 T5b 上报后协调者裁定）
    errs = mod.validate_snapshot(None, None, [], None)
    check("validate_snapshot：index/sp_index/augments 为 None 不抛异常，"
          "四条门槛错误文案各自到位",
          len(errs) == 4 and "index.guides" in errs[0]
          and "special-plays entries" in errs[1] and "augments" in errs[2]
          and "英雄文件成功" in errs[3], str(errs))

    # ---- ④ 网络层守卫（Session.get 打桩：任何真实网络请求即失败） ----
    orig_session_get = _requests.Session.get

    def _no_net(self, *a, **k):
        raise AssertionError("冒烟断言期间发起了真实网络请求")

    class _FakeResp:
        def __init__(self, status, headers=None):
            self.status_code = status
            self.headers = headers or {}
            self.content = b""

        def raise_for_status(self):
            if self.status_code >= 400:
                raise RuntimeError(f"HTTP {self.status_code}")

    class _FakeSess:
        def __init__(self, resp):
            self.resp = resp
            self.calls = []

        def get(self, url, timeout=None, allow_redirects=None):
            self.calls.append({"url": url, "timeout": timeout,
                               "allow_redirects": allow_redirects})
            return self.resp

    try:
        _requests.Session.get = _no_net

        f_bad = mod.Fetcher("https://license.zhishitft.cn")
        try:
            f_bad.get("data/index.json")
            ok = False
        except ValueError:
            ok = f_bad.count == 0
        check("禁访域名：license.zhishitft.cn → ValueError 且 count==0（零请求）", ok)

        f_ok = mod.Fetcher("https://haidou.zhishitft.cn")
        check("_url：同 host 路径 → 同 host URL（不出白名单）",
              f_ok._url("data/heroes/aatrox.json")
              == "https://haidou.zhishitft.cn/data/heroes/aatrox.json")

        f_red = mod.Fetcher("https://haidou.zhishitft.cn")
        fake_red = _FakeSess(_FakeResp(302, {"Location": "http://localhost/landing"}))
        f_red.sess = fake_red
        try:
            f_red.get("data/index.json")
            ok = False
        except RuntimeError as e:
            ok = "重定向" in str(e) and len(fake_red.calls) == 1
        check("重定向：302 → RuntimeError 含「重定向」，只调用 1 次（不跟随不重试）",
              ok, str(fake_red.calls))
        check("重定向：传给 session 的 allow_redirects=False（防绕过域名白名单）",
              bool(fake_red.calls)
              and fake_red.calls[0]["allow_redirects"] is False,
              str(fake_red.calls))

        f_4xx = mod.Fetcher("https://haidou.zhishitft.cn")
        fake_4xx = _FakeSess(_FakeResp(404))
        f_4xx.sess = fake_4xx
        orig_time = mod.time
        mod.time = _types.SimpleNamespace(monotonic=_time_mod.monotonic,
                                          sleep=lambda _s: None)
        try:
            try:
                f_4xx.get("data/index.json")
                ok = False
            except RuntimeError as e:
                ok = len(fake_4xx.calls) == 4 and "已重试" in str(e)
        finally:
            mod.time = orig_time
        check("4xx：恒 404 → RuntimeError（含「已重试」），共 4 次尝试"
              "（首次 + 3 次重试）", ok, f"calls={len(fake_4xx.calls)}")

        check("SLUG_RE 白名单：aatrox / kai-sa / x_y2 全匹配",
              all(mod.SLUG_RE.match(s) for s in ("aatrox", "kai-sa", "x_y2")))
        check("SLUG_RE 白名单：.. / /x / ../etc / a b 全不匹配（防路径穿越）",
              all(not mod.SLUG_RE.match(s) for s in ("..", "/x", "../etc", "a b")))
    finally:
        _requests.Session.get = orig_session_get

    # ---- ⑤ 磁盘层（全部在临时目录） ----
    tmp = Path(tempfile.mkdtemp(prefix="smoke_fetch_haidou_"))
    try:
        idx_path = tmp / "nested" / "index.json"
        mod.write_stamped_index(
            {"site": {"version": "1"}, "guides": []}, idx_path, today)
        doc = _json.loads(idx_path.read_text(encoding="utf-8"))
        check("write_stamped_index：顶层加盖 _fetched_at=当天",
              doc.get("_fetched_at") == "2026-12-07", str(doc))
        check("write_stamped_index：原键保留（site/guides 原样）",
              doc.get("site") == {"version": "1"} and doc.get("guides") == [])

        def _mk_staging(staging: Path, drop=None):
            staging.mkdir(parents=True)
            (staging / "index.json").write_text("{}", encoding="utf-8")
            (staging / "heroes").mkdir()
            (staging / "heroes" / "aatrox.json").write_text("{}", encoding="utf-8")
            (staging / "special_plays").mkdir()
            (staging / "special_plays" / "index.json").write_text(
                "{}", encoding="utf-8")
            if drop != "resources/augments.json":
                (staging / "resources").mkdir()
                (staging / "resources" / "augments.json").write_text(
                    "{}", encoding="utf-8")

        out = tmp / "out"
        out.mkdir()
        (out / "old.txt").write_text("old", encoding="utf-8")
        staging = tmp / "out.staging"
        _mk_staging(staging)
        mod.swap_in(out, staging)
        check("swap_in 成功：out 为暂存内容（4 产物就位）、old.txt 不在",
              (out / "index.json").exists()
              and (out / "heroes" / "aatrox.json").exists()
              and (out / "special_plays" / "index.json").exists()
              and (out / "resources" / "augments.json").exists()
              and not (out / "old.txt").exists())
        check("swap_in 成功：.bak 与暂存目录均已清除",
              not Path(str(out) + ".bak").exists() and not staging.exists())

        out2 = tmp / "out2"
        out2.mkdir()
        (out2 / "old.txt").write_text("old", encoding="utf-8")
        staging2 = tmp / "out2.staging"
        _mk_staging(staging2, drop="resources/augments.json")
        raised = None
        try:
            mod.swap_in(out2, staging2)
        except Exception as e:  # noqa: BLE001 —— 断言「确实抛了」
            raised = e
        check("swap_in 回滚：缺 resources/augments.json → 抛错且旧目录原样复位",
              raised is not None and (out2 / "old.txt").exists(), repr(raised))
        check("swap_in 回滚：.bak 不残留",
              not Path(str(out2) + ".bak").exists())
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # ---- ⑥ 缓存不入库守卫 ----
    gi_lines = [ln.strip() for ln in
                (root / ".gitignore").read_text(encoding="utf-8").splitlines()]
    check(".gitignore 含一行 data/cache/（海斗缓存不入库）",
          "data/cache/" in gi_lines)


if __name__ == "__main__":
    # 套路隔离基线（套路接入案 20261130）：先于一切 test_ 调用把套路数据
    # 目录切到空临时目录——冒烟结果与开发机是否带真实套路缓存无关（原因
    # 见 _SMOKE_STRAT_DIR 处注释）。
    from hexa.knowledge import strategies as _strat_base
    _strat_base.set_dir(_SMOKE_STRAT_DIR)
    # 海斗隔离基线（海斗为主案 20261207）：知识库构造时一次性读入海斗，
    # 再切一次防前一个测试泄漏（模块级已在 kb = KnowledgeBase() 前设过）
    _haidou_base.set_dir(_SMOKE_HAIDOU_DIR)
    test_kb()
    test_rules()
    test_session()
    test_engine_late_start_net()
    test_hero_anchor_conflict()
    test_phase_machine()
    test_live_me_match()
    test_runes_probe()
    test_live_facts_context()
    test_detect_and_layout()
    test_ai_engine()
    test_build_anchor_gate()
    test_ai_build_pool()
    test_ctx_early_dispatch()
    test_ai_inflight()
    test_system2_watchdog()
    test_grab_card_crop_no_deadlock()
    test_mouse_ledger_hook()
    test_mouse_ledger_ll_big_pointer()
    test_mouse_ledger_game_mode()
    test_click_watcher_proc()
    test_input_instrument_kit()
    test_auto_elevation()
    test_session_ai_serial()
    test_history_buckets_and_fingerprint()
    test_swap_refine_guard_and_serial_reuse()
    test_review_ledger()
    test_swap_mode()
    test_swap_path_bias()
    test_coach_save_gap()
    test_build_progress()
    test_review_fixes()
    test_upgrade_augment_link()
    test_thinking_params()
    test_click_diag_and_tee()
    test_click_blackbox()
    test_stability_batch()
    test_misc_p3_refresh_and_kda()
    test_ui_design_system()
    test_prompt_copy()
    test_review_panel()
    test_desc_consensus_and_ai_ledger()
    test_fetch_hero_augments_pipeline()
    test_n1_tier_probe()
    test_strategies_decrypt_kat()
    test_strategies_normalize()
    test_strategy_whitelist_generation()
    test_strategies_loader()
    test_strategies_kb_official_desc_and_whitelist()
    test_strategies_system2_context()
    test_strategies_system1_fit_and_overlay()
    test_strategies_refresh_chain_and_desc_fallback()
    test_haidou_build_source()
    test_haidou_system2_facts()
    test_refresh_haidou_and_freshness()
    test_fetch_haidou_script_offline()
    print(f"\n{'='*40}\n通过 {len(PASS)} / 失败 {len(FAIL)}")
    if FAIL:
        print("失败项:", FAIL)
        sys.exit(1)
    print("全部通过 ✅")
