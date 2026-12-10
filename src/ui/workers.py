"""Background workers so file I/O never blocks the UI thread."""

from pathlib import Path

from PySide6.QtCore import QObject, Signal, Slot

from src.audio.clip import AudioClip
from src.audio.loader import AudioLoadError, load_audio
from src.transcription.pitch import transcribe


class LoadAudioWorker(QObject):
    finished = Signal(object, str)  # AudioClip, file name
    failed = Signal(str)

    def __init__(self, path: Path) -> None:
        super().__init__()
        self.path = path

    @Slot()
    def run(self) -> None:
        try:
            self.finished.emit(load_audio(self.path), self.path.name)
        except AudioLoadError as error:
            self.failed.emit(str(error))


class TranscribeWorker(QObject):
    """Runs the pitch -> notes pipeline off the UI thread."""

    progress = Signal(str)
    finished = Signal(object)  # Transcription
    failed = Signal(str)

    def __init__(self, clip: AudioClip) -> None:
        super().__init__()
        self.clip = clip

    @Slot()
    def run(self) -> None:
        try:
            self.finished.emit(transcribe(self.clip, self.progress.emit))
        except Exception as error:  # noqa: BLE001 - keep the UI alive whatever librosa raises
            self.failed.emit(str(error))
