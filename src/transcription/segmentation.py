"""Turn a frame-wise pitch track into discrete notes.

Pure numpy so it can be unit-tested without audio.
"""

import itertools

import numpy as np

from src.transcription.models import Note


def rearticulated_onsets(
    onsets: np.ndarray, rms: np.ndarray, dip_ratio: float = 0.6, window: int = 4
) -> np.ndarray:
    """Keep onsets preceded by a clear loudness dip (a new syllable).

    Onset detectors also fire on vibrato; a re-sung note shows a short dip first.
    """
    kept = []
    for frame in onsets:
        before = rms[max(0, frame - window) : frame + 1]
        after = rms[frame : frame + window + 1]
        if len(before) and len(after) and before.min() < dip_ratio * np.median(after):
            kept.append(frame)
    return np.asarray(kept, dtype=int)


def estimate_tuning_offset(midi_track: np.ndarray) -> float:
    """Median deviation from the nearest semitone, in semitones (-0.5 .. 0.5)."""
    voiced = midi_track[~np.isnan(midi_track)]
    if len(voiced) == 0:
        return 0.0
    deviation = voiced - np.round(voiced)
    # Circular mean keeps values near +-0.5 from cancelling out.
    angle = np.angle(np.mean(np.exp(2j * np.pi * deviation)))
    return float(angle / (2 * np.pi))


def median_smooth(values: np.ndarray, width: int) -> np.ndarray:
    """NaN-aware running median; NaN frames stay NaN."""
    if width <= 1:
        return values.copy()
    half = width // 2
    padded = np.pad(values, half, mode="constant", constant_values=np.nan)
    windows = np.lib.stride_tricks.sliding_window_view(padded, width)
    smoothed = np.full(len(values), np.nan)
    voiced = ~np.isnan(values)
    if voiced.any():
        smoothed[voiced] = np.nanmedian(windows[voiced], axis=1)
    return smoothed


def _stable_segments(
    pitch: np.ndarray, max_slope: float, max_drift: float
) -> list[tuple[int, int]]:
    """Split the track into stretches of steady pitch: (start, end_exclusive) frames.

    A frame is steady when the pitch barely moves between its neighbours, which
    drops slides between notes. A segment also ends once the pitch drifts more
    than `max_drift` semitones away from where the segment started.
    """
    slope = np.abs(np.gradient(pitch)) if len(pitch) > 1 else np.zeros(len(pitch))
    steady = ~np.isnan(pitch) & (np.nan_to_num(slope, nan=np.inf) <= max_slope)
    segments: list[tuple[int, int]] = []
    start: int | None = None
    for i in range(len(pitch) + 1):
        if i < len(pitch) and steady[i]:
            if start is None:
                start = i
            elif abs(pitch[i] - np.median(pitch[start:i])) > max_drift:
                segments.append((start, i))
                start = i
        elif start is not None:
            segments.append((start, i))
            start = None
    return segments


def segment_notes(
    midi_track: np.ndarray,
    frame_time: float,
    onset_frames: np.ndarray | None = None,
    min_note_seconds: float = 0.1,
    smooth_frames: int = 5,
    tuning_offset: float = 0.0,
    max_slope: float = 0.25,
    max_drift: float = 0.6,
    legato_gap_seconds: float = 0.15,
) -> list[Note]:
    """Group frames of (fractional) MIDI pitch into notes.

    midi_track: one value per frame, NaN where nothing is sung.
    onset_frames: frames where a new note starts even if the pitch repeats.
    max_slope: semitones per frame above which a frame counts as a slide.
    """
    if len(midi_track) == 0:
        return []
    pitch = median_smooth(midi_track - tuning_offset, smooth_frames)
    min_frames = max(1, round(min_note_seconds / frame_time))
    onsets = np.asarray(sorted(onset_frames), dtype=int) if onset_frames is not None else None

    # Steady stretches become note candidates; split repeated pitches at onsets.
    candidates: list[tuple[int, int, int]] = []
    for start, end in _stable_segments(pitch, max_slope, max_drift):
        cuts = [start]
        if onsets is not None:
            inner = onsets[(onsets >= start + min_frames) & (onsets <= end - min_frames)]
            for frame in inner:
                if frame - cuts[-1] >= min_frames:
                    cuts.append(int(frame))
        cuts.append(end)
        for seg_start, seg_end in itertools.pairwise(cuts):
            if seg_end - seg_start >= min_frames:
                midi = int(np.round(np.median(pitch[seg_start:seg_end])))
                candidates.append((midi, seg_start, seg_end))

    # Merge neighbours of equal pitch unless an onset separates them.
    merged: list[list[int]] = []
    for midi, start, end in candidates:
        if merged and merged[-1][0] == midi:
            previous_end = merged[-1][2]
            gap_has_onset = onsets is not None and bool(
                np.any((onsets >= previous_end - 2) & (onsets <= start + 2))
            )
            if not gap_has_onset and (start - previous_end) * frame_time <= legato_gap_seconds:
                merged[-1][2] = end
                continue
        merged.append([midi, start, end])

    # Give short slides/gaps to the note before them so the rhythm stays legato.
    notes: list[Note] = []
    for index, (midi, start, end) in enumerate(merged):
        if index + 1 < len(merged):
            next_start = merged[index + 1][1]
            if (next_start - end) * frame_time <= legato_gap_seconds:
                end = next_start
        notes.append(Note(midi, start * frame_time, end * frame_time))
    return notes
