from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

Position = tuple[int, int]


@dataclass
class SearchResult:
    algorithm: str
    heuristic: str | None
    start: Position
    goal: Position | None
    success: bool
    path: list[Position] = field(default_factory=list)
    visited_order: list[Position] = field(default_factory=list)
    expanded_children_counts: list[int] = field(default_factory=list)
    elapsed_ms: float = 0.0

    @property
    def nodes_explored(self) -> int:
        return len(self.visited_order)

    @property
    def path_length(self) -> int:
        return len(self.path)


SearchFn = Callable[..., SearchResult]

