from .astar import run_astar
from .bfs import run_bfs
from .dfs import run_dfs
from .greedy import run_greedy

ALGORITHM_REGISTRY = {
    "BFS": run_bfs,
    "DFS": run_dfs,
    "Greedy": run_greedy,
    "A*": run_astar,
}

