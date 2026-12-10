"""Main application window."""

from pathlib import Path

from PySide6.QtCore import QSettings, QThread, QTimer, QUrl, Slot
from PySide6.QtGui import (
    QAction,
    QCloseEvent,
    QDesktopServices,
    QDragEnterEvent,
    QDropEvent,
    QKeySequence,
)
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from src.audio.clip import AudioClip
from src.audio.loader import SUPPORTED_EXTENSIONS, save_wav
from src.audio.recorder import Recorder, RecorderError
from src.export.musicxml import write_musicxml
from src.export.pdf import MUSESCORE_DOWNLOAD_URL, find_musescore
from src.export.text import export_text
from src.transcription.formatting import note_names, summary_line
from src.transcription.models import Transcription
from src.transcription.naming import Accidentals, Language, Notation
from src.ui.theme import Theme, stylesheet, waveform_colors
from src.ui.waveform_view import WaveformView
from src.ui.workers import LoadAudioWorker, PdfExportWorker, TranscribeWorker

Worker = LoadAudioWorker | TranscribeWorker | PdfExportWorker

LIVE_REFRESH_MS = 100


def format_duration(seconds: float) -> str:
    minutes, secs = divmod(seconds, 60)
    return f"{int(minutes)}:{secs:04.1f}"


class MainWindow(QMainWindow):
    def __init__(self, recorder: Recorder | None = None) -> None:
        super().__init__()
        self.setWindowTitle("NotenKnacker")
        self.setAcceptDrops(True)
        self.settings = QSettings()
        self.recorder = recorder or Recorder()
        self.clip: AudioClip | None = None
        self.transcription: Transcription | None = None
        self._worker_thread: QThread | None = None
        self._worker: Worker | None = None
        self.source_name = ""

        self.waveform = WaveformView()
        self.info_label = QLabel("Öffne eine Audiodatei oder starte eine Aufnahme.")
        self.info_label.setObjectName("infoLabel")
        central = QWidget()
        layout = QVBoxLayout(central)
        layout.addWidget(self.waveform)
        info_row = QHBoxLayout()
        info_row.addWidget(self.info_label, 1)
        info_row.addWidget(self._create_notation_boxes())
        layout.addLayout(info_row)
        self.result_view = QPlainTextEdit(readOnly=True)
        self.result_view.setObjectName("resultView")
        self.result_view.setPlaceholderText("Hier erscheinen die erkannten Noten.")
        self.result_view.setMaximumHeight(140)
        layout.addWidget(self.result_view)
        self.setCentralWidget(central)

        self._create_actions()
        self.live_timer = QTimer(self, interval=LIVE_REFRESH_MS)
        self.live_timer.timeout.connect(self._refresh_live_waveform)

        self.theme = Theme(self.settings.value("theme", Theme.DARK.value))
        self.apply_theme(self.theme)
        self._restore_geometry()
        self.statusBar().showMessage("Bereit")

    # --- setup -------------------------------------------------------------

    def _create_actions(self) -> None:
        toolbar = QToolBar("Werkzeuge", movable=False)
        self.addToolBar(toolbar)

        self.open_action = QAction("Datei öffnen …", self, shortcut=QKeySequence.StandardKey.Open)
        self.open_action.triggered.connect(self.choose_file)
        self.record_action = QAction("● Aufnahme", self, checkable=True, shortcut="Ctrl+R")
        self.record_action.toggled.connect(self.toggle_recording)
        self.save_action = QAction("Aufnahme speichern …", self, enabled=False)
        self.save_action.setShortcut(QKeySequence.StandardKey.Save)
        self.save_action.triggered.connect(self.save_recording)
        self.transcribe_action = QAction("♪ Noten erkennen", self, enabled=False)
        self.transcribe_action.setShortcut("Ctrl+E")
        self.transcribe_action.triggered.connect(self.start_transcription)
        self.theme_action = QAction("Hell/Dunkel", self, shortcut="Ctrl+T")
        self.theme_action.triggered.connect(self.toggle_theme)
        self.fullscreen_action = QAction("Vollbild", self, shortcut="F11")
        self.fullscreen_action.triggered.connect(self.toggle_fullscreen)

        for action in (self.open_action, self.record_action, self.save_action):
            toolbar.addAction(action)
        toolbar.addSeparator()
        toolbar.addAction(self.transcribe_action)
        toolbar.addWidget(self._create_export_button())
        toolbar.addSeparator()
        toolbar.addAction(self.theme_action)
        toolbar.addAction(self.fullscreen_action)

    def _create_export_button(self) -> QToolButton:
        self.export_text_action = QAction("Als Text (.txt) …", self)
        self.export_text_action.triggered.connect(self.export_text_file)
        self.export_xml_action = QAction("Als MusicXML (.musicxml) …", self)
        self.export_xml_action.triggered.connect(self.export_musicxml_file)
        self.export_pdf_action = QAction("Als Notenblatt (.pdf) …", self)
        self.export_pdf_action.triggered.connect(self.export_pdf_file)
        menu = QMenu(self)
        menu.addActions([self.export_pdf_action, self.export_text_action, self.export_xml_action])
        self.export_button = QToolButton(self)
        self.export_button.setText("⤓ Exportieren")
        self.export_button.setMenu(menu)
        self.export_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.export_button.setEnabled(False)
        return self.export_button

    def _create_notation_boxes(self) -> QWidget:
        box = QWidget()
        row = QHBoxLayout(box)
        row.setContentsMargins(0, 0, 0, 0)
        self.language_box = QComboBox()
        self.language_box.addItem("Deutsch (H, Fis, B)", Language.GERMAN.value)
        self.language_box.addItem("Englisch (B, F#, Bb)", Language.ENGLISH.value)
        self.accidentals_box = QComboBox()
        self.accidentals_box.addItem("Vorzeichen nach Tonart", Accidentals.AUTO.value)
        self.accidentals_box.addItem("Immer ♯ (Dis / D#)", Accidentals.SHARPS.value)
        self.accidentals_box.addItem("Immer ♭ (Es / Eb)", Accidentals.FLATS.value)
        for combo, setting in (
            (self.language_box, "language"),
            (self.accidentals_box, "accidentals"),
        ):
            index = combo.findData(self.settings.value(setting))
            combo.setCurrentIndex(max(index, 0))
            combo.currentIndexChanged.connect(self._on_notation_changed)
        row.addWidget(QLabel("Notation:"))
        row.addWidget(self.language_box)
        row.addWidget(self.accidentals_box)
        return box

    @property
    def notation(self) -> Notation:
        return Notation(
            Language(self.language_box.currentData()),
            Accidentals(self.accidentals_box.currentData()),
        )

    def _on_notation_changed(self) -> None:
        self.settings.setValue("language", self.language_box.currentData())
        self.settings.setValue("accidentals", self.accidentals_box.currentData())
        self._show_transcription()

    def _restore_geometry(self) -> None:
        geometry = self.settings.value("geometry")
        if geometry is None or not self.restoreGeometry(geometry):
            self.resize(900, 500)

    # --- theme & window mode ----------------------------------------------

    def apply_theme(self, theme: Theme) -> None:
        self.theme = theme
        self.setStyleSheet(stylesheet(theme))
        self.waveform.set_colors(*waveform_colors(theme))
        self.settings.setValue("theme", theme.value)

    def toggle_theme(self) -> None:
        self.apply_theme(Theme.LIGHT if self.theme == Theme.DARK else Theme.DARK)

    def toggle_fullscreen(self) -> None:
        self.showNormal() if self.isFullScreen() else self.showFullScreen()

    # --- clip handling ------------------------------------------------------

    def set_clip(self, clip: AudioClip, source: str) -> None:
        self.clip = clip
        self.source_name = source
        self.transcription = None
        self.export_button.setEnabled(False)
        self.result_view.clear()
        self.transcribe_action.setEnabled(not clip.is_empty)
        self.waveform.set_samples(clip.samples)
        self.info_label.setText(
            f"{source} · {format_duration(clip.duration)} · {clip.sample_rate} Hz"
        )

    def choose_file(self) -> None:
        patterns = " ".join(f"*{ext}" for ext in SUPPORTED_EXTENSIONS)
        start_dir = self.settings.value("last_dir", str(Path.home()))
        path, _ = QFileDialog.getOpenFileName(
            self, "Audiodatei öffnen", start_dir, f"Audiodateien ({patterns})"
        )
        if path:
            self.open_file(Path(path))

    def open_file(self, path: Path) -> None:
        if self.is_busy or self.recorder.is_recording:
            return
        self.settings.setValue("last_dir", str(path.parent))
        self.statusBar().showMessage(f"Lade {path.name} …")
        worker = LoadAudioWorker(path)
        worker.finished.connect(self._on_loaded)
        worker.failed.connect(self._on_load_failed)
        self._start_worker(worker)

    @Slot(object, str)
    def _on_loaded(self, clip: AudioClip, name: str) -> None:
        self._finish_worker()
        self.set_clip(clip, name)
        self.save_action.setEnabled(False)
        self.statusBar().showMessage(f"{name} geladen", 5000)

    @Slot(str)
    def _on_load_failed(self, message: str) -> None:
        self._finish_worker()
        self.statusBar().showMessage("Laden fehlgeschlagen")
        QMessageBox.warning(
            self, "Datei nicht lesbar", f"Die Datei konnte nicht geladen werden:\n{message}"
        )

    # --- transcription ------------------------------------------------------

    def start_transcription(self) -> None:
        if self.clip is None or self.clip.is_empty or self.is_busy:
            return
        self.result_view.setPlainText("Analysiere …")
        worker = TranscribeWorker(self.clip)
        worker.progress.connect(self._on_transcribe_progress)
        worker.finished.connect(self._on_transcribed)
        worker.failed.connect(self._on_transcribe_failed)
        self._start_worker(worker)

    @Slot(str)
    def _on_transcribe_progress(self, message: str) -> None:
        self.statusBar().showMessage(message)

    @Slot(object)
    def _on_transcribed(self, result: Transcription) -> None:
        self._finish_worker()
        self.transcription = result
        self.export_button.setEnabled(bool(result.notes))
        self._show_transcription()
        self.statusBar().showMessage("Noten erkannt", 5000)

    def _show_transcription(self) -> None:
        result = self.transcription
        if result is None:
            return
        if not result.notes:
            self.result_view.setPlainText("Keine Noten erkannt. Ist die Aufnahme laut genug?")
            return
        notation = self.notation
        self.result_view.setPlainText(
            f"{summary_line(result, notation)}\n\n{note_names(result, notation)}"
        )

    # --- export -------------------------------------------------------------

    def _ask_export_path(self, caption: str, suffix: str, file_filter: str) -> Path | None:
        stem = Path(self.source_name).stem or "noten"
        start = Path(self.settings.value("export_dir", str(Path.home()))) / f"{stem}{suffix}"
        path, _ = QFileDialog.getSaveFileName(self, caption, str(start), file_filter)
        if not path:
            return None
        target = Path(path).with_suffix(suffix)
        self.settings.setValue("export_dir", str(target.parent))
        return target

    def export_text_file(self) -> None:
        if self.transcription is None:
            return
        path = self._ask_export_path("Als Text speichern", ".txt", "Text (*.txt)")
        if path:
            text = export_text(self.transcription, self.notation, Path(self.source_name).stem)
            path.write_text(text, encoding="utf-8")
            self.statusBar().showMessage(f"Gespeichert: {path.name}", 5000)

    def export_musicxml_file(self) -> None:
        if self.transcription is None:
            return
        path = self._ask_export_path("Als MusicXML speichern", ".musicxml", "MusicXML (*.musicxml)")
        if path:
            write_musicxml(self.transcription, self.notation, path, Path(self.source_name).stem)
            self.statusBar().showMessage(f"Gespeichert: {path.name}", 5000)

    def export_pdf_file(self) -> None:
        if self.transcription is None or self.is_busy:
            return
        musescore = self._locate_musescore()
        if musescore is None:
            return
        path = self._ask_export_path("Als Notenblatt speichern", ".pdf", "PDF (*.pdf)")
        if path is None:
            return
        self.statusBar().showMessage("Erzeuge Notenblatt mit MuseScore …")
        worker = PdfExportWorker(
            self.transcription, self.notation, path, Path(self.source_name).stem, musescore
        )
        worker.finished.connect(self._on_pdf_exported)
        worker.failed.connect(self._on_pdf_failed)
        self._start_worker(worker)

    def _locate_musescore(self) -> Path | None:
        found = find_musescore(self.settings.value("musescore_path"))
        if found is not None:
            return found
        answer = QMessageBox.question(
            self,
            "MuseScore nicht gefunden",
            "Für das PDF-Notenblatt wird das kostenlose Programm MuseScore benötigt.\n\n"
            "Ja: MuseScore-Programmdatei selbst auswählen\n"
            "Nein: Download-Seite öffnen",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No
            | QMessageBox.StandardButton.Cancel,
        )
        if answer == QMessageBox.StandardButton.No:
            QDesktopServices.openUrl(QUrl(MUSESCORE_DOWNLOAD_URL))
        elif answer == QMessageBox.StandardButton.Yes:
            path, _ = QFileDialog.getOpenFileName(self, "MuseScore auswählen", "", "Programme (*)")
            if path:
                self.settings.setValue("musescore_path", path)
                return Path(path)
        return None

    @Slot(object)
    def _on_pdf_exported(self, path: Path) -> None:
        self._finish_worker()
        self.statusBar().showMessage(f"Notenblatt gespeichert: {path.name}", 5000)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    @Slot(str)
    def _on_pdf_failed(self, message: str) -> None:
        self._finish_worker()
        self.statusBar().showMessage("PDF-Export fehlgeschlagen")
        QMessageBox.warning(self, "PDF-Export fehlgeschlagen", message)

    @Slot(str)
    def _on_transcribe_failed(self, message: str) -> None:
        self._finish_worker()
        self.result_view.clear()
        self.statusBar().showMessage("Erkennung fehlgeschlagen")
        QMessageBox.warning(self, "Erkennung fehlgeschlagen", message)

    # --- background work ----------------------------------------------------

    @property
    def is_busy(self) -> bool:
        return self._worker_thread is not None

    def _start_worker(self, worker: Worker) -> None:
        """Run worker.run() on a fresh QThread.

        Connect the worker's signals to bound methods of this window (not lambdas)
        before calling this, so Qt queues them onto the UI thread.
        """
        self._set_busy_actions(True)
        self._worker_thread = QThread(self)
        self._worker = worker
        worker.moveToThread(self._worker_thread)
        self._worker_thread.started.connect(worker.run)
        self._worker_thread.start()

    def _finish_worker(self) -> None:
        if self._worker_thread is not None:
            self._worker_thread.quit()
            self._worker_thread.wait()
            self._worker_thread.deleteLater()
        if self._worker is not None:
            self._worker.deleteLater()
        self._worker_thread = None
        self._worker = None
        self._set_busy_actions(False)

    def _set_busy_actions(self, busy: bool) -> None:
        self.open_action.setEnabled(not busy)
        self.record_action.setEnabled(not busy)
        has_clip = self.clip is not None and not self.clip.is_empty
        self.transcribe_action.setEnabled(not busy and has_clip)
        has_notes = self.transcription is not None and bool(self.transcription.notes)
        self.export_button.setEnabled(not busy and has_notes)

    # --- recording ----------------------------------------------------------

    def toggle_recording(self, start: bool) -> None:
        if start:
            try:
                self.recorder.start()
            except RecorderError as error:
                self.record_action.setChecked(False)
                QMessageBox.warning(
                    self, "Mikrofon nicht verfügbar", f"Aufnahme nicht möglich:\n{error}"
                )
                return
            self.record_action.setText("■ Stopp")
            self.open_action.setEnabled(False)
            self.save_action.setEnabled(False)
            self.transcribe_action.setEnabled(False)
            self.live_timer.start()
            self.statusBar().showMessage("Aufnahme läuft …")
        elif self.recorder.is_recording:
            self.live_timer.stop()
            clip = self.recorder.stop()
            self.record_action.setText("● Aufnahme")
            self.open_action.setEnabled(True)
            self.set_clip(clip, "Mikrofonaufnahme")
            self.save_action.setEnabled(not clip.is_empty)
            self.statusBar().showMessage("Aufnahme beendet", 5000)

    def _refresh_live_waveform(self) -> None:
        clip = self.recorder.current_clip()
        self.waveform.set_samples(clip.samples)
        self.info_label.setText(f"Aufnahme · {format_duration(clip.duration)}")

    def save_recording(self) -> None:
        if self.clip is None or self.clip.is_empty:
            return
        start = str(Path(self.settings.value("last_dir", str(Path.home()))) / "aufnahme.wav")
        path, _ = QFileDialog.getSaveFileName(self, "Aufnahme speichern", start, "WAV (*.wav)")
        if path:
            target = Path(path).with_suffix(".wav")
            save_wav(self.clip, target)
            self.statusBar().showMessage(f"Gespeichert: {target.name}", 5000)

    # --- drag & drop and shutdown ------------------------------------------

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        urls = event.mimeData().urls()
        if urls and Path(urls[0].toLocalFile()).suffix.lower() in SUPPORTED_EXTENSIONS:
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:
        self.open_file(Path(event.mimeData().urls()[0].toLocalFile()))

    def closeEvent(self, event: QCloseEvent) -> None:
        if self.recorder.is_recording:
            self.live_timer.stop()
            self.recorder.stop()
        self._finish_worker()
        self.settings.setValue("geometry", self.saveGeometry())
        super().closeEvent(event)
