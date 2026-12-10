from pathlib import Path

import pytest
from music21 import converter

from src.export import pdf
from src.export.chords import suggest_chords
from src.export.musicxml import write_musicxml
from src.export.quantize import GridNote, bar_count, quantize
from src.export.text import export_text
from src.transcription.models import Note, Transcription
from src.transcription.naming import Language, Notation

BEAT = 0.5  # seconds per beat at 120 BPM


def melody(midis: list[int], beats: float = 1.0, key_tonic: int = 0) -> Transcription:
    notes = [
        Note(m, 1.0 + i * beats * BEAT, 1.0 + (i + 1) * beats * BEAT) for i, m in enumerate(midis)
    ]
    return Transcription(notes=notes, tempo_bpm=120, key_tonic=key_tonic, key_is_major=True)


def test_quantize_quarter_notes() -> None:
    grid = quantize(melody([60, 62, 64]))
    assert grid == [GridNote(60, 0, 2), GridNote(62, 2, 2), GridNote(64, 4, 2)]


def test_quantize_fills_short_gaps_and_keeps_rests() -> None:
    result = Transcription(
        notes=[Note(60, 0.0, 0.4), Note(62, 0.5, 1.0), Note(64, 3.0, 3.5)], tempo_bpm=120
    )
    grid = quantize(result)
    assert grid[0] == GridNote(60, 0, 2)  # 0.4 s stretched to the next note
    assert grid[2].start == 12  # a 2 s pause stays a rest
    assert bar_count(grid) == 2


def test_chords_for_c_major_melody() -> None:
    # bar 1: C E G C (C major), bar 2: G H D G (G major)
    grid = quantize(melody([60, 64, 67, 72, 67, 71, 74, 67]))
    chords = suggest_chords(grid, key_tonic=0, key_is_major=True)
    assert [(c.root, c.is_minor) for c in chords] == [(0, False), (7, False)]


def test_text_export_german_and_english() -> None:
    result = melody([67, 71, 74, 67, 66, 69, 74, 66], key_tonic=7)  # G major
    german = export_text(result, Notation(), "Test")
    assert "Tonart: G-Dur" in german
    assert "H4" in german and "Fis4" in german
    assert "| G " in german
    english = export_text(result, Notation(Language.ENGLISH))
    assert "G major" in english and "F#4" in english and "B4" in english
    assert "Takt   1:" in english


def test_musicxml_roundtrip(tmp_path: Path) -> None:
    path = write_musicxml(melody([60, 62, 64, 65, 67, 67]), Notation(), tmp_path / "a.musicxml")
    score = converter.parse(path)
    pitches = [n.pitch.midi for n in score.recurse().notes if n.isNote]
    assert pitches == [60, 62, 64, 65, 67, 67]
    assert len(list(score.recurse().getElementsByClass("ChordSymbol"))) == 2
    assert len(list(score.recurse().getElementsByClass("Voice"))) == 0


def test_musicxml_uses_flats_in_flat_key(tmp_path: Path) -> None:
    path = write_musicxml(
        melody([65, 70, 63, 65], key_tonic=5), Notation(), tmp_path / "f.musicxml"
    )
    names = [n.pitch.name for n in converter.parse(path).recurse().notes if n.isNote]
    assert names == ["F", "B-", "E-", "F"]


def test_pdf_reports_missing_musescore(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(pdf, "find_musescore", lambda configured=None: None)
    with pytest.raises(pdf.PdfExportError):
        pdf.export_pdf(melody([60]), Notation(), tmp_path / "a.pdf")


def test_pdf_calls_musescore(monkeypatch, tmp_path: Path) -> None:
    calls = []

    def fake_run(args, **kwargs):
        calls.append(args)
        Path(args[2]).write_bytes(b"%PDF-1.4")
        return pdf.subprocess.CompletedProcess(args, 0, "", "")

    monkeypatch.setattr(pdf.subprocess, "run", fake_run)
    out = pdf.export_pdf(melody([60, 62]), Notation(), tmp_path / "a.pdf", musescore=Path("ms"))
    assert out.read_bytes().startswith(b"%PDF")
    assert calls[0][0] == "ms" and calls[0][1] == "-o"
    assert calls[0][3].endswith(".musicxml")


def test_find_musescore_prefers_configured_path(tmp_path: Path) -> None:
    exe = tmp_path / "MuseScore4.exe"
    exe.write_text("")
    assert pdf.find_musescore(str(exe)) == exe
