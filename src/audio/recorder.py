"""Microphone recording via sounddevice."""

import threading

import numpy as np
import sounddevice as sd

from src.audio.clip import AudioClip

DEFAULT_SAMPLE_RATE = 44_100


class RecorderError(Exception):
    """Raised when the microphone cannot be opened."""


class Recorder:
    """Collect microphone input until stopped.

    sounddevice delivers audio on its own thread, so start() and stop() return
    immediately and never block the UI.
    """

    def __init__(self, sample_rate: int = DEFAULT_SAMPLE_RATE) -> None:
        self.sample_rate = sample_rate
        self._chunks: list[np.ndarray] = []
        self._lock = threading.Lock()
        self._stream: sd.InputStream | None = None

    @property
    def is_recording(self) -> bool:
        return self._stream is not None

    def start(self) -> None:
        if self._stream is not None:
            return
        self._chunks = []
        try:
            self._stream = sd.InputStream(
                samplerate=self.sample_rate,
                channels=1,
                dtype="float32",
                callback=self._on_audio,
            )
            self._stream.start()
        except Exception as error:  # PortAudio raises several error types
            self._stream = None
            raise RecorderError(str(error)) from error

    def stop(self) -> AudioClip:
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        return self.current_clip()

    def current_clip(self) -> AudioClip:
        """Everything recorded so far; safe to call while recording."""
        with self._lock:
            chunks = list(self._chunks)
        samples = np.concatenate(chunks) if chunks else np.zeros(0, dtype=np.float32)
        return AudioClip(samples, self.sample_rate)

    def _on_audio(self, indata: np.ndarray, frames: int, time, status) -> None:
        with self._lock:
            self._chunks.append(indata[:, 0].copy())
