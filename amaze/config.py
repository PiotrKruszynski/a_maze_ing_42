"""Read and validate A-Maze-ing configuration files."""

from dataclasses import dataclass

MANDATORY_KEYS = (
    "WIDTH",
    "HEIGHT",
    "ENTRY",
    "EXIT",
    "OUTPUT_FILE",
    "PERFECT",
)
OPTIONAL_KEYS = ("SEED",)

MIN_SIDE = 2
MAX_SIDE = 1000

TRUE_WORDS = {"true", "1", "yes"}
FALSE_WORDS = {"false", "0", "no"}


class ConfigError(Exception):
    """Raised when a file cannot be read or contains invalid settings."""


@dataclass(frozen=True)
class Config:
    """Store immutable settings for maze generation and file output.

    Entry and exit are zero-based (x, y) coordinates measured from the
    top-left corner. A seed of None lets Python choose a random seed.
    """

    width: int
    height: int
    entry: tuple[int, int]
    exit: tuple[int, int]
    output_file: str
    perfect: bool
    seed: int | None


def read_pairs(path: str) -> dict[str, str]:
    """Read KEY=VALUE lines and return text values keyed by uppercase names.

    Ignore blank lines and lines starting with # after trimming whitespace.
    Report the line number for malformed entries and duplicate keys.
    """
    try:
        with open(path, "r", encoding="utf-8") as handle:
            lines = handle.readlines()
    except OSError as err:
        raise ConfigError(f"Cannot read {path}: {err.strerror}")

    pairs: dict[str, str] = {}
    for number, line in enumerate(lines, start=1):
        text = line.strip()
        if not text or text.startswith("#"):
            continue
        if "=" not in text:
            raise ConfigError(f"Line {number}: expected KEY=VALUE")
        name, _, value = text.partition("=")
        key = name.strip().upper()
        if not key:
            raise ConfigError(f"Line {number}: missing key name")
        if key in pairs:
            raise ConfigError(f"Line {number}: duplicate key {key}")
        pairs[key] = value.strip()
    return pairs


def check_keys(pairs: dict[str, str]) -> None:
    """Raise ConfigError for missing required keys or unknown keys."""
    missing = [key for key in MANDATORY_KEYS if key not in pairs]
    if missing:
        raise ConfigError(f"Missing required keys: {', '.join(missing)}")
    known = set(MANDATORY_KEYS) | set(OPTIONAL_KEYS)
    unknown = sorted(set(pairs) - known)
    if unknown:
        raise ConfigError(f"Unknown keys: {', '.join(unknown)}")


def as_int(pairs: dict[str, str], key: str) -> int:
    """Parse the value of the given key as an integer."""
    raw = pairs[key]
    try:
        return int(raw)
    except ValueError:
        raise ConfigError(f"{key}={raw!r} must be an integer") from None


def as_coords(pairs: dict[str, str], key: str) -> tuple[int, int]:
    """Parse an x,y value as a pair of integers without checking bounds."""
    raw = pairs[key]
    parts = raw.split(",")
    if len(parts) != 2:
        raise ConfigError(f"{key}={raw!r} must use the format x,y")
    try:
        return (int(parts[0]), int(parts[1]))
    except ValueError:
        raise ConfigError(f"{key}={raw!r} must contain two integers") from None


def as_bool(pairs: dict[str, str], key: str) -> bool:
    """Parse true/false, yes/no or 1/0 without regard to case."""
    raw = pairs[key]
    word = raw.lower()
    if word in TRUE_WORDS:
        return True
    if word in FALSE_WORDS:
        return False
    raise ConfigError(
        f"{key}={raw!r} must be true, false, yes, no, 1 or 0"
    )


def validate(config: Config) -> None:
    """Validate the maze dimensions, endpoints and output path.

    Require distinct endpoints inside the grid and a nonempty output path.
    """
    for name, size in (("WIDTH", config.width), ("HEIGHT", config.height)):
        if not MIN_SIDE <= size <= MAX_SIDE:
            raise ConfigError(
                f"{name}={size} is outside the range {MIN_SIDE}..{MAX_SIDE}"
            )
    check_inside("ENTRY", config.entry, config)
    check_inside("EXIT", config.exit, config)
    if config.entry == config.exit:
        raise ConfigError("ENTRY and EXIT must refer to different cells")
    if not config.output_file:
        raise ConfigError("OUTPUT_FILE cannot be empty")


def check_inside(
    name: str, point: tuple[int, int], config: Config
) -> None:
    """Raise ConfigError if the named point lies outside the maze."""
    x, y = point
    if not 0 <= x < config.width or not 0 <= y < config.height:
        raise ConfigError(
            f"{name}={x},{y} is outside the maze "
            f"{config.width}x{config.height}"
        )


def load_config(path: str) -> Config:
    """Load a UTF-8 configuration file and return validated maze settings.

    The optional SEED defaults to None. Raise ConfigError for file access
    errors, malformed entries, missing keys or invalid setting values.
    """
    pairs = read_pairs(path)
    check_keys(pairs)
    config = Config(
        width=as_int(pairs, "WIDTH"),
        height=as_int(pairs, "HEIGHT"),
        entry=as_coords(pairs, "ENTRY"),
        exit=as_coords(pairs, "EXIT"),
        output_file=pairs["OUTPUT_FILE"],
        perfect=as_bool(pairs, "PERFECT"),
        seed=as_int(pairs, "SEED") if "SEED" in pairs else None,
    )
    validate(config)
    return config
