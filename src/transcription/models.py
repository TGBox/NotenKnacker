"""Data types produced by the transcription."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Note:
    """A detected note: MIDI pitch plus start and end time in seconds."""

    midi: int
    start: float
    end: float

    @property
    def duration(self) -> float:
        return self.end - self.start


@dataclass(frozen=True)
class Transcription:
    notes: list[Note] = field(default_factory=list)
    tempo_bpm: float = 120.0
    key_tonic: int = 0  # pitch class 0-11, 0 = C
    key_is_major: bool = True
    tuning_offset: float = 0.0  # semitones the singer was off from A=440 Hz
