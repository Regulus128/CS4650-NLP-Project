"""Run the symbolic part of System C on a synthetic passage with no dependencies."""

from src.extraction.extractor import extract
from src.qa.executor import execute
from src.qa.parser import parse


def main():
    passage = (
        "In the first quarter, Alex Lee kicked a 29-yard field goal. "
        "In the third quarter, Lee kicked a 43-yard field goal."
    )
    question = "How many yards was the longest field goal?"
    print(passage)
    print(question)

    events = extract("demo", passage)
    for event in events:
        print(f"  Q{event.quarter}  {event.event_type}  {event.scorer}  {event.yards} yards")

    parsed = parse(question)
    if parsed is None:
        raise ValueError("The example question did not match a template")
    answer, reason = execute(parsed.program, events)
    if answer is None:
        raise ValueError(f"The executor abstained: {reason}")
    print(f"{parsed.template_id} ({parsed.program['op']}) → {', '.join(answer)}")


if __name__ == "__main__":
    main()
