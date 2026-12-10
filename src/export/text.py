"""Plain-text export: note names, timings and chords per bar."""

from src.export.chords import suggest_chords
from src.export.quantize import BEATS_PER_BAR, STEPS_PER_BEAT, quantize
from src.transcription.formatting import note_names, summary_line
from src.transcription.models import Transcription
from src.transcription.naming import Notation, chord_name, note_name


def chord_line(result: Transcription, notation: Notation) -> str:
    """'| C | F | G | C |' style chord chart, four bars per line."""
    grid = quantize(result)
    flats = notation.uses_flats(result.key_tonic, result.key_is_major)
    chords = suggest_chords(grid, result.key_tonic, result.key_is_major)
    names = [chord_name(c.root, c.is_minor, flats, notation) if c else "–" for c in chords]
    lines = []
    for i in range(0, len(names), 4):
        lines.append("| " + " | ".join(f"{name:<4}" for name in names[i : i + 4]) + " |")
    return "\n".join(lines)


def bar_note_lines(result: Transcription, notation: Notation) -> list[str]:
    """Note names grouped by bar."""
    grid = quantize(result)
    flats = notation.uses_flats(result.key_tonic, result.key_is_major)
    steps_per_bar = STEPS_PER_BEAT * BEATS_PER_BAR
    bars: dict[int, list[str]] = {}
    for note in grid:
        bars.setdefault(note.start // steps_per_bar, []).append(
            note_name(note.midi, flats, notation)
        )
    return [f"Takt {bar + 1:>3}: {' '.join(names)}" for bar, names in sorted(bars.items())]


def export_text(result: Transcription, notation: Notation, title: str = "") -> str:
    flats = notation.uses_flats(result.key_tonic, result.key_is_major)
    parts = []
    if title:
        parts += [title, "=" * len(title), ""]
    parts += [
        summary_line(result, notation),
        "",
        "Notenfolge:",
        note_names(result, notation),
        "",
        "Akkorde (Vorschlag, ein Akkord pro Takt):",
        chord_line(result, notation),
        "",
        "Noten pro Takt:",
        *bar_note_lines(result, notation),
        "",
        "Noten mit Zeiten (Sekunden):",
    ]
    parts += [
        f"{note.start:7.2f} – {note.end:7.2f}  {note_name(note.midi, flats, notation)}"
        for note in result.notes
    ]
    return "\n".join(parts) + "\n"
