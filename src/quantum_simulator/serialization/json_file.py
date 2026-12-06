"""Read and write the simulator's JSON files, keeping the previous file if a write fails."""

import json
from importlib.resources.abc import Traversable
from pathlib import Path

from .text_file import write_text

# Local saves live under the directory the app runs from.
DATA_DIRECTORY = Path("data")


def read_json(path: Traversable) -> object:
    """Read a JSON file. Raise ValueError with a readable message if it cannot be read."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        raise ValueError(f"Could not read {path.name}: {error.strerror or error}.") from error
    try:
        return json.loads(text)
    except json.JSONDecodeError as error:
        raise ValueError(f"{path.name} is not valid JSON: {error.msg} on line {error.lineno}.") from error


def write_json(path: Path, document: object) -> None:
    """Write a JSON file. Raise OSError if it fails, leaving any earlier file unchanged."""
    text = json.dumps(document, indent=2) + "\n"
    write_text(path, text)
