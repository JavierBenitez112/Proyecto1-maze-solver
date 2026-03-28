from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pygame

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.eval.metrics import compare_algorithms, compute_branching_stats, run_single
from src.eval.simulation import run_random_simulation, summarize_simulation
from src.core.maze import Maze

WINDOW_W = 1320
WINDOW_H = 860
PANEL_W = 420
FPS = 60

COL_BG = (9, 10, 24)
COL_PANEL = (18, 20, 41)
COL_WALL = (35, 35, 35)
COL_FREE = (239, 244, 250)
COL_VISITED = (0, 212, 255)
COL_PATH = (57, 255, 20)
COL_START = (255, 208, 0)
COL_EXIT = (255, 77, 77)
COL_CURRENT = (188, 96, 255)
COL_TEXT = (229, 231, 235)
COL_MUTED = (148, 163, 184)
COL_NEON = (0, 255, 204)
COL_NEON_ALT = (255, 77, 218)
COL_BOX = (27, 32, 58)

ALGORITHMS = ["BFS", "DFS", "Greedy", "A*"]
HEURISTICS = ["Manhattan", "Euclidean"]
SPEED_OPTIONS = [1, 2, 3, 4, 6, 8]
SIM_OPTIONS = [10, 20, 30, 50, 80]


def get_maze(path: str | None) -> Maze:
    # Keep the default demo aligned with project requirements.
    if path:
        return Maze.from_file(path)
    return Maze.from_file(str(PROJECT_ROOT / "test_maze.txt"))


def draw_wrapped_text(surface, font, text, color, x, y, max_width, line_spacing=4):
    words = text.split(" ")
    lines: list[str] = []
    cur = ""
    for w in words:
        nxt = f"{cur} {w}".strip()
        if font.size(nxt)[0] <= max_width:
            cur = nxt
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    yy = y
    for line in lines:
        surface.blit(font.render(line, True, color), (x, yy))
        yy += font.get_height() + line_spacing
    return yy


def draw_retro_background(screen, tick: int):
    screen.fill(COL_BG)
    step = 26
    shift = tick % step
    for x in range(-step, WINDOW_W, step):
        c = (18, 30, 64) if (x // step) % 2 == 0 else (14, 22, 52)
        pygame.draw.line(screen, c, (x + shift, 0), (x + shift, WINDOW_H), 1)
    for y in range(-step, WINDOW_H, step):
        c = (20, 40, 70) if (y // step) % 2 == 0 else (15, 28, 58)
        pygame.draw.line(screen, c, (0, y + shift), (WINDOW_W, y + shift), 1)


def draw_box(screen, rect: pygame.Rect, color=COL_BOX, border=COL_NEON):
    pygame.draw.rect(screen, color, rect, border_radius=10)
    pygame.draw.rect(screen, border, rect, 2, border_radius=10)


def draw_maze(
    screen,
    maze: Maze,
    grid_rect: pygame.Rect,
    visited: set[tuple[int, int]],
    path: set[tuple[int, int]],
    start: tuple[int, int],
    current: tuple[int, int] | None,
):
    rows, cols = maze.rows, maze.cols
    cell = min(grid_rect.w // cols, grid_rect.h // rows)
    maze_w = cell * cols
    maze_h = cell * rows
    ox = grid_rect.x + (grid_rect.w - maze_w) // 2
    oy = grid_rect.y + (grid_rect.h - maze_h) // 2

    for r in range(rows):
        for c in range(cols):
            rect = pygame.Rect(ox + c * cell, oy + r * cell, cell, cell)
            value = maze.grid[r][c]
            color = COL_WALL if value == "1" else COL_FREE
            if (r, c) in visited:
                color = COL_VISITED
            if (r, c) in path:
                color = COL_PATH
            if (r, c) == start:
                color = COL_START
            if (r, c) in maze.exits:
                color = COL_EXIT
            if current is not None and (r, c) == current:
                color = COL_CURRENT
            pygame.draw.rect(screen, color, rect)
            if cell > 8:
                pygame.draw.rect(screen, (0, 0, 0), rect, 1)


def main():
    # Parse command line arguments for maze file
    maze_path = sys.argv[1] if len(sys.argv) > 1 else None
    maze = get_maze(maze_path)
    starts = maze.starts if maze.starts else maze.all_walkable_cells()
    start_index = 0
    algorithm_index = 0
    heuristic_index = 0

    pygame.init()
    pygame.display.set_caption("Maze Solver - Retro Arcade UI")
    screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("Arial", 20)
    small = pygame.font.SysFont("Arial", 16)
    title = pygame.font.SysFont("Courier New", 34, bold=True)
    subtitle = pygame.font.SysFont("Courier New", 20, bold=True)

    grid_rect = pygame.Rect(20, 20, WINDOW_W - PANEL_W - 40, WINDOW_H - 40)
    panel = pygame.Rect(WINDOW_W - PANEL_W, 0, PANEL_W, WINDOW_H)

    scene = "menu"  # menu | solving | result
    running = True
    history: list[dict] = []
    compare_df = pd.DataFrame()
    sim_summary = pd.DataFrame()
    latest_message = "Selecciona ajustes y presiona ENTER para iniciar."

    animation_order: list[tuple[int, int]] = []
    animation_idx = 0
    animation_path: set[tuple[int, int]] = set()
    visited_now: set[tuple[int, int]] = set()
    current_node: tuple[int, int] | None = None
    current_metrics: dict = {}
    animating = False
    frame_skip = SPEED_OPTIONS[1]
    frame_count = 0
    selected_row = 0
    sim_runs = SIM_OPTIONS[2]
    current_result_success = False
    run_all_mode = False
    multi_results: list[dict] = []

    while running:
        clock.tick(FPS)
        frame_count += 1

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if scene == "menu":
                        running = False
                    elif scene in {"solving", "result"}:
                        scene = "menu"
                        latest_message = "Regresaste al menu de configuracion."
                elif scene == "menu":
                    if event.key == pygame.K_UP:
                        selected_row = (selected_row - 1) % 6
                    elif event.key == pygame.K_DOWN:
                        selected_row = (selected_row + 1) % 6
                    elif event.key == pygame.K_LEFT:
                        if selected_row == 0:
                            algorithm_index = (algorithm_index - 1) % len(ALGORITHMS)
                        elif selected_row == 1:
                            heuristic_index = (heuristic_index - 1) % len(HEURISTICS)
                        elif selected_row == 2:
                            start_index = (start_index - 1) % len(starts)
                        elif selected_row == 3:
                            idx = SPEED_OPTIONS.index(frame_skip)
                            frame_skip = SPEED_OPTIONS[(idx - 1) % len(SPEED_OPTIONS)]
                        elif selected_row == 4:
                            idx = SIM_OPTIONS.index(sim_runs)
                            sim_runs = SIM_OPTIONS[(idx - 1) % len(SIM_OPTIONS)]
                        elif selected_row == 5:
                            run_all_mode = not run_all_mode
                    elif event.key == pygame.K_RIGHT:
                        if selected_row == 0:
                            algorithm_index = (algorithm_index + 1) % len(ALGORITHMS)
                        elif selected_row == 1:
                            heuristic_index = (heuristic_index + 1) % len(HEURISTICS)
                        elif selected_row == 2:
                            start_index = (start_index + 1) % len(starts)
                        elif selected_row == 3:
                            idx = SPEED_OPTIONS.index(frame_skip)
                            frame_skip = SPEED_OPTIONS[(idx + 1) % len(SPEED_OPTIONS)]
                        elif selected_row == 4:
                            idx = SIM_OPTIONS.index(sim_runs)
                            sim_runs = SIM_OPTIONS[(idx + 1) % len(SIM_OPTIONS)]
                        elif selected_row == 5:
                            run_all_mode = not run_all_mode
                    elif event.key in {pygame.K_RETURN, pygame.K_KP_ENTER}:
                        heu = HEURISTICS[heuristic_index]
                        start = starts[start_index]
                        if run_all_mode:
                            results, compare_df = compare_algorithms(maze, start, heuristic=heu)
                            first = results[0]
                            branch = compute_branching_stats(first)
                            current_metrics = {
                                "algorithm": first.algorithm,
                                "heuristic": first.heuristic or "-",
                                "success": first.success,
                                "nodes": first.nodes_explored,
                                "length": first.path_length,
                                "time_ms": first.elapsed_ms,
                                "branching_eff": branch["effective_branching"],
                            }
                            history.extend(
                                compare_df.to_dict("records")
                            )
                            multi_results = compare_df.sort_values(
                                ["success", "elapsed_ms"], ascending=[False, True]
                            ).to_dict("records")
                            animation_order = first.visited_order
                            animation_path = set(first.path)
                            current_result_success = first.success
                            latest_message = "Comparativa ejecutada. Mostrando animacion del primer algoritmo."
                        else:
                            algo = ALGORITHMS[algorithm_index]
                            result = run_single(maze, algo, start, heuristic=heu)
                            branch = compute_branching_stats(result)
                            current_metrics = {
                                "algorithm": algo,
                                "heuristic": result.heuristic or "-",
                                "success": result.success,
                                "nodes": result.nodes_explored,
                                "length": result.path_length,
                                "time_ms": result.elapsed_ms,
                                "branching_eff": branch["effective_branching"],
                            }
                            history.append(current_metrics.copy())
                            animation_order = result.visited_order
                            animation_path = set(result.path)
                            current_result_success = result.success
                            latest_message = f"Ejecutado {algo}. Exito: {result.success}"

                        animation_idx = 0
                        visited_now = set()
                        current_node = None
                        animating = True
                        scene = "solving"
                    elif event.key == pygame.K_r:
                        sim_df = run_random_simulation(
                            maze,
                            n_starts=sim_runs,
                            heuristic=HEURISTICS[heuristic_index],
                            seed=42,
                        )
                        sim_summary = summarize_simulation(sim_df)
                        latest_message = "Simulacion aleatoria lista para reporte."
                    elif event.key == pygame.K_e:
                        out_dir = PROJECT_ROOT
                        if not compare_df.empty:
                            compare_df.to_csv(out_dir / "compare_results.csv", index=False)
                        if not sim_summary.empty:
                            sim_summary.to_csv(out_dir / "simulation_summary.csv", index=False)
                        if history:
                            pd.DataFrame(history).to_csv(out_dir / "history.csv", index=False)
                            with open(out_dir / "history.json", "w", encoding="utf-8") as f:
                                json.dump(history, f, indent=2, default=str)
                        latest_message = "Exportes generados en la raiz del proyecto."
                elif scene == "result":
                    if event.key == pygame.K_m:
                        scene = "menu"
                        latest_message = "Volviste al menu para nuevas configuraciones."
                    elif event.key == pygame.K_q:
                        running = False
                    elif event.key == pygame.K_e:
                        out_dir = PROJECT_ROOT
                        if not compare_df.empty:
                            compare_df.to_csv(out_dir / "compare_results.csv", index=False)
                        if not sim_summary.empty:
                            sim_summary.to_csv(out_dir / "simulation_summary.csv", index=False)
                        if history:
                            pd.DataFrame(history).to_csv(out_dir / "history.csv", index=False)
                        latest_message = "Resultados exportados."

        if animating and frame_count % frame_skip == 0:
            if animation_idx < len(animation_order):
                node = animation_order[animation_idx]
                visited_now.add(node)
                current_node = node
                animation_idx += 1
            else:
                animating = False
                current_node = None
                scene = "result"

        draw_retro_background(screen, frame_count)

        if scene == "menu":
            menu_rect = pygame.Rect(90, 90, WINDOW_W - 180, WINDOW_H - 180)
            draw_box(screen, menu_rect, color=(16, 18, 38), border=COL_NEON)
            screen.blit(title.render("MAZE ARCADE CONFIG", True, COL_NEON), (menu_rect.x + 30, menu_rect.y + 20))
            screen.blit(subtitle.render("Estilo retro tipo Snake/Tetris", True, COL_NEON_ALT), (menu_rect.x + 30, menu_rect.y + 66))

            options = [
                ("Algoritmo", ALGORITHMS[algorithm_index]),
                ("Heuristica", HEURISTICS[heuristic_index]),
                ("Inicio", str(starts[start_index])),
                ("Velocidad animacion", str(frame_skip)),
                ("Corridas simulacion", str(sim_runs)),
                ("Modo comparativo", "ON" if run_all_mode else "OFF"),
            ]
            y = menu_rect.y + 130
            for idx, (label, value) in enumerate(options):
                row_rect = pygame.Rect(menu_rect.x + 28, y, menu_rect.w - 56, 52)
                border = COL_NEON_ALT if idx == selected_row else (88, 96, 140)
                draw_box(screen, row_rect, color=(24, 27, 52), border=border)
                screen.blit(font.render(label, True, COL_TEXT), (row_rect.x + 14, row_rect.y + 12))
                screen.blit(font.render(value, True, COL_NEON), (row_rect.right - 220, row_rect.y + 12))
                y += 60

            help_text = (
                "UP/DOWN selecciona fila, LEFT/RIGHT cambia valor, ENTER inicia.\n"
                "R corre simulacion aleatoria, E exporta resultados, ESC sale."
            )
            draw_wrapped_text(screen, small, help_text, COL_MUTED, menu_rect.x + 30, menu_rect.bottom - 90, menu_rect.w - 60)
            draw_wrapped_text(screen, small, latest_message, COL_TEXT, menu_rect.x + 30, menu_rect.bottom - 45, menu_rect.w - 60)

        else:
            draw_maze(
                screen,
                maze,
                grid_rect,
                visited=visited_now,
                path=animation_path if not animating else set(),
                start=starts[start_index],
                current=current_node,
            )

            pygame.draw.rect(screen, COL_PANEL, panel)
            x = panel.x + 18
            y = 16
            screen.blit(title.render("RUN STATUS", True, COL_NEON), (x, y))
            y += 52
            phase = "SOLVING..." if scene == "solving" else "DONE"
            screen.blit(subtitle.render(phase, True, COL_NEON_ALT), (x, y))
            y += 40

            if current_metrics:
                mlines = [
                    f"Algoritmo: {current_metrics['algorithm']}",
                    f"Heuristica: {current_metrics['heuristic']}",
                    f"Exito: {current_metrics['success']}",
                    f"Nodos: {current_metrics['nodes']}",
                    f"Largo camino: {current_metrics['length']}",
                    f"Tiempo (ms): {current_metrics['time_ms']:.2f}",
                    f"Branching efectivo: {current_metrics['branching_eff']:.3f}",
                ]
                for line in mlines:
                    screen.blit(small.render(line, True, COL_TEXT), (x, y))
                    y += 24

            y += 10
            draw_wrapped_text(screen, small, latest_message, COL_MUTED, x, y, PANEL_W - 36)
            y += 80

            if multi_results:
                screen.blit(font.render("Top comparativa", True, COL_NEON), (x, y))
                y += 26
                for row in multi_results[:3]:
                    text = f"{row['algorithm']}: {row['elapsed_ms']:.2f}ms / nodos {int(row['nodes_explored'])}"
                    y = draw_wrapped_text(screen, small, text, COL_MUTED, x, y, PANEL_W - 36, line_spacing=2)
                    y += 4

            if scene == "result":
                opts = "M: volver a menu | E: exportar | Q: salir | ESC: menu"
                draw_wrapped_text(screen, small, opts, COL_NEON_ALT, x, WINDOW_H - 70, PANEL_W - 36)

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()

