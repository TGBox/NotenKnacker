# NotenKnacker

A python based audio to note transcription app.

## Voraussetzungen

- Python 3.11+
- [uv](https://docs.astral.sh/uv/)
- Qt 6 (wird automatisch über uv installiert)

## PDF-Export

Für das PDF-Notenblatt wird das kostenlose [MuseScore 4](https://musescore.org/de/download) benötigt. NotenKnacker findet es automatisch im Standard-Installationsordner oder fragt beim ersten PDF-Export nach dem Pfad.

## Setup & Ausführung

```bash
uv sync

# GUI starten
uv run main
# oder:
uv run NotenKnacker

# Tests ausführen
uv run test

# Standalone-Exe mit PyInstaller bauen
uv run build
```

## Funktionen

- Audiodateien öffnen (WAV, MP3, FLAC, OGG, AIFF) per Menü oder Drag & Drop
- Mikrofonaufnahme mit Live-Wellenform, Aufnahme als WAV speichern
- Noten erkennen (Strg+E): einstimmiger Gesang wird zu Noten, mit geschätzter Tonart und Tempo, deutsche Notennamen (H statt B)
- Notation umschaltbar: Deutsch (H, Fis, B) oder Englisch (B, F#, Bb), Vorzeichen nach Tonart, immer ♯ oder immer ♭
- Export: Notenblatt als PDF, Text mit Notennamen und Akkordvorschlägen pro Takt, MusicXML
- Helles und dunkles Design (Strg+T), Vollbild (F11)

## Framework

Dieses Projekt verwendet **PySide6**.

## Projektstruktur

```
NotenKnacker/
├── src/
│   ├── __init__.py
│   ├── audio/          # Laden, Aufnahme, Wellenform-Berechnung
│   ├── export/         # Text, MusicXML, PDF, Akkorde, Quantisierung
│   ├── transcription/  # Tonhöhe → Noten, Tonart, Tempo, Notennamen
│   ├── ui/             # Hauptfenster, Wellenform-Ansicht, Themes, Worker
│   ├── main.py
│   ├── build.py
│   └── tools.py
├── tests/
│   ├── test_audio.py
│   ├── test_export.py
│   ├── test_load_thread.py
│   ├── test_main.py
│   ├── test_main_window.py
│   └── test_transcription.py
├── pyproject.toml
└── README.md
```