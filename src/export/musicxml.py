"""Build a music21 score and write it as MusicXML."""

from pathlib import Path

from music21 import clef, harmony, key, metadata, meter, note, stream, tempo

from src.export.chords import suggest_chords
from src.export.quantize import BEATS_PER_BAR, STEPS_PER_BEAT, quantize
from src.transcription.models import Transcription
from src.transcription.naming import Notation

# music21 spells pitch classes in English with '-' for flat.
M21_SHARPS = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
M21_FLATS = ("C", "D-", "D", "E-", "E", "F", "G-", "G", "A-", "A", "B-", "B")


def _spell(midi: int, flats: bool) -> str:
    names = M21_FLATS if flats else M21_SHARPS
    return f"{names[midi % 12]}{midi // 12 - 1}"


def _rest(steps: int) -> note.Rest:
    rest = note.Rest()
    rest.quarterLength = steps / STEPS_PER_BEAT
    return rest


def build_score(result: Transcription, notation: Notation, title: str = "") -> stream.Score:
    flats = notation.uses_flats(result.key_tonic, result.key_is_major)
    grid = quantize(result)
    part = stream.Part()

    median_pitch = sorted(n.midi for n in grid)[len(grid) // 2] if grid else 60
    part.insert(0, clef.BassClef() if median_pitch < 55 else clef.TrebleClef())
    tonic = (M21_FLATS if flats else M21_SHARPS)[result.key_tonic]
    part.insert(0, key.Key(tonic, "major" if result.key_is_major else "minor"))
    part.insert(0, meter.TimeSignature(f"{BEATS_PER_BAR}/4"))

    position = 0
    for grid_note in grid:
        if grid_note.start > position:
            part.insert(position / STEPS_PER_BEAT, _rest(grid_note.start - position))
        m21_note = note.Note(_spell(grid_note.midi, flats))
        m21_note.quarterLength = grid_note.length / STEPS_PER_BEAT
        part.insert(grid_note.start / STEPS_PER_BEAT, m21_note)
        position = grid_note.end
    steps_per_bar = STEPS_PER_BEAT * BEATS_PER_BAR
    if position % steps_per_bar:
        part.insert(position / STEPS_PER_BEAT, _rest(steps_per_bar - position % steps_per_bar))

    score = stream.Score([part])
    score.metadata = metadata.Metadata(title=title or "NotenKnacker", composer="NotenKnacker")
    score = score.makeNotation()

    # Annotations go in after the measures exist so they never create extra voices.
    measures = list(score.parts[0].getElementsByClass(stream.Measure))
    if measures:
        measures[0].insert(0, tempo.MetronomeMark(number=round(result.tempo_bpm)))
    chords = suggest_chords(grid, result.key_tonic, result.key_is_major)
    for measure, chord in zip(measures, chords, strict=False):
        if chord is not None:
            symbol = harmony.ChordSymbol(
                root=(M21_FLATS if flats else M21_SHARPS)[chord.root],
                kind="minor" if chord.is_minor else "major",
            )
            symbol.writeAsChord = False
            symbol.quarterLength = 0
            measure.insert(0, symbol)
    return score


def write_musicxml(result: Transcription, notation: Notation, path: Path, title: str = "") -> Path:
    score = build_score(result, notation, title)
    return Path(score.write("musicxml", fp=path))
