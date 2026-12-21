#!/usr/bin/env python3
"""A-Maze-ing - maze generator."""

import sys

from amaze.config import ConfigError, load_config
from amaze.display import PATTERN_COLORS, WALL_COLORS, draw_maze, print_menu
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
            exit_pos=config.exit,
            perfect=config.perfect,
            seed=config.seed,
        )
        maze.generate()
        write_maze(maze, config.output_file)
    except (ConfigError, WriteError, ValueError) as err:
        print(f"Error: {err}", file=sys.stderr)
        return 1

    show_path = False
    color_index = 0
    message = ""

    while True:
        if show_path:
            shown_path = maze.solve()
        else:
            shown_path = ""
        draw_maze(
            maze.grid,
            maze.entry,
            maze.exit_pos,
            shown_path,
            WALL_COLORS[color_index],
            PATTERN_COLORS[color_index],
        )
        if not any(15 in row for row in maze.grid):
            print("Warning: maze too small to draw the '42' pattern")
        print(f"Maze written to {config.output_file}")
        print_menu()
        if message:
            print(message)
            message = ""

        try:
            choice = input("Choice (1-4): ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nGoodbye!")
            return 0

        if choice == "1":
            try:
                maze = MazeGenerator(
                    config.width,
                    config.height,
                    entry=config.entry,
                    exit_pos=config.exit,
                    perfect=config.perfect,
                    seed=None,
                )
                maze.generate()
                write_maze(maze, config.output_file)
            except (WriteError, ValueError) as err:
                print(f"Error: {err}", file=sys.stderr)
                return 1
        elif choice == "2":
            show_path = not show_path
        elif choice == "3":
            color_index = (color_index + 1) % len(WALL_COLORS)
        elif choice == "4":
            print("Goodbye!")
            return 0
        else:
            message = f"Invalid choice {choice}, type a number from 1 to 4"


if __name__ == "__main__":
    sys.exit(main(sys.argv))
