"""桌面 UI 共用组件（纯表现层，不依赖 session/业务状态）。

所有组件一次构建，更新只改 config；颜色与字体只从 theme 取，禁止在本
模块写字面量色值。主窗口、设置窗口与 overlay 共用同一套视觉词汇。
"""
import tkinter as tk

from hexa.ui.theme import Metrics, Palette, Theme, Type


class PageNav:
    """顶部页面导航：本局 / 复盘 / 数据。激活态用强调色底与文字。"""

    def __init__(self, parent, items, on_change):
        self.frame = tk.Frame(parent, bg=Palette["bg"])
        self.buttons = {}
        self.on_change = on_change
        self.active = None
        for key, label in items:
            btn = tk.Button(
                self.frame, text=label, command=lambda k=key: self.select(k),
                font=(Theme.FAMILY, Type["body"], "bold"),
                bg=Palette["bg"], fg=Palette["text_mute"],
                activebackground=Palette["surface"],
                activeforeground=Palette["text"], relief=tk.FLAT,
                bd=0, padx=14, pady=5, cursor="hand2")
            btn.pack(side=tk.LEFT, padx=(0, 4))
            self.buttons[key] = btn

    def select(self, key):
        if key == self.active:
            return
        self.active = key
        for name, btn in self.buttons.items():
            active = name == key
            btn.config(
                bg=Palette["accent_dim"] if active else Palette["bg"],
                fg=Palette["accent"] if active else Palette["text_mute"])
        if self.on_change:
            self.on_change(key)


def page_heading(parent, title, subtitle=""):
    """页面标题 + 一句副标题（主窗口三个页面共用）。"""
    frame = tk.Frame(parent, bg=Palette["bg"])
    frame.pack(fill=tk.X, pady=(2, 8))
    tk.Label(frame, text=title, font=(Theme.FAMILY, Type["display"], "bold"),
             bg=Palette["bg"], fg=Palette["text"], anchor="w").pack(
                 side=tk.LEFT)
    if subtitle:
        tk.Label(frame, text=subtitle, font=(Theme.FAMILY, Type["small"]),
                 bg=Palette["bg"], fg=Palette["text_mute"],
                 anchor="w").pack(side=tk.LEFT, padx=(Metrics["gap_l"], 0))
    return frame


def stat_tile(parent, label, value="‑", tone="text"):
    """数据页小指标块；tone 只取 theme token 名。"""
    outer = tk.Frame(parent, bg=Palette["line"])
    inner = tk.Frame(outer, bg=Palette["surface"], padx=10, pady=8)
    inner.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)
    tk.Label(inner, text=label, font=(Theme.FAMILY, Type["small"]),
             bg=Palette["surface"], fg=Palette["text_mute"],
             anchor="w").pack(fill=tk.X)
    value_label = tk.Label(inner, text=value,
                           font=(Theme.FAMILY, Type["title"], "bold"),
                           bg=Palette["surface"],
                           fg=Palette.get(tone, Palette["text"]),
                           anchor="w", justify=tk.LEFT)
    value_label.pack(fill=tk.X, pady=(3, 0))
    return inner, value_label
