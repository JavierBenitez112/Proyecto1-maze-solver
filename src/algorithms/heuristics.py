from __future__ import annotations

import math

from src.core.types import Position


def manhattan(a: Position, b: Position) -> float:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def euclidean(a: Position, b: Position) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


HEURISTICS = {
    "Manhattan": manhattan,
    "Euclidean": euclidean,
}

