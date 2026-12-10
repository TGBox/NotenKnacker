import numpy as np
import pytest
from PySide6.QtCore import QSettings

from src.audio.clip import AudioClip
from src.audio.loader import save_wav
from src.ui.main_window import MainWindow
from src.ui.theme import Theme


class FakeRecorder:
    """Stands in for the microphone so tests run without audio hardware."""

    def __init__(self) -> None:
        self.is_recording = False

    def start(self) -> None:
        self.is_recording = True

    def stop(self) -> AudioClip:
        self.is_recording = False
        return self.current_clip()

    def current_clip(self) -> AudioClip:
        return AudioClip(np.full(4410, 0.1, dtype=np.float32), 44_100)


@pytest.fixture
def window(qtbot, qapp, tmp_path):
    qapp.setOrganizationName("NotenKnackerTest")
    qapp.setApplicationName("NotenKnackerTest")
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path))
    win = MainWindow(recorder=FakeRecorder())
    qtbot.addWidget(win)
    return win


def test_recording_sets_clip_and_enables_save(window) -> None:
    window.record_action.setChecked(True)
    assert window.recorder.is_recording
    assert not window.open_action.isEnabled()
    window.record_action.setChecked(False)
    assert window.clip is not None and window.clip.duration == pytest.approx(0.1)
    assert window.save_action.isEnabled()


def test_open_file_loads_in_background(window, qtbot, tmp_path) -> None:
    path = tmp_path / "song.wav"
    save_wav(AudioClip(np.zeros(22_050, dtype=np.float32), 22_050), path)
    window.open_file(path)
    qtbot.waitUntil(lambda: window.clip is not None, timeout=5000)
    assert window.clip.duration == pytest.approx(1.0)
    assert "song.wav" in window.info_label.text()
    assert window.open_action.isEnabled()


def test_theme_toggle(window) -> None:
    start = window.theme
    window.toggle_theme()
    assert window.theme != start
    assert window.theme in (Theme.DARK, Theme.LIGHT)


def test_transcription_shows_note_names(window, qtbot) -> None:
    from tests.test_transcription import sung_melody

    window.set_clip(AudioClip(sung_melody([60, 64, 67], 0.4), 22_050), "test")
    assert window.transcribe_action.isEnabled()
    window.start_transcription()
    assert window.is_busy
    qtbot.waitUntil(lambda: window.transcription is not None, timeout=20_000)
    assert not window.is_busy
    assert "C4 E4 G4" in window.result_view.toPlainText()
    assert "Tonart:" in window.result_view.toPlainText()


def test_notation_switch_updates_names(window) -> None:
    from src.transcription.models import Note, Transcription

    window.set_clip(AudioClip(np.zeros(100, dtype=np.float32), 44_100), "x")
    window._on_transcribed(Transcription(notes=[Note(70, 0, 0.5), Note(71, 0.5, 1)], key_tonic=0))
    assert "Ais4 H4" in window.result_view.toPlainText()
    window.language_box.setCurrentIndex(1)
    assert "A#4 B4" in window.result_view.toPlainText()
    window.accidentals_box.setCurrentIndex(2)
    assert "Bb4 B4" in window.result_view.toPlainText()
    assert window.export_button.isEnabled()


def test_export_text_file(window, monkeypatch, tmp_path) -> None:
    from PySide6.QtWidgets import QFileDialog

    from src.transcription.models import Note, Transcription

    window.set_clip(AudioClip(np.zeros(100, dtype=np.float32), 44_100), "lied.wav")
    window._on_transcribed(Transcription(notes=[Note(60, 0, 0.5)]))
    target = tmp_path / "out.txt"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(target), ""))
    window.export_text_file()
    assert "C4" in target.read_text(encoding="utf-8")
