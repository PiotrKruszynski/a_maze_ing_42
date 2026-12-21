# mazegen

Maze generator for rectangular grids. Produces either a perfect maze (exactly
one route between any two cells) or a braided board with loops and no dead
ends. Pure standard library, no dependencies.

## Install

```
pip install mazegen-1.0.0-py3-none-any.whl
```

## Create a maze

```python
from mazegen import MazeGenerator

maze = MazeGenerator(20, 15, seed=42)
maze.generate()
```

`width` and `height` are positional and count cells, not pixels. Everything
else is keyword-only:

| parameter | default | meaning |
|---|---|---|
| `entry` | `(0, 0)` | start cell as `(x, y)`, zero-based |
| `exit` | bottom-right | target cell as `(x, y)` |
| `perfect` | `False` | `True` for a single-route maze, `False` for a braided board |
| `seed` | `None` | fixing it makes the maze reproducible; `None` draws a random one |

`generate()` does the work and must be called before reading the result.
Calling the constructor alone leaves every wall standing.

## Read the result

`maze.grid` is a list of rows indexed `grid[y][x]`. Each cell is an integer
whose low four bits mark the walls that are **closed**:

| bit | value | wall |
|---|---|---|
| 0 | 1 | north |
| 1 | 2 | east |
| 2 | 4 | south |
| 3 | 8 | west |

So `0xa` (1010) has east and west closed, leaving a vertical corridor, and
`0xf` is a cell sealed on all four sides.

A wall between two neighbours is stored twice, once in each cell, and the two
records always agree.

```python
cell = maze.grid[0][0]
open_to_the_east = not cell & 2
```

`maze.solve()` returns the shortest route from entry to exit as a string of
`N`, `E`, `S` and `W` (or `""` if no route exists)..

```python
print(maze.solution)      # 'EESENEEESENEE...'
```

`maze.stamp` holds the set of `(x, y)` cells that form the "42" figure after
`generate()` runs. They stay sealed and the generator never carves through
them. On a grid too small to hold the figure the set is empty and a message
goes to standard error.

## Errors

`maze.stamp` holds the set of `(x, y)` cells that form the "42" figure after
`generate()` runs. They stay sealed and the generator never carves through
them. On a grid too small to hold the figure the set is empty and a message
goes to standard error.

## License

MIT, see LICENSE.md.