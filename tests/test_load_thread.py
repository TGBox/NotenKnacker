import threading
from pathlib import Path

import numpy as np
from PySide6.QtCore import QSettings

from src.audio.clip import AudioClip
from src.audio.loader import save_wav
from src.ui.main_window import MainWindow


def test_loaded_clip_is_handled_on_ui_thread(qtbot, qapp, tmp_path: Path) -> None:
    """Regression: the load result must be processed on the UI thread, not the worker."""
    qapp.setOrganizationName("NotenKnackerTest")
    qapp.setApplicationName("NotenKnackerTest")
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path))
    window = MainWindow()
    qtbot.addWidget(window)
    threads: list[bool] = []
    original = window.set_clip

    def spy(clip: AudioClip, source: str) -> None:
        threads.append(threading.current_thread() is threading.main_thread())
        original(clip, source)

    window.set_clip = spy
    path = tmp_path / "song.wav"
    save_wav(AudioClip(np.zeros(4410, dtype=np.float32), 44_100), path)
    window.open_file(path)
    qtbot.waitUntil(lambda: window.clip is not None, timeout=5000)
    assert threads == [True]
    assert not window.is_busy
