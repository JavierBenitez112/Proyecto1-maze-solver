from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

# Ensure imports from project root (`src`) work consistently.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.algorithms import ALGORITHM_REGISTRY
from src.algorithms.heuristics import HEURISTICS
from src.core.maze import Maze
from src.core.types import Position, SearchResult
from src.eval.metrics import (
    compare_algorithms,
    compute_branching_stats,
    export_results_jsonable,
    run_single,
)
from src.eval.simulation import run_random_simulation, summarize_simulation


COLOR_WALL = np.array([34, 34, 34], dtype=np.uint8)
COLOR_FREE = np.array([248, 250, 252], dtype=np.uint8)
COLOR_VISITED = np.array([147, 197, 253], dtype=np.uint8)
COLOR_PATH = np.array([34, 197, 94], dtype=np.uint8)
COLOR_START = np.array([245, 158, 11], dtype=np.uint8)
COLOR_EXIT = np.array([239, 68, 68], dtype=np.uint8)
COLOR_CURRENT = np.array([168, 85, 247], dtype=np.uint8)


def load_uploaded_maze(uploaded_file) -> Maze:
    text = uploaded_file.read().decode("utf-8")
    return Maze.from_text(text)


def build_canvas(
    maze: Maze,
    visited: set[Position] | None = None,
    path: set[Position] | None = None,
    current: Position | None = None,
    start: Position | None = None,
) -> np.ndarray:
    visited = visited or set()
    path = path or set()
    canvas = np.zeros((maze.rows, maze.cols, 3), dtype=np.uint8)

    for r in range(maze.rows):
        for c in range(maze.cols):
            cell = maze.grid[r][c]
            if cell == "1":
                canvas[r, c] = COLOR_WALL
            else:
                canvas[r, c] = COLOR_FREE

    for pos in visited:
        canvas[pos[0], pos[1]] = COLOR_VISITED
    for pos in path:
        canvas[pos[0], pos[1]] = COLOR_PATH
    for ex in maze.exits:
        canvas[ex[0], ex[1]] = COLOR_EXIT
    if start is not None:
        canvas[start[0], start[1]] = COLOR_START
    if current is not None:
        canvas[current[0], current[1]] = COLOR_CURRENT

    return canvas


def metric_cards(row: dict) -> None:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Nodos visitados", int(row["nodes_explored"]))
    c2.metric("Largo del camino", int(row["path_length"]))
    c3.metric("Tiempo (ms)", f"{row['elapsed_ms']:.2f}")
    c4.metric("Branching efectivo", f"{row['effective_branching']:.3f}")


def animate_result(maze: Maze, result: SearchResult, speed_ms: int) -> None:
    placeholder = st.empty()
    visited: set[Position] = set()
    for pos in result.visited_order:
        visited.add(pos)
        frame = build_canvas(maze, visited=visited, current=pos, start=result.start)
        placeholder.image(frame, use_container_width=True, clamp=True)
        time.sleep(max(speed_ms, 1) / 1000.0)
    final = build_canvas(maze, visited=visited, path=set(result.path), start=result.start)
    placeholder.image(final, use_container_width=True, clamp=True)


def ensure_state() -> None:
    if "history" not in st.session_state:
        st.session_state.history = []


def add_history_rows(df: pd.DataFrame) -> None:
    if df.empty:
        return
    st.session_state.history.extend(df.to_dict("records"))


def main() -> None:
    st.set_page_config(page_title="Maze Solver Competitivo", layout="wide")
    ensure_state()

    st.title("Maze Solver - Busqueda y Heuristicas")
    st.caption("BFS, DFS, Greedy y A* con visualizacion en tiempo real y benchmarking.")

    st.markdown(
        """
        <style>
            .stMetric { background-color: #111827; padding: 12px; border-radius: 10px; }
            .block-container { padding-top: 1.2rem; }
        </style>
        """,
        unsafe_allow_html=True,
    )

    with st.sidebar:
        st.header("Configuracion")
        uploaded = st.file_uploader("Sube laberinto .txt", type=["txt"])
        default_path = PROJECT_ROOT / "test_maze.txt"
        use_default = st.checkbox("Usar test_maze.txt del proyecto", value=default_path.exists())
        algorithm = st.selectbox("Algoritmo", list(ALGORITHM_REGISTRY.keys()))
        heuristic = st.selectbox("Heuristica (informados)", list(HEURISTICS.keys()))
        speed_ms = st.slider("Velocidad animacion (ms)", min_value=1, max_value=100, value=8)
        sim_runs = st.slider("Corridas aleatorias (simulacion)", 5, 150, 30)
        sim_seed = st.number_input("Semilla random", value=42, step=1)
        run_single_btn = st.button("Ejecutar algoritmo")
        compare_btn = st.button("Comparar todos")
        run_sim_btn = st.button("Correr simulacion")

    maze: Maze | None = None
    try:
        if uploaded is not None:
            maze = load_uploaded_maze(uploaded)
        elif use_default and default_path.exists():
            maze = Maze.from_file(str(default_path))
    except Exception as exc:
        st.error(f"Error al cargar laberinto: {exc}")
        return

    if maze is None:
        st.info("Carga un laberinto para comenzar.")
        return

    left, right = st.columns([2, 1])
    with left:
        st.subheader("Vista del laberinto")
        st.image(build_canvas(maze), use_container_width=True, clamp=True)
    with right:
        st.subheader("Datos base")
        st.write(f"Tamano: **{maze.rows} x {maze.cols}**")
        st.write(f"Inicios detectados: **{len(maze.starts)}**")
        st.write(f"Salidas detectadas: **{len(maze.exits)}**")

    starts = maze.starts if maze.starts else maze.all_walkable_cells()
    start_idx = st.selectbox(
        "Selecciona punto de partida",
        options=list(range(len(starts))),
        format_func=lambda i: str(starts[i]),
    )
    selected_start = starts[start_idx]

    if run_single_btn:
        result = run_single(maze, algorithm, selected_start, heuristic=heuristic)
        branch = compute_branching_stats(result)
        df = pd.DataFrame([{
            "algorithm": result.algorithm,
            "heuristic": result.heuristic or "-",
            "nodes_explored": result.nodes_explored,
            "path_length": result.path_length,
            "elapsed_ms": result.elapsed_ms,
            "effective_branching": branch["effective_branching"],
        }])
        add_history_rows(df)
        st.subheader(f"Resultado: {result.algorithm}")
        metric_cards(
            {
                "nodes_explored": result.nodes_explored,
                "path_length": result.path_length,
                "elapsed_ms": result.elapsed_ms,
                "effective_branching": branch["effective_branching"],
            }
        )
        animate_result(maze, result, speed_ms=speed_ms)
        if not result.success:
            st.warning("No se encontro ruta hacia una salida.")

    if compare_btn:
        results, df = compare_algorithms(maze, selected_start, heuristic=heuristic)
        add_history_rows(df)
        st.subheader("Comparativa de algoritmos")
        st.dataframe(
            df.sort_values(["success", "elapsed_ms"], ascending=[False, True]).reset_index(drop=True),
            use_container_width=True,
        )
        best = df[df["success"]].sort_values("elapsed_ms", ascending=True)
        if not best.empty:
            winner = best.iloc[0]
            st.success(
                f"Ganador por tiempo: {winner['algorithm']} "
                f"({winner['elapsed_ms']:.2f} ms, {int(winner['nodes_explored'])} nodos)."
            )
        payload = json.dumps(export_results_jsonable(results), default=str, indent=2)
        st.download_button(
            "Exportar comparativa JSON",
            data=payload,
            file_name="compare_results.json",
            mime="application/json",
        )
        st.download_button(
            "Exportar comparativa CSV",
            data=df.to_csv(index=False),
            file_name="compare_results.csv",
            mime="text/csv",
        )

    if run_sim_btn:
        sim_df = run_random_simulation(
            maze,
            n_starts=sim_runs,
            heuristic=heuristic,
            seed=int(sim_seed),
        )
        summary = summarize_simulation(sim_df)
        add_history_rows(sim_df)
        st.subheader("Simulacion aleatoria")
        st.dataframe(summary, use_container_width=True)
        st.download_button(
            "Exportar simulacion CSV",
            data=sim_df.to_csv(index=False),
            file_name="simulation_raw.csv",
            mime="text/csv",
        )

    st.subheader("Historial de corridas")
    history_df = pd.DataFrame(st.session_state.history)
    if history_df.empty:
        st.caption("No hay corridas almacenadas en esta sesion.")
    else:
        st.dataframe(history_df.tail(200), use_container_width=True)
        st.download_button(
            "Exportar historial CSV",
            data=history_df.to_csv(index=False),
            file_name="history.csv",
            mime="text/csv",
        )


if __name__ == "__main__":
    main()

