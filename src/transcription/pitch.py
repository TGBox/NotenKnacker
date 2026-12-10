"""Pitch tracking with librosa's pYIN and the full audio -> notes pipeline."""

from collections.abc import Callable

import librosa
import numpy as np

from src.audio.clip import AudioClip
from src.transcription.analysis import estimate_key, fold_tempo
from src.transcription.models import Transcription
from src.transcription.segmentation import (
    estimate_tuning_offset,
    rearticulated_onsets,
    segment_notes,
)

ANALYSIS_SAMPLE_RATE = 22_050
HOP_LENGTH = 512  # ~23 ms per frame
FRAME_LENGTH = 2048
VOICE_FMIN = librosa.note_to_hz("D2")
VOICE_FMAX = librosa.note_to_hz("C6")
MIN_VOICED_PROBABILITY = 0.3
SILENCE_DB = -35.0  # frames this far below the loudest part count as silence


def frame_rms(samples: np.ndarray) -> np.ndarray:
    return librosa.feature.rms(y=samples, frame_length=FRAME_LENGTH, hop_length=HOP_LENGTH)[0]


def track_pitch(samples: np.ndarray, sample_rate: int) -> np.ndarray:
    """Fractional MIDI pitch per frame, NaN where nothing is sung."""
    f0, voiced, probability = librosa.pyin(
        samples,
        fmin=VOICE_FMIN,
        fmax=VOICE_FMAX,
        sr=sample_rate,
        frame_length=FRAME_LENGTH,
        hop_length=HOP_LENGTH,
    )
    rms = frame_rms(samples)
    loud = librosa.amplitude_to_db(rms, ref=np.max)[: len(f0)] > SILENCE_DB
    keep = voiced & (probability >= MIN_VOICED_PROBABILITY) & loud
    # pYIN pins unvoiced noise to the search floor; ignore those frames too.
    keep &= f0 > VOICE_FMIN * 1.02
    midi = librosa.hz_to_midi(np.where(keep, f0, np.nan))
    return np.asarray(midi, dtype=float)


def transcribe(clip: AudioClip, progress: Callable[[str], None] | None = None) -> Transcription:
    """Run the whole pipeline on a mono clip."""
    report = progress or (lambda _message: None)
    if clip.is_empty:
        return Transcription()

    report("Bereite Audio vor …")
    samples = librosa.resample(
        clip.samples, orig_sr=clip.sample_rate, target_sr=ANALYSIS_SAMPLE_RATE
    )
    frame_time = HOP_LENGTH / ANALYSIS_SAMPLE_RATE

    report("Erkenne Tonhöhen …")
    midi_track = track_pitch(samples, ANALYSIS_SAMPLE_RATE)

    report("Erkenne Notenanfänge und Tempo …")
    onset_env = librosa.onset.onset_strength(
        y=samples, sr=ANALYSIS_SAMPLE_RATE, hop_length=HOP_LENGTH
    )
    onsets = librosa.onset.onset_detect(
        onset_envelope=onset_env, sr=ANALYSIS_SAMPLE_RATE, hop_length=HOP_LENGTH
    )
    tempo, _beats = librosa.beat.beat_track(
        onset_envelope=onset_env, sr=ANALYSIS_SAMPLE_RATE, hop_length=HOP_LENGTH
    )

    report("Bilde Noten …")
    onsets = rearticulated_onsets(onsets, frame_rms(samples))
    tuning = estimate_tuning_offset(midi_track)
    notes = segment_notes(midi_track, frame_time, onsets, tuning_offset=tuning)
    tonic, is_major = estimate_key(notes)
    return Transcription(
        notes=notes,
        tempo_bpm=fold_tempo(float(np.atleast_1d(tempo)[0])),
        key_tonic=tonic,
        key_is_major=is_major,
        tuning_offset=tuning,
    )
