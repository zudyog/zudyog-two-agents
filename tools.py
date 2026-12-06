"""The only tool the writer agent has: reading a note from the `notes` folder.

The checker agent has NO tools. It only judges what our code hands it (see agents.py)."""
from pathlib import Path

NOTES = Path(__file__).parent / "notes"
MAX_CHARS = 5000   # a longer note is cut


def list_notes() -> str:
    """List the notes you can read."""
    names = sorted(p.name for p in NOTES.iterdir() if p.is_file())
    return "\n".join(names) if names else "There are no notes."


def read_note(name: str) -> str:
    """Read one note. Give the file name exactly as shown by list_notes."""
    if not isinstance(name, str) or Path(name).name != name or not name.strip():
        return "Blocked: give only a file name from list_notes, no folders."
    path = NOTES / name
    if not path.is_file():
        return f"No such note: {name}"
    try:
        text = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return f"Could not read {name}."
    return text[:MAX_CHARS] + ("\n[cut]" if len(text) > MAX_CHARS else "")


TOOLS = [list_notes, read_note]
AVAILABLE = {t.__name__: t for t in TOOLS}
