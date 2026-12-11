"""Plans: ordered lists of steps that are previewed first and applied only on request.

Every tool in this repository builds a plan, prints it, and changes nothing
unless it is run with --apply. Steps that cannot be automated are part of the
plan too, marked MANUAL, so the printed plan is the full checklist.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


@dataclass
class Step:
    description: str
    action: Callable[[], Any] | None = None  # None means a manual step

    @property
    def manual(self) -> bool:
        return self.action is None


def run(steps: list[Step], apply: bool, log: Callable[[str], None] = print) -> list[str]:
    """Preview or apply steps in order. Returns the log lines, ready to paste into a request.

    Stops at the first failing step, so later steps never run on a half-finished state.
    """
    lines: list[str] = []

    def emit(line: str) -> None:
        lines.append(line)
        log(line)

    for number, step in enumerate(steps, start=1):
        if step.manual:
            emit(f"[{number:02}] MANUAL  {step.description}")
        elif not apply:
            emit(f"[{number:02}] PLAN    {step.description}")
        else:
            try:
                step.action()
            except Exception as error:  # report which step failed, then stop
                emit(f"[{number:02}] FAILED  {step.description}: {error}")
                emit("Stopped. Fix the cause and run again; finished steps are safe to repeat or skip.")
                raise
            emit(f"[{number:02}] DONE    {step.description}")

    if not apply:
        emit("Preview only. Nothing was changed. Run again with --apply to make these changes.")
    return lines
