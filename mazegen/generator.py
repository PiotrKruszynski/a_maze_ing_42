"""Reusable maze generator module for the A-Maze-ing project.

Example:
    >>> gen = MazeGenerator(20, 15, (0, 0), (19, 14), seed=42, perfect=True)
    >>> grid = gen.generate()
    >>> path = gen.solve()
"""

from collections import deque
import random
import sys
from typing import Optional

NORTH = 1
EAST = 2
SOUTH = 4
WEST = 8
FULL = NORTH | EAST | SOUTH | WEST

DIRECTIONS: list[tuple[str, int, int, int, int]] = [
    ("N", 0, -1, NORTH, SOUTH),
    ("E", 1, 0, EAST, WEST),
    ("S", 0, 1, SOUTH, NORTH),
    ("W", -1, 0, WEST, EAST),
]

STAMP_42: list[str] = [
    "1010111",
    "1010001",
    "1110111",
    "0010100",
    "0010111",
]


def step_info(
    x: int,
    y: int,
    dx: int,
    dy: int,
    opp_bit: int,
) -> tuple[int, int, int]:
    """Return neighbour coordinates paired with the opposite wall bit."""
    return x + dx, y + dy, opp_bit


class MazeGenerator:
    """Generate coherent mazes with optional 42 stamp and BFS solver."""
    def __init__(
        self,
        width: int,
        height: int,
        entry: tuple[int, int] = (0, 0),
        exit_pos: Optional[tuple[int, int]] = None,
        seed: Optional[int] = None,
        perfect: bool = False,
    ) -> None:
        """Validate configuration parameters and initialize maze state."""
        if isinstance(width, bool) or not isinstance(width, int):
            raise TypeError("Width must be an integer.")
        if isinstance(height, bool) or not isinstance(height, int):
            raise TypeError("Height must be an integer.")
        if not isinstance(perfect, bool):
            raise TypeError("Perfect flag must be a boolean.")
        if seed is not None:
            if isinstance(seed, bool) or not isinstance(seed, int):
                raise TypeError("Seed must be an integer or None.")
        if not isinstance(entry, tuple) or len(entry) != 2:
            raise TypeError("Entry must be a 2-tuple of integers.")
        if isinstance(entry[0], bool) or not isinstance(entry[0], int):
            raise TypeError("Entry coordinates must be integers.")
        if isinstance(entry[1], bool) or not isinstance(entry[1], int):
            raise TypeError("Entry coordinates must be integers.")
        if width < 2 or height < 2:
            raise ValueError("Maze dimensions must be at least 2x2.")
        if exit_pos is None:
            target_exit = (width - 1, height - 1)
        else:
            if not isinstance(exit_pos, tuple) or len(exit_pos) != 2:
                raise TypeError("Exit must be a 2-tuple of integers.")
            if (
                isinstance(exit_pos[0], bool)
                or not isinstance(exit_pos[0], int)
            ):
                raise TypeError("Exit coordinates must be integers.")
            if (
                isinstance(exit_pos[1], bool)
                or not isinstance(exit_pos[1], int)
            ):
                raise TypeError("Exit coordinates must be integers.")
            target_exit = exit_pos
        if not self.in_bounds(entry[0], entry[1], width, height):
            raise ValueError("Entry coordinates are outside maze bounds.")
        if not self.in_bounds(target_exit[0], target_exit[1], width, height):
            raise ValueError("Exit coordinates are outside maze bounds.")
        if entry == target_exit:
            raise ValueError("Entry and exit coordinates must differ.")
        self.width = width
        self.height = height
        self.entry = entry
        self.exit_pos = target_exit
        self.seed = seed
        self.perfect = perfect
        self.rng = random.Random(seed)
        self.grid: list[list[int]] = []
        self.stamp: set[tuple[int, int]] = set()
        self.reset_grid()

    @staticmethod
    def in_bounds(x: int, y: int, width: int, height: int) -> bool:
        """Check whether cell coordinates lie inside the maze grid."""
        return 0 <= x < width and 0 <= y < height

    def reset_grid(self) -> None:
        """Fill the entire grid with closed walls."""
        self.grid = []
        for _ in range(self.height):
            row: list[int] = []
            for _ in range(self.width):
                row.append(FULL)
            self.grid.append(row)

    def build_stamp(self) -> set[tuple[int, int]]:
        """Compute centered coordinates for the closed 42 pattern."""
        pat_h = len(STAMP_42)
        pat_w = len(STAMP_42[0])
        if self.width < pat_w + 2 or self.height < pat_h + 2:
            print(
                "Warning: maze is too small to embed the '42' pattern.",
                file=sys.stderr,
            )
            return set()
        off_x = (self.width - pat_w) // 2
        off_y = (self.height - pat_h) // 2
        center = (self.width // 2, self.height // 2)
        if not self.perfect:
            shift_options: list[tuple[int, int]] = [
                (off_x, off_y),
                (off_x - 1, off_y),
                (off_x + 1, off_y),
                (off_x, off_y - 1),
                (off_x, off_y + 1),
            ]
            placed = False
            for cand_x, cand_y in shift_options:
                if cand_x < 1 or cand_y < 1:
                    continue
                if cand_x + pat_w >= self.width:
                    continue
                if cand_y + pat_h >= self.height:
                    continue
                rel_x = center[0] - cand_x
                rel_y = center[1] - cand_y
                hits_center = False
                if 0 <= rel_x < pat_w and 0 <= rel_y < pat_h:
                    if STAMP_42[rel_y][rel_x] == "1":
                        hits_center = True
                if not hits_center:
                    off_x = cand_x
                    off_y = cand_y
                    placed = True
                    break
            if not placed:
                print(
                    "Warning: cannot place '42' without blocking center.",
                    file=sys.stderr,
                )
                return set()
        cells: set[tuple[int, int]] = set()
        for row_idx in range(pat_h):
            line = STAMP_42[row_idx]
            for col_idx in range(pat_w):
                if line[col_idx] == "1":
                    pos = (off_x + col_idx, off_y + row_idx)
                    if pos == self.entry or pos == self.exit_pos:
                        raise ValueError(
                            "Entry or exit collides with the '42' pattern."
                        )
                    cells.add(pos)
        for row_idx in range(pat_h):
            line = STAMP_42[row_idx]
            for col_idx in range(pat_w):
                if line[col_idx] == "1":
                    continue
                px = off_x + col_idx
                py = off_y + row_idx
                free_neighbors = 0
                for _, dx, dy, _, opp_bit in DIRECTIONS:
                    nx, ny, _ = step_info(px, py, dx, dy, opp_bit)
                    if not self.in_bounds(nx, ny, self.width, self.height):
                        continue
                    if (nx, ny) not in cells:
                        free_neighbors += 1
                if free_neighbors <= 1:
                    pos = (px, py)
                    if pos != self.entry and pos != self.exit_pos:
                        if self.perfect or pos != center:
                            cells.add(pos)
        return cells

    def toggle_wall(
        self,
        x: int,
        y: int,
        nx: int,
        ny: int,
        wall_bit: int,
        opp_bit: int,
        open_wall: bool,
    ) -> None:
        """Open or close a shared wall between two adjacent cells."""
        if open_wall:
            self.grid[y][x] &= ~wall_bit
            self.grid[ny][nx] &= ~opp_bit
        else:
            self.grid[y][x] |= wall_bit
            self.grid[ny][nx] |= opp_bit

    def has_wide_room(self, cx: int, cy: int) -> bool:
        """Return True if any 3x3 window near (cx, cy) is completely open."""
        for top_y in range(cy - 2, cy + 1):
            for left_x in range(cx - 2, cx + 1):
                if top_y < 0 or left_x < 0:
                    continue
                if left_x + 2 >= self.width or top_y + 2 >= self.height:
                    continue
                open_h = 0
                open_v = 0
                for dy in range(3):
                    for dx in range(2):
                        if (self.grid[top_y + dy][left_x + dx] & EAST) == 0:
                            open_h += 1
                for dy in range(2):
                    for dx in range(3):
                        if (self.grid[top_y + dy][left_x + dx] & SOUTH) == 0:
                            open_v += 1
                if open_h == 6 and open_v == 6:
                    return True
        return False

    def try_open(
        self,
        x: int,
        y: int,
        nx: int,
        ny: int,
        wall_bit: int,
        opp_bit: int,
    ) -> bool:
        """Open a wall only when bounds, stamp and 3x3 rules allow it."""
        if not self.in_bounds(nx, ny, self.width, self.height):
            return False
        if (x, y) in self.stamp or (nx, ny) in self.stamp:
            return False
        if (self.grid[y][x] & wall_bit) == 0:
            return False
        self.toggle_wall(x, y, nx, ny, wall_bit, opp_bit, True)
        if self.has_wide_room(x, y) or self.has_wide_room(nx, ny):
            self.toggle_wall(x, y, nx, ny, wall_bit, opp_bit, False)
            return False
        return True

    def walk_corridors(self) -> None:
        """Carve a spanning tree using a randomized active cell list."""
        visited: set[tuple[int, int]] = set(self.stamp)
        visited.add(self.entry)
        active: list[tuple[int, int]] = [self.entry]
        while active:
            idx = self.rng.randrange(len(active))
            cx, cy = active[idx]
            candidates = list(DIRECTIONS)
            self.rng.shuffle(candidates)
            carved = False
            for _, dx, dy, wall_bit, opp_bit in candidates:
                nx, ny, back_bit = step_info(cx, cy, dx, dy, opp_bit)
                if not self.in_bounds(nx, ny, self.width, self.height):
                    continue
                if (nx, ny) in visited:
                    continue
                self.toggle_wall(cx, cy, nx, ny, wall_bit, back_bit, True)
                visited.add((nx, ny))
                active.append((nx, ny))
                carved = True
                break
            if not carved:
                del active[idx]

    def count_walls(self, x: int, y: int) -> int:
        """Count how many cardinal walls are closed on cell (x, y)."""
        cell = self.grid[y][x]
        walls = 0
        for _, _, _, wall_bit, _ in DIRECTIONS:
            if (cell & wall_bit) != 0:
                walls += 1
        return walls

    def add_loops(self) -> None:
        """Open corners and center, then ensure at least two loops exist."""
        priority: list[tuple[int, int]] = [
            (0, 0),
            (self.width - 1, 0),
            (0, self.height - 1),
            (self.width - 1, self.height - 1),
            (self.width // 2, self.height // 2),
        ]
        added_loops = 0
        for px, py in priority:
            if (px, py) in self.stamp:
                continue
            if self.count_walls(px, py) >= 3:
                for _, dx, dy, wall_bit, opp_bit in DIRECTIONS:
                    nx, ny, back_bit = step_info(px, py, dx, dy, opp_bit)
                    if self.try_open(px, py, nx, ny, wall_bit, back_bit):
                        added_loops += 1
                        break
        for y in range(self.height):
            for x in range(self.width):
                if (x, y) in self.stamp:
                    continue
                if self.count_walls(x, y) >= 3:
                    choices = list(DIRECTIONS)
                    self.rng.shuffle(choices)
                    for _, dx, dy, wall_bit, opp_bit in choices:
                        nx, ny, back_bit = step_info(x, y, dx, dy, opp_bit)
                        if self.try_open(x, y, nx, ny, wall_bit, back_bit):
                            added_loops += 1
                            break
        if added_loops < 2:
            for y in range(self.height):
                for x in range(self.width):
                    if added_loops >= 2:
                        break
                    if (x, y) in self.stamp:
                        continue
                    choices = list(DIRECTIONS)
                    self.rng.shuffle(choices)
                    for _, dx, dy, wall_bit, opp_bit in choices:
                        nx, ny, back_bit = step_info(x, y, dx, dy, opp_bit)
                        if self.try_open(x, y, nx, ny, wall_bit, back_bit):
                            added_loops += 1
                            break
        if added_loops < 2:
            raise ValueError(
                "Maze is too small to provide at least two independent loops."
            )

    def generate(self) -> list[list[int]]:
        """Generate the maze grid and return it as integer bitmasks."""
        self.rng = random.Random(self.seed)
        self.reset_grid()
        self.stamp = self.build_stamp()
        self.walk_corridors()
        if not self.perfect:
            self.add_loops()
        return self.grid

    def solve(self) -> str:
        """Return a shortest N/E/S/W path from entry to exit using BFS."""
        queue: deque[tuple[int, int]] = deque()
        queue.append(self.entry)
        came_from: dict[
            tuple[int, int],
            Optional[tuple[tuple[int, int], str]],
        ] = {self.entry: None}
        while queue:
            cx, cy = queue.popleft()
            if (cx, cy) == self.exit_pos:
                break
            cell = self.grid[cy][cx]
            for letter, dx, dy, wall_bit, opp_bit in DIRECTIONS:
                if (cell & wall_bit) != 0:
                    continue
                nx, ny, _ = step_info(cx, cy, dx, dy, opp_bit)
                if not self.in_bounds(nx, ny, self.width, self.height):
                    continue
                if (nx, ny) in came_from or (nx, ny) in self.stamp:
                    continue
                came_from[(nx, ny)] = ((cx, cy), letter)
                queue.append((nx, ny))
        if self.exit_pos not in came_from:
            return ""
        steps: list[str] = []
        cursor: tuple[int, int] = self.exit_pos
        while cursor != self.entry:
            link = came_from[cursor]
            if link is None:
                break
            prev_pos, move_letter = link
            steps.append(move_letter)
            cursor = prev_pos
        return "".join(reversed(steps))
