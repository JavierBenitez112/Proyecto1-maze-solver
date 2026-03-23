from __future__ import annotations

import random

import pandas as pd

from src.algorithms import ALGORITHM_REGISTRY
from src.core.maze import Maze
from src.core.types import Position
from src.eval.metrics import result_to_row, run_single


def choose_random_starts(
    maze: Maze,
    n: int,
    seed: int | None = None,
) -> list[Position]:
    rng = random.Random(seed)
    candidates = [
        pos
        for pos in maze.all_walkable_cells()
        if pos not in set(maze.exits)
    ]
    if not candidates:
        return []
    if n >= len(candidates):
        return candidates
    return rng.sample(candidates, n)


def run_random_simulation(
    maze: Maze,
    n_starts: int,
    heuristic: str = "Manhattan",
    seed: int | None = None,
    algorithms: list[str] | None = None,
) -> pd.DataFrame:
    starts = choose_random_starts(maze, n_starts, seed=seed)
    selected = algorithms or list(ALGORITHM_REGISTRY.keys())
    rows: list[dict] = []

    for start in starts:
        for algo in selected:
            result = run_single(maze, algo, start, heuristic=heuristic)
            row = result_to_row(result)
            row["simulation_start"] = start
            rows.append(row)

    return pd.DataFrame(rows)


def summarize_simulation(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df

    summary = (
        df.groupby(["algorithm", "heuristic"], dropna=False)
        .agg(
            runs=("success", "count"),
            success_rate=("success", "mean"),
            nodes_mean=("nodes_explored", "mean"),
            nodes_std=("nodes_explored", "std"),
            path_mean=("path_length", "mean"),
            path_std=("path_length", "std"),
            time_mean_ms=("elapsed_ms", "mean"),
            time_std_ms=("elapsed_ms", "std"),
            avg_branching_mean=("avg_branching", "mean"),
            eff_branching_mean=("effective_branching", "mean"),
        )
        .reset_index()
    )

    summary = summary.fillna(0.0)
    return summary

