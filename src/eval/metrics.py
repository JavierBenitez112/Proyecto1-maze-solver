from __future__ import annotations

from dataclasses import asdict
from typing import Any

import pandas as pd

from src.algorithms import ALGORITHM_REGISTRY
from src.core.maze import Maze
from src.core.types import Position, SearchResult


def estimate_effective_branching(nodes_explored: int, depth: int) -> float:
    if depth <= 0 or nodes_explored <= 1:
        return 0.0

    target = float(nodes_explored)
    lo, hi = 1e-6, 4.0

    def series_sum(b: float) -> float:
        if abs(b - 1.0) < 1e-9:
            return float(depth + 1)
        try:
            return (b ** (depth + 1) - 1.0) / (b - 1.0)
        except OverflowError:
            return float('inf')

    while series_sum(hi) < target and hi < 10.0:
        hi *= 2.0

    for _ in range(60):
        mid = (lo + hi) / 2
        s = series_sum(mid)
        if s < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def compute_branching_stats(result: SearchResult) -> dict[str, float]:
    counts = result.expanded_children_counts
    avg_branching = float(sum(counts) / len(counts)) if counts else 0.0
    depth = max(result.path_length - 1, 0)
    b_effective = estimate_effective_branching(result.nodes_explored, depth)
    return {
        "avg_branching": avg_branching,
        "effective_branching": b_effective,
    }


def run_single(
    maze: Maze,
    algorithm: str,
    start: Position,
    heuristic: str = "Manhattan",
) -> SearchResult:
    fn = ALGORITHM_REGISTRY[algorithm]
    if algorithm in {"Greedy", "A*"}:
        return fn(maze, start, heuristic)
    return fn(maze, start)


def result_to_row(result: SearchResult) -> dict[str, Any]:
    branch = compute_branching_stats(result)
    row = {
        "algorithm": result.algorithm,
        "heuristic": result.heuristic or "-",
        "success": result.success,
        "start": result.start,
        "goal": result.goal,
        "nodes_explored": result.nodes_explored,
        "path_length": result.path_length,
        "elapsed_ms": result.elapsed_ms,
        "avg_branching": branch["avg_branching"],
        "effective_branching": branch["effective_branching"],
    }
    return row


def compare_algorithms(
    maze: Maze,
    start: Position,
    heuristic: str = "Manhattan",
    algorithms: list[str] | None = None,
) -> tuple[list[SearchResult], pd.DataFrame]:
    selected = algorithms or list(ALGORITHM_REGISTRY.keys())
    results: list[SearchResult] = []
    for name in selected:
        result = run_single(maze, name, start, heuristic=heuristic)
        results.append(result)
    rows = [result_to_row(r) for r in results]
    df = pd.DataFrame(rows)
    return results, df


def export_results_jsonable(results: list[SearchResult]) -> list[dict[str, Any]]:
    payload: list[dict[str, Any]] = []
    for r in results:
        item = asdict(r)
        item["nodes_explored"] = r.nodes_explored
        item["path_length"] = r.path_length
        item.update(compute_branching_stats(r))
        payload.append(item)
    return payload

