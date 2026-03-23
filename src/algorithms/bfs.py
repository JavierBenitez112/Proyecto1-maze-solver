from __future__ import annotations

from collections import deque
from time import perf_counter

from src.core.maze import Maze
from src.core.types import Position, SearchResult


def _rebuild_path(parent: dict[Position, Position | None], goal: Position) -> list[Position]:
    path: list[Position] = []
    cur: Position | None = goal
    while cur is not None:
        path.append(cur)
        cur = parent[cur]
    path.reverse()
    return path


def run_bfs(maze: Maze, start: Position, *_args, **_kwargs) -> SearchResult:
    t0 = perf_counter()
    q = deque([start])
    visited = {start}
    parent: dict[Position, Position | None] = {start: None}
    visited_order: list[Position] = []
    expanded_children_counts: list[int] = []

    goal: Position | None = None
    while q:
        cur = q.popleft()
        visited_order.append(cur)
        if cur in maze.exits:
            goal = cur
            break

        new_children = 0
        for nxt in maze.neighbors(cur):
            if nxt not in visited:
                visited.add(nxt)
                parent[nxt] = cur
                q.append(nxt)
                new_children += 1
        expanded_children_counts.append(new_children)

    elapsed_ms = (perf_counter() - t0) * 1000
    success = goal is not None
    path = _rebuild_path(parent, goal) if goal else []
    return SearchResult(
        algorithm="BFS",
        heuristic=None,
        start=start,
        goal=goal,
        success=success,
        path=path,
        visited_order=visited_order,
        expanded_children_counts=expanded_children_counts,
        elapsed_ms=elapsed_ms,
    )

