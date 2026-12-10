"""Human-readable summaries of a transcription."""

from src.transcription.models import Transcription
from src.transcription.naming import key_name, key_uses_flats, note_name


def summary_line(result: Transcription) -> str:
    return (
        f"Tonart: {key_name(result.key_tonic, result.key_is_major)} · "
        f"Tempo: ca. {round(result.tempo_bpm)} BPM · {len(result.notes)} Noten"
    )


def note_names(result: Transcription) -> str:
    """Space-separated German note names, e.g. 'C4 D4 E4'."""
    flats = key_uses_flats(result.key_tonic, result.key_is_major)
    return " ".join(note_name(note.midi, flats) for note in result.notes)
