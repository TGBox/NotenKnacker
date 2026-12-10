from pathlib import Path

import numpy as np
import pytest

from src.audio.clip import AudioClip
from src.audio.loader import AudioLoadError, load_audio, save_wav, to_mono
from src.audio.waveform import compute_envelope


def sine(seconds: float = 0.5, sample_rate: int = 22_050) -> np.ndarray:
    t = np.arange(int(seconds * sample_rate)) / sample_rate
    return (0.5 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)


def test_save_and_load_roundtrip(tmp_path: Path) -> None:
    clip = AudioClip(sine(), 22_050)
    path = tmp_path / "a.wav"
    save_wav(clip, path)
    loaded = load_audio(path)
    assert loaded.sample_rate == 22_050
    assert loaded.duration == pytest.approx(0.5)
    assert np.allclose(loaded.samples, clip.samples, atol=1e-3)


def test_load_rejects_unknown_extension(tmp_path: Path) -> None:
    with pytest.raises(AudioLoadError):
        load_audio(tmp_path / "x.txt")


def test_load_reports_broken_file(tmp_path: Path) -> None:
    path = tmp_path / "broken.wav"
    path.write_bytes(b"not audio")
    with pytest.raises(AudioLoadError):
        load_audio(path)


def test_to_mono_averages_channels() -> None:
    stereo = np.array([[1.0, 0.0], [0.5, 0.5]], dtype=np.float32)
    assert np.allclose(to_mono(stereo), [0.5, 0.5])


def test_envelope_min_max() -> None:
    samples = np.array([0.1, -0.2, 0.3, -0.4], dtype=np.float32)
    mins, maxs = compute_envelope(samples, 2)
    assert np.allclose(mins, [-0.2, -0.4])
    assert np.allclose(maxs, [0.1, 0.3])


def test_envelope_handles_empty_and_more_buckets_than_samples() -> None:
    assert len(compute_envelope(np.zeros(0, dtype=np.float32), 10)[0]) == 0
    mins, _ = compute_envelope(np.ones(3, dtype=np.float32), 10)
    assert len(mins) == 3


def test_load_mp3(tmp_path: Path) -> None:
    import soundfile as sf

    path = tmp_path / "a.mp3"
    sf.write(path, sine(), 22_050, format="MP3")
    assert load_audio(path).duration == pytest.approx(0.5, abs=0.1)
