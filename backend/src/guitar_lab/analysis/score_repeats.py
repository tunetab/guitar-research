"""Expand simple GP written repeats into playback visits. Reject unsupported notation."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol


class RepeatHeader(Protocol):
    length: int
    isRepeatOpen: bool
    repeatClose: int
    repeatAlternative: int


@dataclass(frozen=True)
class MeasureVisit:
    measure: int
    occurrence: int
    playback_start_tick: int
    length_ticks: int


def unfold_measures(headers: Sequence[RepeatHeader]) -> list[MeasureVisit]:
    """GP repeatClose counts additional plays. Coordinates use written measure indices.

    Supports one open repeat at a time, including repeats across multiple measures.
    Alternate endings, nested repeats and implicit repeat starts need separate handling.
    """
    if any(h.repeatAlternative for h in headers):
        raise ValueError("Alternate endings are not supported")
    visits: list[MeasureVisit] = []
    counts = [0] * len(headers)
    index = tick = iteration = 0
    opened: int | None = None
    while index < len(headers):
        header = headers[index]
        if header.length <= 0 or header.repeatClose > 32:
            raise ValueError("Invalid measure length or repeat count")
        if header.isRepeatOpen:
            if opened is not None and opened != index:
                raise ValueError("Nested repeats are not supported")
            opened = index
        counts[index] += 1
        visits.append(MeasureVisit(index + 1, counts[index], tick, header.length))
        tick += header.length
        if header.repeatClose >= 0:
            if opened is None:
                raise ValueError("Implicit repeat start is not supported")
            if iteration < header.repeatClose:
                iteration += 1
                index = opened
                continue
            opened, iteration = None, 0
        index += 1
    if opened is not None:
        raise ValueError("Unclosed repeat")
    return visits
