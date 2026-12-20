"""Writing the generated maze to the output file."""

from mazegen import MazeGenerator


class WriteError(Exception):
    """Error while writing the output file."""


def format_maze(maze: MazeGenerator) -> str:
    """Return the whole output-file text for the maze."""
    lines = [
        "".join(format(cell, "x") for cell in row)
        for row in maze.grid
    ]
    lines.append("")
    lines.append(f"{maze.entry[0]},{maze.entry[1]}")
    lines.append(f"{maze.exit_pos[0]},{maze.exit_pos[1]}")
    lines.append(maze.solve())
    return "\n".join(lines) + "\n"


def write_maze(maze: MazeGenerator, path: str) -> None:
    """Write the maze to path, raising WriteError when it fails."""
    try:
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(format_maze(maze))
    except OSError as err:
        raise WriteError(f"cannot write {path}: {err.strerror}") from None
