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


def run_astar(maze: Maze, start: Position, heuristic_name: str = "Manhattan") -> SearchResult:
    t0 = perf_counter()
    heuristic_fn = HEURISTICS[heuristic_name]
    target_exit = maze.nearest_exit(start, heuristic_fn)

    g_score: dict[Position, float] = {start: 0.0}
    parent: dict[Position, Position | None] = {start: None}

    pq: list[tuple[float, int, Position]] = []
    counter = 0
    heapq.heappush(pq, (heuristic_fn(start, target_exit), counter, start))
    closed: set[Position] = set()
    visited_order: list[Position] = []
    expanded_children_counts: list[int] = []

    goal: Position | None = None
    while pq:
        _f, _k, cur = heapq.heappop(pq)
        if cur in closed:
            continue
        closed.add(cur)
        visited_order.append(cur)

        if cur in maze.exits:
            goal = cur
            break

        new_children = 0
        for nxt in maze.neighbors(cur):
            tentative_g = g_score[cur] + 1.0
            if tentative_g < g_score.get(nxt, float("inf")):
                g_score[nxt] = tentative_g
                parent[nxt] = cur
                counter += 1
                f_score = tentative_g + heuristic_fn(nxt, target_exit)
                heapq.heappush(pq, (f_score, counter, nxt))
                new_children += 1
        expanded_children_counts.append(new_children)

    elapsed_ms = (perf_counter() - t0) * 1000
    success = goal is not None
    path = _rebuild_path(parent, goal) if goal else []
    return SearchResult(
        algorithm="A*",
        heuristic=heuristic_name,
        start=start,
        goal=goal,
        success=success,
        path=path,
        visited_order=visited_order,
        expanded_children_counts=expanded_children_counts,
        elapsed_ms=elapsed_ms,
    )

