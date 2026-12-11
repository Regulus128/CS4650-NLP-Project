"""Shared JSON-compatible representation of a symbolic QA program."""
from typing import Literal, NotRequired, TypedDict

from src.extraction.schema import EventType


PlayerRole = Literal["scorer", "passer"]
AbstainReason = Literal["no_parse", "no_records", "missing_field", "tie", "unsupported", "template_disabled"]


class PlayerFilter(TypedDict):
    field: PlayerRole
    name: str


class EventFilter(TypedDict, total=False):
    event_type: list[EventType]
    quarter: list[int] | None
    player: PlayerFilter | None
    yards_min: int | None
    yards_max: int | None


class Program(TypedDict):
    op: Literal["count", "max", "min", "argmax", "argmin", "nth", "diff"]
    filter: NotRequired[EventFilter]
    key: NotRequired[Literal["yards"]]
    target: NotRequired[PlayerRole]
    n: NotRequired[int]
    args: NotRequired[list["Program"]]
