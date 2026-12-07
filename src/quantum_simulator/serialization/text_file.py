"""Read text files, and write them atomically."""

import tempfile
from importlib.resources.abc import Traversable
from pathlib import Path


def read_text(path: Traversable) -> str:
    """Read UTF-8 text. Raise ValueError with a readable message if it cannot be read."""
    try:
        return path.read_text(encoding="utf-8")
    except OSError as error:
        raise ValueError(f"Could not read {path.name}: {error.strerror or error}.") from error
    except UnicodeDecodeError:
        raise ValueError(f"{path.name} is not UTF-8 text.") from None


def write_text(path: Path, text: str) -> None:
    """Write UTF-8 text, keeping the previous file if writing fails."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_file = tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, prefix=f"{path.name}.", suffix=".tmp", delete=False
    )
    temporary_path = Path(temporary_file.name)
    try:
        with temporary_file:
            temporary_file.write(text)
        temporary_path.replace(path)
    except OSError:
        temporary_path.unlink(missing_ok=True)
        raise
