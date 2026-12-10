"""Human-readable summaries of a transcription."""

from src.transcription.models import Transcription
from src.transcription.naming import Notation, key_name, note_name


def summary_line(result: Transcription, notation: Notation | None = None) -> str:
    return (
        f"Tonart: {key_name(result.key_tonic, result.key_is_major, notation)} · "
        f"Tempo: ca. {round(result.tempo_bpm)} BPM · {len(result.notes)} Noten"
    )


def note_names(result: Transcription, notation: Notation | None = None) -> str:
    """Space-separated note names, e.g. 'C4 D4 E4'."""
    notation = notation or Notation()
    flats = notation.uses_flats(result.key_tonic, result.key_is_major)
    return " ".join(note_name(note.midi, flats, notation) for note in result.notes)
