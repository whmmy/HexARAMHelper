"""套路友好提示的唯一渲染口径（overlay 与复盘共用）。

套路是主推荐旁的可选补充，不是第四条选卡建议；因此统一使用
「可以顺…玩」的朋友式文案，并把作者的「必选」组降为「核心」，
其余组一律「可配」，避免把推荐语气误读成硬性指令。
"""


def format_fit_line(fit: dict) -> str:
    """fit → 一行短评；空 fit/空名返回空串。

    只消费引擎已校验并截断的数据，不在这里做语义判断或引入新事实。
    纯函数，供 overlay 与复盘离线断言。
    """
    if not fit:
        return ""
    name = str(fit.get("name") or "").strip()
    if not name:
        return ""
    tip = str(fit.get("tip") or "").strip()[:40]
    augments = [str(a).strip() for a in (fit.get("augments") or []) if a]
    group = str(fit.get("group_title") or "").strip()
    label = "核心" if group == "必选" else "可配"
    text = f"可以顺「{name}」玩"
    if tip:
        text += f"：{tip}"
    if augments:
        text += f"（{label}：{'、'.join(augments)}）"
    return text
