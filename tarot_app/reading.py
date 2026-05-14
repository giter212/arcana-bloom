from __future__ import annotations

from .cards import display_name


def meaning_block(card: dict, reversed_flag: bool) -> dict:
    return card["reversed"] if reversed_flag else card["upright"]


def orientation_text(reversed_flag: bool) -> str:
    return "逆位" if reversed_flag else "正位"


def single_scene_text(card: dict, reversed_flag: bool) -> str:
    name = display_name(card)
    if reversed_flag:
        return (
            f"{name}逆位更像是在说，你可能已经发现不对了，只是还没舍得停。"
            "很多时候不是没问题，而是一直拖着不处理。"
        )
    return (
        f"{name}正位更像是在提醒你，这件事还有空间，但别急着要结果。"
        "先把当下最真实的感受和现实情况看清，会比硬往前推更稳。"
    )


def three_overview_text() -> str:
    return "三张牌连起来看，不是在下结论，而是在告诉你这件事为什么会变成现在这样。"


def single_reading_text(card: dict, reversed_flag: bool) -> tuple[str, str, str]:
    meaning = meaning_block(card, reversed_flag)
    name = display_name(card)
    orientation = orientation_text(reversed_flag)

    summary = (
        f"{name} · {orientation}\n\n"
        f"{meaning['message']}"
    )
    interpretation = (
        f"{meaning['focus']}\n\n"
        f"{single_scene_text(card, reversed_flag)}"
    )
    advice = (
        f"{meaning['advice']}"
    )
    return summary, interpretation, advice


def three_reading_text(cards: list[dict], orientations: list[bool]) -> tuple[str, str, str]:
    positions = ["过去留下了什么", "现在卡在哪里", "接下来会怎么发展"]
    summary_lines: list[str] = []
    interpretation_parts: list[str] = []

    for label, card, reversed_flag in zip(positions, cards, orientations, strict=True):
        meaning = meaning_block(card, reversed_flag)
        summary_lines.append(
            f"{label}：{display_name(card)} · {orientation_text(reversed_flag)}\n"
            f"{meaning['message']}"
        )
        interpretation_parts.append(
            f"{label}\n"
            f"现实里更像是：{meaning['focus']}\n"
            f"更合适的处理方式：{meaning['advice']}"
        )

    dominant = cards[-1]
    dominant_meaning = meaning_block(dominant, orientations[-1])
    advice = (
        f"{three_overview_text()}\n"
        f"{three_example_text(cards, orientations)}\n\n"
        f"如果你不想继续耗在原地，接下来更适合：{dominant_meaning['advice']}"
    )
    interpretation = "\n\n".join(interpretation_parts)
    return "\n\n".join(summary_lines), interpretation, advice


def three_example_text(cards: list[dict], orientations: list[bool]) -> str:
    lead_card = cards[-1]
    lead_meaning = meaning_block(lead_card, orientations[-1])
    return (
        "如果你问的是关系，这组牌通常会对应一种很熟悉的状态："
        "一方已经累了，另一方却还在回避；嘴上没说散，现实里却一直没有真正往前。"
        f"尤其最后这张{display_name(lead_card)}，更像是在提醒你，真正要处理的不是表面情绪，"
        f"而是{lead_meaning['focus']}"
    )
