"""Load and save audio files."""

from pathlib import Path

import numpy as np
import soundfile as sf

from src.audio.clip import AudioClip

# Formats libsndfile can read; MP3 is supported since libsndfile 1.1.
SUPPORTED_EXTENSIONS = (".wav", ".mp3", ".flac", ".ogg", ".aiff", ".aif")


class AudioLoadError(Exception):
    """Raised when an audio file cannot be read."""


def to_mono(samples: np.ndarray) -> np.ndarray:
    """Average all channels into a single float32 channel."""
    if samples.ndim == 1:
        return samples.astype(np.float32, copy=False)
    return samples.mean(axis=1).astype(np.float32)


def load_audio(path: Path) -> AudioClip:
    """Read an audio file and return it as a mono clip."""
    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise AudioLoadError(f"Unsupported file type: {path.suffix}")
    try:
        samples, sample_rate = sf.read(path, dtype="float32", always_2d=False)
    except (sf.LibsndfileError, RuntimeError) as error:
        raise AudioLoadError(str(error)) from error
    return AudioClip(to_mono(samples), int(sample_rate))


def save_wav(clip: AudioClip, path: Path) -> None:
    """Write a clip as 16-bit PCM WAV."""
    sf.write(path, clip.samples, clip.sample_rate, subtype="PCM_16")
