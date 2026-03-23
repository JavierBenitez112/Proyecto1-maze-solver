from __future__ import annotations

from dataclasses import dataclass

from .types import Position

MOVES: list[tuple[int, int]] = [(-1, 0), (0, 1), (1, 0), (0, -1)]


@dataclass
class Maze:
    grid: list[list[str]]
    starts: list[Position]
    exits: list[Position]

    @property
    def rows(self) -> int:
        return len(self.grid)

    @property
    def cols(self) -> int:
        return len(self.grid[0]) if self.grid else 0

    @classmethod
    def from_file(cls, path: str) -> "Maze":
        with open(path, "r", encoding="utf-8") as f:
            raw_lines = [line.strip() for line in f.readlines() if line.strip()]
        return cls.from_lines(raw_lines)

    @classmethod
    def from_text(cls, text: str) -> "Maze":
        raw_lines = [line.strip() for line in text.splitlines() if line.strip()]
        return cls.from_lines(raw_lines)

    @classmethod
    def from_lines(cls, lines: list[str]) -> "Maze":
        if not lines:
            raise ValueError("El laberinto esta vacio.")
        width = len(lines[0])
        if width == 0:
            raise ValueError("El laberinto no puede tener filas vacias.")

        valid_chars = {"0", "1", "2", "3"}
        grid: list[list[str]] = []
        starts: list[Position] = []
        exits: list[Position] = []

        for r, line in enumerate(lines):
            if len(line) != width:
                raise ValueError("El laberinto debe ser rectangular.")
            row: list[str] = []
            for c, cell in enumerate(line):
                if cell not in valid_chars:
                    raise ValueError(f"Caracter invalido '{cell}' en ({r}, {c}).")
                row.append(cell)
                if cell == "2":
                    starts.append((r, c))
                elif cell == "3":
                    exits.append((r, c))
            grid.append(row)

        if not starts:
            raise ValueError("El laberinto debe contener al menos un punto de partida '2'.")
        if not exits:
            raise ValueError("El laberinto debe contener al menos una salida '3'.")

        return cls(grid=grid, starts=starts, exits=exits)

    def is_in_bounds(self, pos: Position) -> bool:
        r, c = pos
        return 0 <= r < self.rows and 0 <= c < self.cols

    def is_walkable(self, pos: Position) -> bool:
        r, c = pos
        return self.grid[r][c] != "1"

    def neighbors(self, pos: Position) -> list[Position]:
        neighbors: list[Position] = []
        for dr, dc in MOVES:
            nxt = (pos[0] + dr, pos[1] + dc)
            if self.is_in_bounds(nxt) and self.is_walkable(nxt):
                neighbors.append(nxt)
        return neighbors

    def all_walkable_cells(self) -> list[Position]:
        cells: list[Position] = []
        for r in range(self.rows):
            for c in range(self.cols):
                if self.grid[r][c] != "1":
                    cells.append((r, c))
        return cells

    def nearest_exit(self, pos: Position, dist_fn) -> Position:
        return min(self.exits, key=lambda ex: dist_fn(pos, ex))

