*This project has been created as part of the 42 curriculum by kwlodars, magrabsk, pkruszyn.*

# A-Maze-ing

## Description

A-Maze-ing generates a rectangular maze, finds a shortest route from entry
to exit and displays the result in a terminal. Choose a **perfect maze** for
a single route between any two accessible cells, or a **braided maze** for
a game board with loops and fewer dead ends.

The application reads one configuration file and writes a hexadecimal grid
and its solution to disk. The [mazegen](mazegen/README.md) package exposes
the same generator to other Python programs without starting the terminal UI.

## Instructions

### Requirements and installation

Use Python 3.10 or later and a terminal that supports ANSI background colours.
The application uses only the Python standard library. From the repository
root, run either example directly.

```sh
python3 a_maze_ing.py config.txt
python3 a_maze_ing.py config_perfect.txt
```

Press `4` and Enter to leave the first maze before running the second command.
For development, create a virtual environment and install the lint and build
tools with Make.

```sh
python3 -m venv .venv
source .venv/bin/activate
make install
```

### Makefile commands

| Command | Action |
| --- | --- |
| `make install` | Upgrade pip and install flake8, mypy and build |
| `make run` | Run the application with `config.txt` |
| `make run CONFIG=config_perfect.txt` | Use another configuration |
| `make debug` | Start the application in the Python debugger |
| `make lint` | Run flake8 and the required mypy checks |
| `make lint-strict` | Run flake8 and mypy in strict mode |
| `make build` | Build a wheel and source archive in the repository root |
| `make clean` | Remove caches, build directories and package metadata |

### Interactive controls

Enter a number and press Enter. Green marks the entry, red the exit,
magenta the closed cells forming **42**, and yellow the solution.

| Key | Action |
| --- | --- |
| `1` | Generate a fresh maze and overwrite the configured output file |
| `2` | Show or hide the shortest path |
| `3` | Cycle through white, blue, cyan and grey walls |
| `4` | Quit |

The default maze occupies 82 columns and 31 rows, plus the menu. If the
walls wrap onto another line, widen the terminal or reduce the maze width.

## Configuration

Each nonempty line contains one `KEY=VALUE` pair. Lines beginning with
`#` after trimming whitespace are comments. Keys are case-insensitive.
Duplicate and unknown keys are rejected.

```ini
WIDTH=20
HEIGHT=15
ENTRY=0,0
EXIT=19,14
OUTPUT_FILE=maze.txt
PERFECT=False
SEED=42
```

All keys except `SEED` are required.

| Key | Accepted value |
| --- | --- |
| `WIDTH` | Integer from 2 to 1000, in cells |
| `HEIGHT` | Integer from 2 to 1000, in cells |
| `ENTRY` | Starting cell as `x,y` |
| `EXIT` | Destination as `x,y`, distinct from the entry |
| `OUTPUT_FILE` | Nonempty file path, relative to the working directory or absolute |
| `PERFECT` | `True`, `yes`, `1` for a tree or `False`, `no`, `0` for braiding, ignoring case |
| `SEED` | Optional integer for reproducible generation |

Coordinates start at `(0, 0)` in the top-left corner. Moving east increases
`x` and moving south increases `y`. Both endpoints must lie inside the grid
and outside the closed cells of the 42 pattern.

The first maze uses the configured seed. Omitting it lets Python choose a
seed. Menu option `1` also uses a fresh seed, leaving the configuration file
unchanged. Restart with the original configuration to reproduce the first maze.

The 7 × 5 pattern needs a one-cell margin on every side. Below 9 × 7 the
generator prints a warning and omits the pattern. A 2 × 2 grid passes the
size check but can contain only one independent loop, so it cannot meet the
two-loop requirement for a game board.

## Maze representation

Each cell stores four wall bits. A set bit closes that side.

| Side | Bit | Mask | Move |
| --- | ---: | ---: | --- |
| North | 0 | 1 | `N` |
| East | 1 | 2 | `E` |
| South | 2 | 4 | `S` |
| West | 3 | 8 | `W` |

For example, hexadecimal `d` is binary `1101`. Its only opening faces east.
Opening that passage also clears the west bit of the cell to its right.
The outer border stays closed. Cells forming the 42 retain all four walls
and have value `f`.

## Algorithms

### Randomized depth-first search (DFS)

The generator starts with every wall closed and reserves the 42 cells.
From the entry it chooses an unvisited neighbour at random, opens the
shared wall and pushes that neighbour onto a stack. When a cell has no
unvisited neighbours, the generator pops it and resumes at the previous
cell. Each new passage adds one cell to the connected region, so no cycle
can form. This spanning tree is the result for `PERFECT=True`.

We chose iterative DFS because an explicit stack lets us backtrack through
long corridors without depending on Python's recursion limit.

### Maze braiding

With `PERFECT=False`, the generator starts from the same tree. It tries
extra openings at the corners and centre, then visits the remaining
corridors in random order looking for dead ends. Opening another wall
between connected cells creates a loop. The generator tests each opening
and rejects it if it would breach the border, disturb the 42 or create
a fully open 3 × 3 area.

### Breadth-first search (BFS)

Every move costs one step. BFS uses a first-in, first-out queue to explore
cells in increasing distance from the entry. The first route it returns
to the exit is therefore a shortest route, even when braiding introduces
several alternatives.

## Output file format

Each grid row contains one hexadecimal digit per cell. A blank line separates
the grid from three lines containing the entry, exit and shortest path.
Every line ends with a newline. For example, a 3 × 2 perfect maze can produce

```text
d53
d56

0,0
2,1
EES
```

Starting at the top left, move east twice and south once to reach the
bottom-right cell. Hiding the path on screen leaves the saved solution intact.

## Reusable module

Build the distribution from the repository root, then install the wheel
in the environment where you want to use it.

```sh
make build
python3 -m pip install ./mazegen-1.0.0-py3-none-any.whl
```

The following example works independently of the configuration parser,
terminal display and output writer.

```python
from mazegen import EAST, MazeGenerator

maze = MazeGenerator(20, 15, entry=(0, 0), exit=(19, 14),
                     perfect=False, seed=42)
maze.generate()

x, y = maze.entry
print(maze.grid[y][x])
print("Can move east?", not (maze.grid[y][x] & EAST))
print(maze.solution)
```

Pass width and height first. The remaining arguments are keyword-only.
Entry defaults to the top left, exit to the bottom right, `perfect` to
`False` and `seed` to `None`. Call `generate()` before reading the grid.
It updates the object in place. Coordinates use `(x, y)`, while indexing
uses `grid[y][x]`. The saved route is available as `maze.solution` and
`maze.solve()` computes it again. See the [package guide](mazegen/README.md)
for additional examples and error handling.

## Testing

Run these commands from the repository root. Press `4` and Enter after
each maze appears to analyse the seeded result.

```sh
make lint
python3 a_maze_ing.py config.txt && python3 maze_analyzer.py maze.txt --max-dead-ends 0
python3 a_maze_ing.py config_perfect.txt && python3 maze_analyzer.py maze_perfect.txt
```

Read the final verdict. The analyser can finish successfully even when
it reports a problem with the board. With the supplied seed of 42 the
20 × 15 examples give the following results.

| Configuration | Reachable cells | Independent loops | Real dead ends | Verdict |
| --- | ---: | ---: | ---: | --- |
| `config.txt` | 280 | 29 | 0 | Pac-Man-USABLE |
| `config_perfect.txt` | 280 | 0 | 29 | PERFECT |

The remaining 20 cells form the closed 42. The analyser checks shared
walls and connectivity but does not validate the route in the footer.
To check that route, replay each letter from the entry, verify that each
passage is open and compare the move count with the BFS distance to the exit.

## Team and project management

| Team member | Responsibilities |
| --- | --- |
| Kinga Wlodarska (`kwlodars`) | Maze generation algorithms and Makefile |
| Maciej Grabski (`magrabsk`) | Terminal rendering and interactive menu |
| Piotr Kruszynski (`pkruszyn`) | Configuration parser, output writer and Python packaging |

### Planning and progress

The initial split separated configuration, generation and display. The
first integration milestone was a maze that could be generated and saved
from a configuration file. Once the file format was working, we connected
the terminal menu and packaged the generator for reuse. Testing then
expanded from the two example configurations to several sizes and seeds.

### What went well

Sharing one wall representation let the writer and renderer consume the
same grid. Keeping the generator independent made it possible to install
the wheel in a clean environment and test it without the terminal menu.

### What could be improved

The 2 × 2 case showed why checking dimensions alone is insufficient for
braided boards. A useful next step is to reject impossible configurations
early and keep automated regression tests for loop counts, border walls,
open 3 × 3 areas and shortest paths.

### Tools

We used Git and GitHub for branches and pull requests, Make for repeatable
commands, flake8 and mypy for code checks, the supplied analyser for maze
statistics, and setuptools and build for distribution packages.

## Bonuses

The braided generator aims to remove every avoidable dead end. The
supplied `config.txt` passes the analyser with `--max-dead-ends 0`.
The analyser counts cells trapped by the border or the closed 42 separately.

## Resources

### References

- [42 project subject](en.subject.pdf) and [provided analyser](maze_analyzer.py)
- [Princeton Algorithms, Undirected Graphs](https://algs4.cs.princeton.edu/41graph/) for DFS, BFS and connectivity
- [Python random](https://docs.python.org/3/library/random.html) for seeded choices and shuffling
- [Python collections.deque](https://docs.python.org/3/library/collections.html#collections.deque) for the BFS queue
- [Python Packaging User Guide](https://packaging.python.org/en/latest/tutorials/packaging-projects/) for building distributions

### AI usage

We used ChatGPT and Codex to review the subject against the implementation,
explain the bit masks and graph algorithms, run checks across maze sizes
and seeds, and investigate edge cases. Codex also helped edit the parser
docstrings and error messages, fix formatting, configure flake8, prepare
this README and complete the MIT license file.

## License

The project and its reusable generator are distributed under the
[MIT License](LICENSE.md).
