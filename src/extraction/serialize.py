from .schema import EventRecord


def serialize(events: list[EventRecord]) -> str:
    """Serialize text-ordered events for the System B input."""
    parts = []
    for event in events:
        players = "->".join(p for p in (event.passer, event.scorer) if p)
        fields = [f"[{event.order}]", f"Q{event.quarter}" if event.quarter else "",
                  event.event_type, players, f"{event.yards} yds" if event.yards is not None else ""]
        parts.append(" ".join(filter(None, fields)))
    return " ".join(parts)
