"""设置窗口（计划 §4 模型双槽位 + §7 settings_window.py）

保存即写 settings.json 并回调 rebuild_engine（热切换规则/AI 模式）。

2026-12-01 全局 UI 重构（设置页分组化）——读写/保存/探针语义一行不动，
组织与线程边界翻新：
- 六个功能组（AI 总开关 / System2 / System1 / 触发器与预算 / 费用 / 数据
  状态）收进 ttk.Notebook 四页：常规（总开关+触发与预算）、System 2、
  System 1、数据（费用+数据状态）。保存行在 Notebook 外常显，任何页改完
  都能保存。双槽位仍是两张清晰卡片，各占一页不再挤同屏。
- 槽位卡字段分层：模型/降级/base_url/Key（掩码不变）/思考强度常显——
  关键项默认可见；api_key_env/温度/max_tokens/超时/价格收进「高级参数」
  折叠区（默认收起；pack 记忆位还原，控件一次构建、只切显隐不销毁重建）。
- 数据状态纳入套路缓存 cache/strategies/index.json：未配置不黄标（可选
  数据源没抓过不算事故），在场且 >7 天黄标；日期/release 能读则读。
- 线程边界修复：_test 工作线程原先直接 self.after（工作线程碰 Tk 非线程
  安全）；有共享 ui_queue 时改投 ui_queue.put(done)（主窗口轮询链在主
  线程消费），无 ui_queue 时投本地 inbox + 窗口自身 after 轮询执行。
- Notebook 样式就地用 Palette 现有 token 配（theme 未内置 Notebook 样式），
  不新增任何色值。
"""
import queue
import tkinter as tk
from tkinter import ttk

from hexa.config import DEFAULTS
from hexa.ui.theme import (Metrics, Palette, Theme, Type, card_frame,
                           strip_emoji, version_label)

MODEL_PRESETS = ["qwen3.8-max", "qwen3.7-plus", "qwen3.8-flash",
                 "deepseek-v4-pro", "deepseek-v4.1-flash", "kimi-k3", "glm-5.3"]

# (界面标签, settings 值)；off=显式关闭（deepseek 默认思考烧配额，速度优先）
THINKING_OPTIONS = [("关闭", "off"), ("低", "low"), ("中", "medium"),
                    ("高", "high"), ("跟随模型默认", "auto")]
THINKING_LABELS = [label for label, _v in THINKING_OPTIONS]
_THINKING_BY_LABEL = dict(THINKING_OPTIONS)

# (key, label, width, is_number)  数值字段空/非法保存时回落 DEFAULTS
SLOT_FIELDS = [
    ("base_url", "Base URL", 46, False),
    ("api_key", "API Key（留空读环境变量）", 46, False),
    ("api_key_env", "Key 环境变量名", 14, False),
    ("temperature", "温度", 6, True),
    ("max_tokens", "max_tokens", 8, True),
    ("timeout", "超时(秒)", 6, True),
    ("price_in", "输入价 ¥/M tok", 8, True),
    ("price_out", "输出价 ¥/M tok", 8, True),
]

# 这些字段用等宽字体（核对 base_url / key 串更易，已是掩码的 api_key 除外）
MONO_KEYS = ("base_url", "api_key", "api_key_env")

# 关键 / 高级字段分层（分组化重构）：关键项常显（连不上时第一眼要看到的），
# 其余收折叠区——SLOT_FIELDS 仍是字段唯一清单，保存/加载/探针按它全量走
KEY_FIELD_KEYS = ("base_url", "api_key")
ADV_FIELD_KEYS = ("api_key_env", "temperature", "max_tokens", "timeout",
                  "price_in", "price_out")

# 折叠区按钮文案（箭头字形随展开态切换，正文不变）
ADV_LABEL = "高级参数（Key 环境变量 / 温度 / max_tokens / 超时 / 价格）"

# 卡片统一 pack 参数（card_frame 自己 pack 外层，见 theme.card_frame 注释）
SECTION_PACK = dict(fill=tk.X, pady=(10, 0))


class _ProbeSettings:
    """探针 settings：读穿透到真实配置，写只落内存（测试连接不污染 settings.json）。

    语义：先查本窗口表单值 → 再查真实 settings → resolve_api_key 同源环境变量。
    """

    def __init__(self, real):
        self.real = real
        self._tmp = {}

    def get(self, *keys, default=None):
        node = self._tmp
        for k in keys:
            if not isinstance(node, dict) or k not in node:
                return self.real.get(*keys, default=default)
            node = node[k]
        return node

    def get_float(self, *keys, default: float) -> float:
        """与 Settings.get_float 同语义（表单值穿透）"""
        try:
            return float(self.get(*keys, default=default))
        except (TypeError, ValueError):
            return default

    def set(self, *keys_and_value):
        *keys, value = keys_and_value
        node = self._tmp
        for k in keys[:-1]:
            node = node.setdefault(k, {})
        node[keys[-1]] = value

    def resolve_api_key(self, slot: str):
        """与 Settings.resolve_api_key 同语义，但读探针值（表单优先）"""
        import os
        key = self.get(slot, "api_key", default="") or ""
        if key.strip():
            return key.strip()
        env_name = self.get(slot, "api_key_env", default="DASHSCOPE_API_KEY")
        return (os.environ.get(env_name) or "").strip()


class SettingsWindow(tk.Toplevel):
    def __init__(self, root: tk.Tk, settings, kb, engine_stats_fn,
                 rebuild_engine_fn, ui_queue=None):
        super().__init__(root)
        self.settings = settings
        self.kb = kb
        self.engine_stats_fn = engine_stats_fn      # fn() -> dict（费用仪表）
        self.rebuild_engine_fn = rebuild_engine_fn  # fn() 保存后热切换引擎
        # 共享 UI 队列（可选，主窗口同款）：工作线程回投回调的唯一合法通道；
        # None 时窗口自建本地 inbox + after 轮询兜底（见 _test_bg 线程边界）
        self.ui_queue = ui_queue
        self._ui_inbox = queue.Queue()
        self.vars = {}
        self._test_results = {}
        self._test_labels = {}     # slot -> 结果标签（两个槽位各一个，不能共用）
        self._adv_frames = {}      # slot -> 高级参数折叠区容器
        self._adv_open = {}        # slot -> 折叠区当前是否展开
        self.title(f"设置 — HexARAMHelper {version_label()}")
        self.geometry("720x680")
        self.configure(bg=Palette["bg"])
        Theme.style_root(self)
        self._style_notebook()
        self._build()
        # Notebook 分页后单页内容远矮于旧版整卡长列，按内容请求高度自适应
        # （下限 640 防折叠态窗口空高），折叠/展开后 _refit 再量一次
        self._refit()
        self._load_values()
        self._poll_stats()
        if self.ui_queue is None:
            # 无共享队列（预览脚本/独立实例）：本地回投靠窗口自身轮询
            self.after(100, self._poll_ui_inbox)

    # ── 控件构建 ──────────────────────────────────────────────────

    def _section(self, parent, title, note=None, pack=None):
        """统一卡片：标题轨（+右侧注记）+ 内容容器（替掉 ttk.LabelFrame）"""
        return card_frame(parent, title=title, note=note, pack=pack)

    def _style_notebook(self):
        """Notebook 就地样式：theme 未内置 Notebook token，这里只用 Palette
        现有色（选中页 accent_dim 底 + accent 字，未选中 mute），不加新色值"""
        P = Palette
        style = ttk.Style(self)
        style.configure("TNotebook", background=P["bg"],
                        bordercolor=P["line"], lightcolor=P["line"],
                        darkcolor=P["line"], tabmargins=(0, 0, 0, 0))
        style.configure("TNotebook.Tab", background=P["bg"],
                        foreground=P["text_mute"], padding=(14, 5),
                        bordercolor=P["line"], lightcolor=P["line"],
                        darkcolor=P["line"])
        style.map("TNotebook.Tab",
                  background=[("selected", P["accent_dim"])],
                  foreground=[("selected", P["accent"])])

    def _build(self):
        P = Palette
        outer = ttk.Frame(self)
        outer.pack(fill=tk.BOTH, expand=True, padx=12, pady=10)

        # 分页容器：常规 / System 2 / System 1 / 数据（六个功能组各自成卡，
        # 页只是再归拢；保存行在 Notebook 外常显）
        nb = ttk.Notebook(outer)
        nb.pack(fill=tk.BOTH, expand=True)
        tabs = []
        for label in ("常规", "System 2", "System 1", "数据"):
            tab = ttk.Frame(nb, padding=(2, 10, 2, 8))
            nb.add(tab, text=label)
            tabs.append(tab)
        tab_common, tab_s2, tab_s1, tab_data = tabs

        # AI 总开关（常规页首卡，视觉权重最高）
        top = card_frame(tab_common, title="AI 总开关", pack=dict(fill=tk.X))
        self.vars["ai.enabled"] = tk.BooleanVar()
        ttk.Checkbutton(top, text="启用 AI（关闭 = 纯规则模式，无 Key 可用）",
                        variable=self.vars["ai.enabled"]).pack(anchor=tk.W,
                                                              pady=(4, 0))

        # 触发器与预算（原「全局守门」+「局内触发器」并成一组：同属
        # 「什么时候调 AI、每局调多少」一件事）
        tg = self._section(tab_common, "触发器与预算",
                           "触发开关 / 每局上限 / 精修间隔", pack=SECTION_PACK)
        row = tk.Frame(tg, bg=P["surface"])
        row.pack(anchor=tk.W, pady=(4, 0))
        for key, label in [("death_next_item", "死亡刷下一件"),
                           ("periodic_recheck", "快照 diff 重算"),
                           ("enemy_key_item", "敌方关键装提示"),
                           ("enemy_kda", "敌方起飞提示")]:
            self.vars[f"triggers.{key}"] = tk.BooleanVar()
            ttk.Checkbutton(row, text=label,
                            variable=self.vars[f"triggers.{key}"]).pack(
                                side=tk.LEFT, padx=(0, 12))
        self._field_label(row, "KDA 阈值:")
        self.vars["triggers.kda_threshold"] = tk.StringVar()
        ttk.Entry(row, textvariable=self.vars["triggers.kda_threshold"],
                  width=5).pack(side=tk.LEFT, padx=4)
        row = tk.Frame(tg, bg=P["surface"])
        row.pack(anchor=tk.W, pady=(6, 0))
        self.vars["ai.budget_per_game"] = tk.StringVar()
        self.vars["ai.min_interval"] = tk.StringVar()
        self._field_label(row, "每局 System1 上限(0=不限):")
        ttk.Entry(row, textvariable=self.vars["ai.budget_per_game"],
                  width=6).pack(side=tk.LEFT, padx=(4, 16))
        self._field_label(row, "periodic 精修最小间隔(秒):")
        ttk.Entry(row, textvariable=self.vars["ai.min_interval"],
                  width=6).pack(side=tk.LEFT, padx=(4, 0))

        # 双槽位：各占一页整卡（仍是两张清晰卡片，分页只为不挤同屏）
        self._slot_frame(tab_s2, "system2", "System 2 — ChampionContext 生成",
                         "每局 1 次")
        self._slot_frame(tab_s1, "system1", "System 1 — 快照建议器", "每局 8~11 次")

        # 费用仪表
        cg = self._section(tab_data, "费用仪表", "本局 / 累计", pack=SECTION_PACK)
        self.lbl_cost = tk.Label(cg, text="-", font=Theme.FONT,
                                 bg=P["surface"], fg=P["text_dim"],
                                 anchor=tk.W, justify=tk.LEFT)
        self.lbl_cost.pack(anchor=tk.W, fill=tk.X, pady=(4, 0))

        # 数据状态
        dg = self._section(tab_data, "数据状态", "版本翻译器底线：新鲜度常显",
                           pack=SECTION_PACK)
        self.lbl_data = tk.Label(dg, text="-", font=Theme.FONT,
                                 bg=P["surface"], fg=P["text_dim"],
                                 anchor=tk.W, justify=tk.LEFT)
        self.lbl_data.pack(anchor=tk.W, fill=tk.X, pady=(4, 0))

        # 保存（Notebook 外常显）
        btns = ttk.Frame(outer)
        btns.pack(fill=tk.X, pady=(10, 0))
        ttk.Button(btns, text="保存并生效", style="Accent.TButton",
                   command=self._save).pack(side=tk.RIGHT)
        tk.Label(btns, text="Key 仅存本地 settings.json（gitignore 排除）",
                 font=(Theme.FAMILY, Type["small"]), bg=P["bg"],
                 fg=P["text_mute"]).pack(side=tk.LEFT)
        tk.Label(btns, text=version_label(),
                 font=(Theme.FAMILY, Type["small"]), bg=P["bg"],
                 fg=P["text_mute"]).pack(side=tk.LEFT, padx=(10, 0))

    def _field_label(self, parent, text, bg=None):
        """字段名：三级文本（与 design 稿一致，字段本身才是主信息）"""
        tk.Label(parent, text=text, font=(Theme.FAMILY, Type["small"]),
                 bg=bg or Palette["surface"],
                 fg=Palette["text_mute"]).pack(side=tk.LEFT)

    def _slot_fields_grid(self, parent, slot, fields):
        """字段网格：label+输入 两列一组（api_key 掩码、MONO_KEYS 等宽，
        语义与旧版逐字段一致），返回 (grid, 下一可用行号)"""
        P = Palette
        grid = tk.Frame(parent, bg=P["surface_inset"])
        grid.pack(fill=tk.X)
        for i, (key, label, width, is_num) in enumerate(fields):
            r, c = divmod(i, 2)
            tk.Label(grid, text=label + ":", font=(Theme.FAMILY, Type["small"]),
                     bg=P["surface_inset"], fg=P["text_mute"]).grid(
                         row=r, column=c * 2, sticky=tk.W, pady=2)
            self.vars[f"{slot}.{key}"] = tk.StringVar()
            ent = ttk.Entry(grid, textvariable=self.vars[f"{slot}.{key}"],
                            width=width)
            if key == "api_key":
                ent.config(show="*")   # Key 掩码不变
            if key in MONO_KEYS:
                ent.config(font=(Theme.MONO_FAMILY, Type["small"]))
            ent.grid(row=r, column=c * 2 + 1, sticky=tk.W, padx=(0, 18), pady=2)
        grid.columnconfigure(1, weight=1)
        grid.columnconfigure(3, weight=1)
        next_row = divmod(len(fields) - 1, 2)[0] + 1
        return grid, next_row

    def _slot_frame(self, parent, slot, title, note=None):
        P = Palette
        box = card_frame(parent, title=title, note=note,
                         pack=dict(fill=tk.X, pady=(10, 0)))

        # 首行：模型 / 降级模型 / 测试连接
        row0 = tk.Frame(box, bg=P["surface"])
        row0.pack(fill=tk.X, pady=(6, 0))
        self.vars[f"{slot}.model"] = tk.StringVar()
        cb = ttk.Combobox(row0, textvariable=self.vars[f"{slot}.model"],
                          values=MODEL_PRESETS, width=20)
        cb.pack(side=tk.LEFT)
        self.vars[f"{slot}.fallback_model"] = tk.StringVar()
        self._field_label(row0, "降级模型:")
        ttk.Entry(row0, textvariable=self.vars[f"{slot}.fallback_model"],
                  width=16).pack(side=tk.LEFT, padx=4)
        btn = ttk.Button(row0, text="测试连接", command=lambda s=slot: self._test(s))
        btn.pack(side=tk.RIGHT)
        self.vars[f"{slot}._test"] = tk.StringVar(value="")
        lbl = tk.Label(row0, textvariable=self.vars[f"{slot}._test"],
                       font=(Theme.FAMILY, Type["small"]),
                       bg=P["surface"], fg=P["text_mute"])
        lbl.pack(side=tk.RIGHT, padx=8)
        self._test_labels[slot] = lbl

        # 关键字段（默认可见）：base_url / api_key + 思考强度——连不上时
        # 第一眼要看的项；inset 凹陷底与卡片面分层（与旧字段网格同款）
        key_holder = tk.Frame(box, bg=P["surface_inset"], padx=Metrics["gap_m"],
                              pady=Metrics["gap_s"])
        key_holder.pack(fill=tk.X, pady=(6, 0))
        key_grid, next_row = self._slot_fields_grid(
            key_holder, slot, [f for f in SLOT_FIELDS if f[0] in KEY_FIELD_KEYS])
        # 思考强度紧跟关键字段（off=关闭 low/medium/high=思考档 auto=跟默认；
        # 档位直接影响速度与配额，deepseek 默认思考烧配额，故不进折叠区）
        r, c = divmod(next_row, 2)
        tk.Label(key_grid, text="思考强度:", font=(Theme.FAMILY, Type["small"]),
                 bg=P["surface_inset"], fg=P["text_mute"]).grid(
                     row=r, column=c * 2, sticky=tk.W, pady=2)
        self.vars[f"{slot}.thinking"] = tk.StringVar()
        ttk.Combobox(key_grid, textvariable=self.vars[f"{slot}.thinking"],
                     values=THINKING_LABELS, width=14,
                     state="readonly").grid(row=r, column=c * 2 + 1,
                                            sticky=tk.W, padx=(0, 18), pady=2)

        # 高级参数折叠区（控件一次构建；展开用无参 pack() 复用 Tk 记忆位，
        # 收起 pack_forget——只切显隐，不销毁重建，符合去重建惯例）
        adv_btn = tk.Button(box, text=f"▸ {ADV_LABEL}",
                            font=(Theme.FAMILY, Type["small"]),
                            bg=P["surface"], fg=P["text_dim"],
                            activebackground=P["btn_hover"],
                            activeforeground=P["text"],
                            relief=tk.FLAT, bd=0, highlightthickness=0,
                            cursor="hand2", anchor=tk.W)
        adv_btn.pack(fill=tk.X, pady=(6, 0))
        adv_btn.config(command=lambda s=slot, b=adv_btn: self._toggle_adv(s, b))
        adv_holder = tk.Frame(box, bg=P["surface_inset"], padx=Metrics["gap_m"],
                              pady=Metrics["gap_s"])
        adv_holder.pack(fill=tk.X, pady=(4, 0))
        self._slot_fields_grid(
            adv_holder, slot, [f for f in SLOT_FIELDS if f[0] in ADV_FIELD_KEYS])
        adv_holder.pack_forget()   # 默认收起（关键项已常显，见分层注释）
        self._adv_frames[slot] = adv_holder
        self._adv_open[slot] = False

    def _toggle_adv(self, slot, btn):
        """展开/收起高级参数：无参 pack() 按记忆参数复位（本容器最后一个
        子控件，pack 序不变），窗口高度按内容重测"""
        holder = self._adv_frames[slot]
        opened = not self._adv_open.get(slot)
        if opened:
            holder.pack()
            btn.config(text=f"▾ {ADV_LABEL}")
        else:
            holder.pack_forget()
            btn.config(text=f"▸ {ADV_LABEL}")
        self._adv_open[slot] = opened
        self._refit()

    def _refit(self):
        """按内容重测窗口高度（折叠/展开高级参数后调用；下限 640 防折叠态
        窗口空高——Notebook 分页后单页内容已远矮于旧版 860 下限的长列）"""
        try:
            self.update_idletasks()
            self.geometry(f"720x{max(640, self.winfo_reqheight())}")
        except tk.TclError:
            pass  # 窗口已关闭

    # ── 读写 ──────────────────────────────────────────────────────

    def _load_values(self):
        s = self.settings
        self.vars["ai.enabled"].set(bool(s.get("ai", "enabled", default=False)))
        self.vars["ai.budget_per_game"].set(
            str(s.get("ai", "budget_per_game", default=0)))
        self.vars["ai.min_interval"].set(
            str(s.get("ai", "min_interval", default=20)))
        for key in ("death_next_item", "periodic_recheck", "enemy_key_item",
                    "enemy_kda"):
            self.vars[f"triggers.{key}"].set(
                bool(s.get("triggers", key, default=True)))
        self.vars["triggers.kda_threshold"].set(
            str(s.get("triggers", "kda_threshold", default=3.0)))
        for slot in ("system1", "system2"):
            for key, _label, _w, _n in SLOT_FIELDS:
                default = DEFAULTS.get(slot, {}).get(key, "")
                self.vars[f"{slot}.{key}"].set(
                    str(s.get(slot, key, default=default) or default))
            self.vars[f"{slot}.model"].set(str(s.get(slot, "model", default="")))
            self.vars[f"{slot}.fallback_model"].set(
                str(s.get(slot, "fallback_model", default="")))
            thinking = (s.get(slot, "thinking", default="off") or "off").strip().lower()
            label = dict((v, k) for k, v in THINKING_OPTIONS).get(thinking, "关闭")
            self.vars[f"{slot}.thinking"].set(label)
        self._render_data_panel()

    def _save(self):
        s = self.settings
        s.set("ai", "enabled", bool(self.vars["ai.enabled"].get()))
        s.set("ai", "budget_per_game", self._num("ai.budget_per_game", 0, int))
        s.set("ai", "min_interval", self._num("ai.min_interval", 20, float))
        for key in ("death_next_item", "periodic_recheck", "enemy_key_item",
                    "enemy_kda"):
            s.set("triggers", key, bool(self.vars[f"triggers.{key}"].get()))
        s.set("triggers", "kda_threshold",
              self._num("triggers.kda_threshold", 3.0, float))
        for slot in ("system1", "system2"):
            s.set(slot, "model", self.vars[f"{slot}.model"].get().strip())
            s.set(slot, "fallback_model",
                  self.vars[f"{slot}.fallback_model"].get().strip())
            s.set(slot, "thinking",
                  _THINKING_BY_LABEL.get(self.vars[f"{slot}.thinking"].get(),
                                         "off"))
            for key, _label, _w, is_num in SLOT_FIELDS:
                if is_num:
                    s.set(slot, key, self._num(
                        f"{slot}.{key}", DEFAULTS.get(slot, {}).get(key, 0),
                        float))
                else:
                    s.set(slot, key, self.vars[f"{slot}.{key}"].get().strip())
        print("[OK] 设置已保存")
        self.rebuild_engine_fn()

    def _num(self, var_key, default, typ):
        try:
            return typ(self.vars[var_key].get())
        except (TypeError, ValueError):
            return default

    # ── 测试连接（后台线程，绝不阻塞 Tk 主线程） ──────────────────

    def _test(self, slot):
        # 先在 Tk 主线程 snapshot 表单值；工作线程只读普通 dict，不再跨线程
        # 调用 StringVar.get()（Tk 变量不属于线程安全对象）。
        values = {key: self.vars[f"{slot}.{key}"].get()
                  for key in ("model", "base_url", "api_key", "api_key_env",
                              "thinking")}
        self.vars[f"{slot}._test"].set("测试中…")
        lbl = self._test_labels.get(slot)
        if lbl is not None:
            lbl.config(fg=Palette["text_mute"])
        import threading
        threading.Thread(target=self._test_bg, args=(slot, values),
                         daemon=True, name=f"Test-{slot}").start()

    def _test_bg(self, slot, values):
        """表单当前值写入探针 settings（不落盘），后台发起真实请求。

        线程边界（分组化重构修复）：结果回调绝不从工作线程直接碰 Tk——
        原实现 self.after 就是从工作线程调 Tcl，非线程安全。有共享
        ui_queue 时投 ui_queue.put(done)（主窗口轮询链在主线程消费）；
        无 ui_queue 时投本地 inbox，窗口自身 _poll_ui_inbox 轮询执行。
        两条路都保证 done 只在主线程跑。"""
        probe = _ProbeSettings(self.settings)
        self._apply_slot_to(probe, slot, values)
        from hexa.ai.client import LLMClient
        result = LLMClient(probe, slot).test_connection()
        done = lambda: self._apply_test_result(slot, result)
        if self.ui_queue is not None:
            self.ui_queue.put(done)
        else:
            self._ui_inbox.put(done)

    def _apply_test_result(self, slot, result):
        """测试结果上屏（只在主线程跑，见 _test_bg 线程边界注释）"""
        try:
            lbl = self._test_labels.get(slot)
            color = Palette["text_mute"]
            # ✓/✗ 单色字形（原为彩色 emoji，与全链去 emoji 口径一致）；
            # 成功/失败由文字色承担
            if result.get("ok"):
                self.vars[f"{slot}._test"].set(
                    f"✓ {result['latency']}s ({result['model']})")
                color = Palette["success"]
            else:
                self.vars[f"{slot}._test"].set(
                    f"✗ {result.get('error', '失败')[:40]}")
                color = Palette["error"]
            if lbl is not None:
                lbl.config(fg=color)
        except tk.TclError:
            pass  # 窗口已关闭

    def _poll_ui_inbox(self):
        """无共享队列时的本地回投泵：主线程 after 轮询 inbox 逐个执行回调"""
        try:
            while True:
                fn = self._ui_inbox.get_nowait()
                try:
                    fn()
                except tk.TclError:
                    pass  # 窗口已关闭，回调里碰控件会炸，吞掉
                except Exception as e:  # noqa: BLE001 —— 回调异常不杀轮询链
                    print(f"[WARN] 设置窗口 UI 回调异常: {e}")
        except queue.Empty:
            pass
        try:
            self.after(100, self._poll_ui_inbox)
        except tk.TclError:
            pass  # 窗口已销毁，终止轮询链

    def _apply_slot_to(self, target, slot, values=None):
        def value(key):
            if values is not None:
                return values.get(key, "")
            return self.vars[f"{slot}.{key}"].get()

        for key in ("model", "base_url", "api_key", "api_key_env"):
            target.set(slot, key, value(key).strip())
        target.set(slot, "thinking",
                   _THINKING_BY_LABEL.get(value("thinking"), "off"))

    # ── 仪表轮询 ──────────────────────────────────────────────────

    def _poll_stats(self):
        try:
            st = self.engine_stats_fn() or {}
            self.lbl_cost.config(text=(
                f"本局: {st.get('calls', 0)} 次调用 / ¥{st.get('cost_game', 0):.4f}   "
                f"累计: ¥{st.get('cost_total', 0):.4f}   "
                f"上下文: {st.get('ctx_source', '-')}   模式: {st.get('mode', '-')}"))
        except tk.TclError:
            return  # 窗口已销毁，终止轮询链
        except Exception:
            pass
        try:
            self.after(2000, self._poll_stats)
        except tk.TclError:
            pass

    def _render_data_panel(self):
        """数据状态：版本/新鲜度常显，>7 天黄标。

        N6 断链修复后英雄先验有了上游脚本，纳入与 builds 同款的当天监控
        （此前只盯 builds 目录 mtime，hero_augments.csv 是全项目最旧资产
        却无人报警）。任一资产缺文件/超 7 天 → 整卡黄标。
        分组化重构补套路缓存 cache/strategies/index.json：口径与 builds/
        prior 不同——**未配置不黄标**（可选数据源，没抓过不算事故），在场
        且 >7 天才计入黄标；日期/release 能读则读（index.json 的
        fetched_at/release 字段，读坏退 mtime 日期）。
        海斗出装（海斗为主案 20261207）纳入同款可选源口径：状态读 kb
        启动装载属性（防御式 getattr，与知识库同源）；黄标年龄取本地抓取
        日期（站点数据日期只展示不报警，T4 CR 第 1 轮），解析失败退
        index.json mtime（复用 _fresh）；未缓存不黄标，在场且 >7 天才
        计入。OP.GG builds 行保留——它现在是兜底源的版本。
        """
        kb = self.kb
        import datetime
        import json

        def _fresh(rel: str):
            """(日期串, 天数)；缺文件 → (None, None)"""
            try:
                mtime = kb.data_dir.joinpath(rel).stat().st_mtime
                d = datetime.date.fromtimestamp(mtime)
                return d.isoformat(), (datetime.date.today() - d).days
            except OSError:
                return None, None

        builds_date, builds_age = _fresh("builds")
        prior_date, prior_age = _fresh("hero_augments.csv")

        # 套路缓存：mtime 管新鲜度（与 _fresh 同款），日期/release 读字段
        strat_rel = "cache/strategies/index.json"
        strat_date, strat_age = _fresh(strat_rel)
        strat_release, strat_fetched = "", ""
        try:
            doc = json.loads(
                kb.data_dir.joinpath(strat_rel).read_text(encoding="utf-8"))
            strat_release = str(doc.get("release") or "")
            strat_fetched = str(doc.get("fetched_at") or "")
        except (OSError, ValueError):
            pass  # 缺文件/坏 JSON：可选数据源静默降级（与加载器同姿态）
        if not strat_fetched:
            strat_fetched = strat_date or ""

        strat_txt = "未配置（scripts/fetch_strategies.py 抓取后生成）"
        if strat_date is not None:
            mark = ""
            if strat_age is not None and strat_age > 7:
                mark = "，超 7 天建议重抓"
            age_txt = f"，{strat_age} 天前" if strat_age is not None else ""
            rel_txt = f"release {strat_release} · " if strat_release else ""
            strat_txt = f"{rel_txt}抓取 {strat_fetched or '未知'}{age_txt}{mark}"

        # 海斗出装：kb 属性防御式读。黄标口径＝本地最近一次全量抓取日期
        # （T4 CR 第 1 轮：站点数据日期是站方更新节奏，只展示不报警；
        # 超 7 天没抓到才说明刷新一直失败/没网）；抓取日期缺失/解析失败
        # 退 index.json mtime 年龄（复用 _fresh）
        hd_version = str(getattr(kb, "haidou_version", "") or "")
        hd_data_date = str(getattr(kb, "haidou_data_date", "") or "")
        hd_fetched = str(getattr(kb, "haidou_fetched_at", "") or "")
        hd_counts = getattr(kb, "haidou_counts", None) or {}
        hd_fetch_age = None
        if hd_fetched:
            try:
                hd_fetch_age = (datetime.date.today()
                                - datetime.date.fromisoformat(
                                    hd_fetched[:10])).days
            except ValueError:
                hd_fetch_age = None
        if hd_fetch_age is None:
            hd_fetch_age = _fresh("cache/haidou/index.json")[1]
        if hd_version or hd_fetched:
            hd_mark = ""
            if hd_fetch_age is not None and hd_fetch_age > 7:
                hd_mark = "，缓存超 7 天建议重抓"
            hd_txt = (f"海斗出装: {hd_version or '-'}"
                      f"（数据日期 {hd_data_date or '未知'}，"
                      f"抓取 {hd_fetched or '未知'}，"
                      f"主源 {hd_counts.get('primary', 0)} / "
                      f"回退 OP.GG {hd_counts.get('fallback', 0)}）{hd_mark}")
        else:
            hd_txt = ("海斗出装: 未缓存（scripts/fetch_haidou.py 抓取后启用，"
                      "未缓存时出装走 OP.GG）")

        stale = any(a is None or a > 7 for a in (builds_age, prior_age))
        if strat_age is not None and strat_age > 7:
            stale = True
        if ((hd_version or hd_fetched) and hd_fetch_age is not None
                and hd_fetch_age > 7):
            stale = True
        color = Palette["warning"] if stale else Palette["text_dim"]
        prior_txt = ("未知" if prior_date is None
                     else f"{prior_date}，{prior_age} 天前")
        self.lbl_data.config(text=(
            f"DD 装备库: {kb.dd_version or '-'}   OP.GG builds: "
            f"{kb.builds_patch or '-'}（抓取 {kb.builds_fetched or builds_date or '未知'}）\n"
            f"英雄先验: {len(kb.hero_augments)} 名 / {len(kb.augment_names)} 海克斯"
            f"（抓取 {prior_txt}）   语义标签: {len(kb.augment_tags)}"
            f"   装备: {len(kb.items)}\n"
            f"套路缓存: {strat_txt}\n"
            f"{hd_txt}"),
            fg=color)
