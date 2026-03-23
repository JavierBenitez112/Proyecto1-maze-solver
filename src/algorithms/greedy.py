from __future__ import annotations

import heapq
from time import perf_counter

from src.algorithms.heuristics import HEURISTICS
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


def run_greedy(maze: Maze, start: Position, heuristic_name: str = "Manhattan") -> SearchResult:
    t0 = perf_counter()
    heuristic_fn = HEURISTICS[heuristic_name]
    target_exit = maze.nearest_exit(start, heuristic_fn)

    pq: list[tuple[float, int, Position]] = []
    counter = 0
    heapq.heappush(pq, (heuristic_fn(start, target_exit), counter, start))
    visited = {start}
    parent: dict[Position, Position | None] = {start: None}
    visited_order: list[Position] = []
    expanded_children_counts: list[int] = []

    goal: Position | None = None
    while pq:
        _h, _k, cur = heapq.heappop(pq)
        visited_order.append(cur)
        if cur in maze.exits:
            goal = cur
            break

        new_children = 0
        for nxt in maze.neighbors(cur):
            if nxt not in visited:
                visited.add(nxt)
                parent[nxt] = cur
                counter += 1
                heapq.heappush(pq, (heuristic_fn(nxt, target_exit), counter, nxt))
                new_children += 1
        expanded_children_counts.append(new_children)

    elapsed_ms = (perf_counter() - t0) * 1000
    success = goal is not None
    path = _rebuild_path(parent, goal) if goal else []
    return SearchResult(
        algorithm="Greedy",
        heuristic=heuristic_name,
        start=start,
        goal=goal,
        success=success,
        path=path,
        visited_order=visited_order,
        expanded_children_counts=expanded_children_counts,
        elapsed_ms=elapsed_ms,
    )

