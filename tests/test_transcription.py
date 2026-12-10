import numpy as np
import pytest

from src.audio.clip import AudioClip
from src.transcription.analysis import estimate_key, fold_tempo
from src.transcription.models import Note
from src.transcription.naming import (
    Accidentals,
    Language,
    Notation,
    chord_name,
    key_name,
    note_name,
)
from src.transcription.pitch import transcribe
from src.transcription.segmentation import estimate_tuning_offset, segment_notes

FRAME = 0.02


def track(*parts: tuple[float | None, int]) -> np.ndarray:
    """Build a pitch track from (midi or None for silence, frame count) parts."""
    return np.concatenate([np.full(n, np.nan if m is None else m, dtype=float) for m, n in parts])


def test_german_note_names() -> None:
    assert note_name(60) == "C4"
    assert note_name(71) == "H4"
    assert note_name(70) == "Ais4"
    assert note_name(70, use_flats=True) == "B4"
    assert note_name(66) == "Fis4"
    assert note_name(63, use_flats=True) == "Es4"


def test_english_note_names() -> None:
    english = Notation(Language.ENGLISH)
    assert note_name(71, notation=english) == "B4"
    assert note_name(70, notation=english) == "A#4"
    assert note_name(70, use_flats=True, notation=english) == "Bb4"
    assert note_name(61, use_flats=True, notation=english) == "Db4"


def test_accidental_preference() -> None:
    assert Notation().uses_flats(5, True)  # F major -> auto flats
    assert not Notation().uses_flats(2, True)  # D major -> auto sharps
    assert Notation(accidentals=Accidentals.SHARPS).uses_flats(5, True) is False
    assert Notation(accidentals=Accidentals.FLATS).uses_flats(2, True) is True


def test_english_key_and_chord_names() -> None:
    english = Notation(Language.ENGLISH)
    assert key_name(6, False, english) == "F# minor"
    assert key_name(10, True, english) == "Bb major"
    assert chord_name(11, True, False, english) == "Bm"
    assert chord_name(11, True, False) == "Hm"


def test_german_key_names() -> None:
    assert key_name(2, True) == "D-Dur"
    assert key_name(9, False) == "a-Moll"
    assert key_name(10, True) == "B-Dur"
    assert key_name(6, False) == "fis-Moll"


def test_segment_simple_melody() -> None:
    notes = segment_notes(track((60, 20), (None, 5), (62, 20), (64, 30)), FRAME)
    assert [n.midi for n in notes] == [60, 62, 64]
    assert notes[0].start == pytest.approx(0.0)
    assert notes[2].duration == pytest.approx(0.6, abs=0.05)


def test_segment_ignores_slide_between_notes() -> None:
    slide = np.linspace(60, 67, 8)
    pitch = np.concatenate([np.full(20, 60.0), slide, np.full(20, 67.0)])
    assert [n.midi for n in segment_notes(pitch, FRAME)] == [60, 67]


def test_segment_drops_short_blips() -> None:
    pitch = track((60, 20), (61, 2), (60, 20))
    assert [n.midi for n in segment_notes(pitch, FRAME)] == [60]


def test_segment_splits_repeated_note_at_onset() -> None:
    pitch = track((64, 40))
    notes = segment_notes(pitch, FRAME, onset_frames=np.array([0, 20]))
    assert [n.midi for n in notes] == [64, 64]


def test_tuning_offset_corrects_flat_singer() -> None:
    pitch = track((59.6, 20), (61.6, 20))
    offset = estimate_tuning_offset(pitch)
    assert offset == pytest.approx(-0.4, abs=0.01)
    notes = segment_notes(pitch, FRAME, tuning_offset=offset)
    assert [n.midi for n in notes] == [60, 62]


def test_estimate_key_c_major_scale() -> None:
    scale = [60, 62, 64, 65, 67, 69, 71, 72, 67, 64, 60]
    notes = [Note(m, i * 0.5, i * 0.5 + 0.5) for i, m in enumerate(scale)]
    assert estimate_key(notes) == (0, True)


def test_fold_tempo() -> None:
    assert fold_tempo(215) == pytest.approx(107.5)
    assert fold_tempo(40) == 80
    assert fold_tempo(0) == 100


def sung_melody(midis: list[int], seconds: float, sr: int = 22_050) -> np.ndarray:
    """Voice-like tone: harmonics, slight vibrato, short gaps between notes."""
    out = []
    for midi in midis:
        t = np.arange(int(seconds * sr)) / sr
        freq = 440 * 2 ** ((midi - 69) / 12) * (1 + 0.004 * np.sin(2 * np.pi * 5.5 * t))
        phase = 2 * np.pi * np.cumsum(freq) / sr
        tone = sum(np.sin(k * phase) / k for k in range(1, 5))
        envelope = np.minimum(1, np.minimum(t, t[::-1]) / 0.02)
        out += [0.3 * tone * envelope, np.zeros(int(0.05 * sr))]
    return np.concatenate(out).astype(np.float32)


def test_transcribe_synthetic_melody() -> None:
    # "Alle meine Entchen" opening in C major: C D E F G G
    melody = [48, 50, 52, 53, 55, 55]
    result = transcribe(AudioClip(sung_melody(melody, 0.4), 22_050))
    assert [n.midi for n in result.notes] == melody


def test_rearticulated_onsets_needs_loudness_dip() -> None:
    from src.transcription.segmentation import rearticulated_onsets

    rms = np.array([1.0] * 10 + [0.2, 0.3] + [1.0] * 10)
    kept = rearticulated_onsets(np.array([5, 12]), rms)
    assert kept.tolist() == [12]
