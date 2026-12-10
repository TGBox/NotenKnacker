"""Key and tempo estimation."""

import numpy as np

from src.transcription.models import Note

# Krumhansl-Kessler key profiles, index 0 = tonic.
MAJOR_PROFILE = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
MINOR_PROFILE = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])


def estimate_key(notes: list[Note]) -> tuple[int, bool]:
    """Return (tonic pitch class, is_major) using duration-weighted pitch classes."""
    histogram = np.zeros(12)
    for note in notes:
        histogram[note.midi % 12] += note.duration
    if not histogram.any():
        return 0, True
    best = (-np.inf, 0, True)
    for tonic in range(12):
        rotated = np.roll(histogram, -tonic)
        for profile, is_major in ((MAJOR_PROFILE, True), (MINOR_PROFILE, False)):
            score = np.corrcoef(rotated, profile)[0, 1]
            if score > best[0]:
                best = (score, tonic, is_major)
    return best[1], best[2]


def fold_tempo(bpm: float, low: float = 60.0, high: float = 160.0) -> float:
    """Halve or double a tempo until it lies in a singable range."""
    if bpm <= 0 or not np.isfinite(bpm):
        return 100.0
    while bpm < low:
        bpm *= 2
    while bpm > high:
        bpm /= 2
    return bpm
