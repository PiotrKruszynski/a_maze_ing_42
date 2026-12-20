from collections import deque
import random
import sys

NORTH = 1
EAST = 2
SOUTH = 4
WEST = 8

FULL = NORTH | EAST | SOUTH | WEST

MOVES: dict[int, tuple[int, int, int, int]] = {
    NORTH: (0, -1, NORTH, SOUTH),
    EAST: (1, 0, EAST, WEST),
    SOUTH: (0, 1, SOUTH, NORTH),
    WEST: (-1, 0, WEST, EAST),
}

DIR_LETTERS: dict[int, str] = {
    NORTH: "N",
    EAST: "E",
    SOUTH: "S",
    WEST: "W",
}

PATTERN_42: tuple[str, ...] = (
    "#.#.###",
    "#.#...#",
    "###.###",
    "..#.#..",
    "..#.###",
)


class MazeGenerator:
    """Generate and solve perfect or braided rectangular mazes.

    Call generate() to populate grid with wall masks and store a shortest
    path in solution. Coordinates use (x, y) and cells use grid[y][x].
    """

    def __init__(
        self,
        width: int,
        height: int,
        *,
        entry: tuple[int, int] = (0, 0),
        exit: tuple[int, int] | None = None,
        perfect: bool = False,
        seed: int | None = None,
    ) -> None:
        """Initialize the maze generator and validate basic bounds."""
        if width < 2 or height < 2:
            raise ValueError("Maze dimensions must be at least 2x2.")
        if not perfect and width == 2 and height == 2:
            raise ValueError(
                "A 2x2 maze cannot contain two independent loops."
                )
        self.width = width
        self.height = height
        self.entry = entry
        self.exit = exit if exit is not None else (width - 1, height - 1)
        if not (0 <= self.entry[0] < width and 0 <= self.entry[1] < height):
            raise ValueError("Entry coordinates are out of maze bounds.")
        if not (0 <= self.exit[0] < width and 0 <= self.exit[1] < height):
            raise ValueError("Exit coordinates are out of maze bounds.")
        if self.entry == self.exit:
            raise ValueError("Entry and exit must be distinct cells.")

        self.perfect = perfect
        self.seed = seed
        self.rng = random.Random(seed)
        self.grid: list[list[int]] = [[FULL] * width for _ in range(height)]
        self.solution: str = ""

    def pattern_cells(self) -> set[tuple[int, int]]:
        """Return coordinates (x, y) forming the closed '42' pattern."""
        pat_h = len(PATTERN_42)
        pat_w = len(PATTERN_42[0])

        if self.width < pat_w + 2 or self.height < pat_h + 2:
            print(
                "Error: Maze size is too small to display the '42' pattern.",
                file=sys.stderr,
            )
            return set()

        start_x = (self.width - pat_w) // 2
        start_y = (self.height - pat_h) // 2
        blocked: set[tuple[int, int]] = set()

        for dy, row in enumerate(PATTERN_42):
            for dx, char in enumerate(row):
                if char == "#":
                    blocked.add((start_x + dx, start_y + dy))

        if self.entry in blocked or self.exit in blocked:
            raise ValueError(
                "Entry or exit coordinates overlap with the '42' pattern."
            )
        return blocked

    def _carve(self, x: int, y: int, direction: int) -> None:
        """Remove the wall in `direction` between (x, y) and its neighbor."""
        dx, dy, my_wall, neighbor_wall = MOVES[direction]
        nx, ny = x + dx, y + dy
        self.grid[y][x] &= ~my_wall
        self.grid[ny][nx] &= ~neighbor_wall

    def _in_bounds(self, x: int, y: int) -> bool:
        """Check whether (x, y) lies inside the grid."""
        return 0 <= x < self.width and 0 <= y < self.height

    def _generate_perfect(self, blocked: set[tuple[int, int]]) -> None:
        """Carve a spanning tree (perfect maze) using iterative DFS."""
        visited: set[tuple[int, int]] = set(blocked)
        stack: list[tuple[int, int]] = [self.entry]
        visited.add(self.entry)

        while stack:
            cx, cy = stack[-1]
            neighbors: list[tuple[int, int, int]] = []

            for direction, (dx, dy, _, _) in MOVES.items():
                nx, ny = cx + dx, cy + dy
                if self._in_bounds(nx, ny) and (nx, ny) not in visited:
                    neighbors.append((direction, nx, ny))

            if neighbors:
                direction, nx, ny = self.rng.choice(neighbors)
                self._carve(cx, cy, direction)
                visited.add((nx, ny))
                stack.append((nx, ny))
            else:
                stack.pop()

    def _is_open_3x3(self, top_x: int, top_y: int) -> bool:
        """Check if the 3x3 block starting at (top_x, top_y) has no walls."""
        for y in range(top_y, top_y + 3):
            for x in range(top_x, top_x + 3):
                if x < top_x + 2 and (self.grid[y][x] & EAST):
                    return False
                if y < top_y + 2 and (self.grid[y][x] & SOUTH):
                    return False
        return True

    def _can_carve_safely(
        self,
        x: int,
        y: int,
        direction: int,
        blocked: set[tuple[int, int]],
    ) -> bool:
        """Verify carving a wall is valid and creates no 3x3 open area."""
        dx, dy, my_wall, neighbor_wall = MOVES[direction]
        nx, ny = x + dx, y + dy

        if not self._in_bounds(nx, ny):
            return False
        if (x, y) in blocked or (nx, ny) in blocked:
            return False
        if not (self.grid[y][x] & my_wall):
            return False

        self.grid[y][x] &= ~my_wall
        self.grid[ny][nx] &= ~neighbor_wall

        min_x = max(0, min(x, nx) - 2)
        max_x = min(self.width - 3, max(x, nx))
        min_y = max(0, min(y, ny) - 2)
        max_y = min(self.height - 3, max(y, ny))

        creates_plaza = False
        for ty in range(min_y, max_y + 1):
            for tx in range(min_x, max_x + 1):
                if self._is_open_3x3(tx, ty):
                    creates_plaza = True
                    break
            if creates_plaza:
                break

        self.grid[y][x] |= my_wall
        self.grid[ny][nx] |= neighbor_wall
        return not creates_plaza

    def _open_priority_zones(self, blocked: set[tuple[int, int]]) -> None:
        """Ensure corners and center cells are open corridors."""
        targets = [
            (0, 0),
            (self.width - 1, 0),
            (0, self.height - 1),
            (self.width - 1, self.height - 1),
            (self.width // 2, self.height // 2),
        ]
        for tx, ty in targets:
            if (tx, ty) in blocked:
                continue
            dirs = list(MOVES.keys())
            self.rng.shuffle(dirs)
            for direction in dirs:
                if self._can_carve_safely(tx, ty, direction, blocked):
                    self._carve(tx, ty, direction)
                    break

    def _braid_maze(self, blocked: set[tuple[int, int]]) -> None:
        """Remove dead-ends and add loops for Pac-Man mode (perfect=False)."""
        self._open_priority_zones(blocked)

        cells = [
            (x, y)
            for y in range(self.height)
            for x in range(self.width)
            if (x, y) not in blocked
        ]
        self.rng.shuffle(cells)

        for x, y in cells:
            closed_walls = [
                d for d in MOVES if (self.grid[y][x] & d)
            ]
            if len(closed_walls) >= 3:
                self.rng.shuffle(closed_walls)
                for direction in closed_walls:
                    if self._can_carve_safely(x, y, direction, blocked):
                        self._carve(x, y, direction)
                        break

    def generate(self) -> None:
        """Build the maze grid and compute its shortest solution path."""
        self.rng = random.Random(self.seed)
        self.grid = [[FULL] * self.width for _ in range(self.height)]
        blocked = self.pattern_cells()
        self._generate_perfect(blocked)
        if not self.perfect:
            self._braid_maze(blocked)
        self.solution = self.solve()

    def solve(self) -> str:
        """Find the shortest path from entry to exit using BFS."""
        queue: deque[tuple[int, int, str]] = deque(
            [(self.entry[0], self.entry[1], "")]
        )
        visited: set[tuple[int, int]] = {self.entry}

        while queue:
            cx, cy, path = queue.popleft()
            if (cx, cy) == self.exit:
                return path

            for direction, (dx, dy, my_wall, _) in MOVES.items():
                if not (self.grid[cy][cx] & my_wall):
                    nx, ny = cx + dx, cy + dy
                    if self._in_bounds(nx, ny) and (nx, ny) not in visited:
                        visited.add((nx, ny))
                        queue.append((nx, ny, path + DIR_LETTERS[direction]))

        raise ValueError("No valid path exists between entry and exit.")
