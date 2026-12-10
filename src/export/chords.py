"""Suggest one accompanying chord per bar for a melody."""

from dataclasses import dataclass

import numpy as np

from src.export.quantize import BEATS_PER_BAR, STEPS_PER_BEAT, GridNote, bar_count

# Diatonic triads as (semitones above the key tonic, is_minor).
MAJOR_KEY_CHORDS = [(0, False), (2, True), (4, True), (5, False), (7, False), (9, True)]
MINOR_KEY_CHORDS = [(0, True), (3, False), (5, True), (7, False), (8, False), (10, False)]
# Prefer the main chords (I, IV, V) when the melody fits several equally well.
CHORD_PRIORITY = {0: 0.3, 5: 0.15, 7: 0.2}


@dataclass(frozen=True)
class Chord:
    root: int  # pitch class
    is_minor: bool

    @property
    def pitch_classes(self) -> set[int]:
        third = 3 if self.is_minor else 4
        return {self.root, (self.root + third) % 12, (self.root + 7) % 12}


def _bar_weights(grid: list[GridNote], bar: int) -> np.ndarray:
    steps_per_bar = STEPS_PER_BEAT * BEATS_PER_BAR
    bar_start, bar_end = bar * steps_per_bar, (bar + 1) * steps_per_bar
    weights = np.zeros(12)
    for note in grid:
        overlap = min(note.end, bar_end) - max(note.start, bar_start)
        if overlap > 0:
            # Notes on the downbeat shape the harmony more than passing notes.
            accent = 1.5 if note.start == bar_start else 1.0
            weights[note.midi % 12] += overlap * accent
    return weights


def _score(item: tuple[Chord, float], weights: np.ndarray, previous: Chord | None) -> float:
    chord, bonus = item
    fit = sum(weights[pc] for pc in chord.pitch_classes)
    return fit + bonus * 0.5 + (0.05 if chord == previous else 0.0)


def suggest_chords(grid: list[GridNote], key_tonic: int, key_is_major: bool) -> list[Chord | None]:
    """One diatonic triad per bar, or None for bars without notes."""
    candidates = [
        (Chord((key_tonic + offset) % 12, minor), CHORD_PRIORITY.get(offset, 0.0))
        for offset, minor in (MAJOR_KEY_CHORDS if key_is_major else MINOR_KEY_CHORDS)
    ]
    chords: list[Chord | None] = []
    previous: Chord | None = None
    for bar in range(bar_count(grid)):
        weights = _bar_weights(grid, bar)
        total = weights.sum()
        if total == 0:
            chords.append(None)
            continue

        previous = max(candidates, key=lambda item: _score(item, weights / total, previous))[0]
        chords.append(previous)
    return chords
