#!/usr/bin/env python3
"""A-Maze-ing - maze generator."""

import sys

from amaze.config import ConfigError, load_config
from amaze.writer import WriteError, write_maze
from mazegen import MazeGenerator


def main(argv: list[str]) -> int:
    """Return 0 if OK and 1 if not."""
    if len(argv) != 2:
        print("usage: python3 a_maze_ing.py config.txt", file=sys.stderr)
        return 1
    try:
        config = load_config(argv[1])
        maze = MazeGenerator(
            config.width,
            config.height,
            entry=config.entry,
            exit=config.exit,
            perfect=config.perfect,
            seed=config.seed,
        )
        maze.generate()
        write_maze(maze, config.output_file)
        print(f"Maze written to {config.output_file}")
    except (ConfigError, WriteError, ValueError) as err:
        print(f"Error: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
    