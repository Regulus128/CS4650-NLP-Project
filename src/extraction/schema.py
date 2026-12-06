"""Shared scoring-play record. Character offsets are half-open."""
from dataclasses import dataclass
from typing import Literal

EventType = Literal["pass_td", "rush_td", "fg", "int_return_td", "fumble_return_td",
                    "kick_return_td", "punt_return_td", "other_td", "safety"]


@dataclass(frozen=True)
class EventRecord:
    event_id: str
    order: int
    sent_idx: int
    char_span: tuple[int, int]
    quarter: int | None
    team: str | None
    event_type: EventType
    scorer: str | None
    passer: str | None
    yards: int | None
    text: str
