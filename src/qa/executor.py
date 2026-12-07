"""Execute symbolic QA programs against one passage's scoring events."""
from collections.abc import Sequence

from src.extraction.schema import EventRecord

from .program import AbstainReason, EventFilter, Program


def normalize_name(name: str) -> str:
    return " ".join(name.casefold().replace("’", "'").split())


def filter_events(
    events: Sequence[EventRecord], filters: EventFilter,
) -> tuple[list[EventRecord], AbstainReason | None]:
    kinds = filters.get("event_type")
    candidates = [event for event in events if kinds is None or event.event_type in kinds]
    quarter = filters.get("quarter")
    lower, upper = filters.get("yards_min"), filters.get("yards_max")
    player = filters.get("player")
    if player is not None:
        name = normalize_name(player["name"])
        if " " not in name:
            names = {normalize_name(value) for event in candidates
                     if (value := getattr(event, player["field"])) and value.strip()}
            matches = {value for value in names if value.split()[-1] == name}
            if len(matches) > 1:
                return [], "unsupported"
            name = next(iter(matches), name)

    selected = []
    for event in candidates:
        checks = []
        if quarter is not None:
            checks.append(None if event.quarter is None else event.quarter in quarter)
        if player is not None:
            value = getattr(event, player["field"])
            checks.append(None if not value else normalize_name(value) == name)
        if lower is not None:
            checks.append(None if event.yards is None else event.yards >= lower)
        if upper is not None:
            checks.append(None if event.yards is None else event.yards <= upper)
        if False in checks:
            continue
        if None in checks:
            return [], "missing_field"
        selected.append(event)
    return (selected, None) if selected else ([], "no_records")


def evaluate(program: Program, events: Sequence[EventRecord]) -> tuple[int | str | None, AbstainReason | None]:
    op = program["op"]
    if op == "diff":
        args = program.get("args", [])
        if len(args) != 2:
            return None, "unsupported"
        left, reason = evaluate(args[0], events)
        if reason is not None:
            return None, reason
        right, reason = evaluate(args[1], events)
        if reason is not None:
            return None, reason
        if isinstance(left, int) and isinstance(right, int):
            return left - right, None
        return None, "unsupported"

    selected, reason = filter_events(events, program.get("filter", {}))
    if reason is not None:
        return None, reason
    if op == "count":
        return len(selected), None

    if op == "nth":
        n = program.get("n", 0)
        if n < -1 or n == 0:
            return None, "unsupported"
        if n > len(selected):
            return None, "no_records"
        ordered = sorted(selected, key=lambda event: event.order)
        order = ordered[n - 1 if n > 0 else n].order
        matches = [event for event in ordered if event.order == order]
    elif op in ("max", "min", "argmax", "argmin") and program.get("key") == "yards":
        yards = [event.yards for event in selected if event.yards is not None]
        if len(yards) != len(selected):
            return None, "missing_field"
        extreme = max(yards) if op in ("max", "argmax") else min(yards)
        if op in ("max", "min"):
            return extreme, None
        matches = [event for event in selected if event.yards == extreme]
    else:
        return None, "unsupported"

    if len(matches) > 1:
        return None, "tie"
    target = program.get("target")
    if target not in ("scorer", "passer"):
        return None, "unsupported"
    name = getattr(matches[0], target)
    return (name, None) if name else (None, "missing_field")


def execute(program: Program, events: Sequence[EventRecord]) -> tuple[list[str] | None, AbstainReason | None]:
    answer, reason = evaluate(program, events)
    return ([str(answer)], None) if answer is not None else (None, reason)
