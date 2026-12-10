"""Render MusicXML to PDF with the free MuseScore notation program."""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from src.export.musicxml import write_musicxml
from src.transcription.models import Transcription
from src.transcription.naming import Notation

MUSESCORE_DOWNLOAD_URL = "https://musescore.org/de/download"
EXECUTABLE_NAMES = ("MuseScore4", "mscore4portable", "mscore", "musescore", "MuseScore3", "mscore3")
RENDER_TIMEOUT_SECONDS = 120


class PdfExportError(Exception):
    """Raised when the PDF cannot be produced."""


def _windows_candidates() -> list[Path]:
    roots = [os.environ.get(name) for name in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")]
    candidates = []
    for root in filter(None, roots):
        for folder in ("MuseScore 4", "MuseScore 3", "Programs/MuseScore 4"):
            for exe in ("MuseScore4.exe", "MuseScore3.exe"):
                candidates.append(Path(root) / folder / "bin" / exe)
    return candidates


def find_musescore(configured: str | None = None) -> Path | None:
    """Locate the MuseScore executable: configured path, PATH, then usual install folders."""
    if configured and Path(configured).is_file():
        return Path(configured)
    for name in EXECUTABLE_NAMES:
        found = shutil.which(name)
        if found:
            return Path(found)
    mac_app = Path("/Applications/MuseScore 4.app/Contents/MacOS/mscore")
    for candidate in [*_windows_candidates(), mac_app]:
        if candidate.is_file():
            return candidate
    return None


def export_pdf(
    result: Transcription,
    notation: Notation,
    path: Path,
    title: str = "",
    musescore: Path | None = None,
) -> Path:
    executable = musescore or find_musescore()
    if executable is None:
        raise PdfExportError("MuseScore wurde nicht gefunden.")
    with tempfile.TemporaryDirectory() as tmp:
        xml_path = write_musicxml(result, notation, Path(tmp) / "score.musicxml", title)
        try:
            completed = subprocess.run(
                [str(executable), "-o", str(path), str(xml_path)],
                capture_output=True,
                text=True,
                timeout=RENDER_TIMEOUT_SECONDS,
                check=False,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            raise PdfExportError(f"MuseScore konnte nicht gestartet werden: {error}") from error
    if completed.returncode != 0 or not path.is_file():
        detail = (completed.stderr or completed.stdout).strip()[-500:]
        raise PdfExportError(
            f"MuseScore meldet einen Fehler (Code {completed.returncode}).\n{detail}"
        )
    return path
