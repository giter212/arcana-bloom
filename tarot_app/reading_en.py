from __future__ import annotations

from .cards_en import display_name


def meaning_block(card: dict, reversed_flag: bool) -> dict:
    return card["reversed"] if reversed_flag else card["upright"]


def orientation_text(reversed_flag: bool) -> str:
    return "Reversed" if reversed_flag else "Upright"


def single_scene_text(card: dict, reversed_flag: bool) -> str:
    name = display_name(card)
    if reversed_flag:
        return (
            f"{name} reversed usually points to something you already know is off, "
            "but have not fully acted on yet."
        )
    return (
        f"{name} upright usually means there is still room here, "
        "but it needs clear eyes more than urgency."
    )


def three_overview_text() -> str:
    return "Taken together, these cards are less about prediction and more about pattern."


def single_reading_text(card: dict, reversed_flag: bool) -> tuple[str, str, str]:
    meaning = meaning_block(card, reversed_flag)
    name = display_name(card)
    orientation = orientation_text(reversed_flag)

    summary = f"{name} · {orientation}\n\n{meaning['message']}"
    interpretation = f"{meaning['focus']}\n\n{single_scene_text(card, reversed_flag)}"
    advice = meaning["advice"]
    return summary, interpretation, advice


def three_reading_text(cards: list[dict], orientations: list[bool]) -> tuple[str, str, str]:
    positions = ["What the past set up", "What is stuck now", "Where this is likely heading"]
    summary_lines: list[str] = []
    interpretation_parts: list[str] = []

    for label, card, reversed_flag in zip(positions, cards, orientations, strict=True):
        meaning = meaning_block(card, reversed_flag)
        summary_lines.append(
            f"{label}: {display_name(card)} · {orientation_text(reversed_flag)}\n"
            f"{meaning['message']}"
        )
        interpretation_parts.append(
            f"{label}\n"
            f"In real life, this looks more like: {meaning['focus']}\n"
            f"A better next move would be: {meaning['advice']}"
        )

    dominant = cards[-1]
    dominant_meaning = meaning_block(dominant, orientations[-1])
    advice = (
        f"{three_overview_text()}\n"
        f"{three_example_text(cards, orientations)}\n\n"
        f"If you do not want to keep burning energy in the same place, start here: {dominant_meaning['advice']}"
    )
    interpretation = "\n\n".join(interpretation_parts)
    return "\n\n".join(summary_lines), interpretation, advice


def three_example_text(cards: list[dict], orientations: list[bool]) -> str:
    lead_card = cards[-1]
    lead_meaning = meaning_block(lead_card, orientations[-1])
    return (
        "If this is about a relationship, the pattern is usually familiar: "
        "one person is already tired, the other is still avoiding the real issue, "
        "and nothing truly moves because the practical problem stays untouched. "
        f"The last card, {display_name(lead_card)}, points back to the same thing: {lead_meaning['focus']}"
    )
