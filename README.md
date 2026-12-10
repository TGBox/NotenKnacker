# NotenKnacker

A python based audio to note transcription app.

## Voraussetzungen

- Python 3.11+
- [uv](https://docs.astral.sh/uv/)
- Qt 6 (wird automatisch über uv installiert)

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
- Helles und dunkles Design (Strg+T), Vollbild (F11)

## Framework

Dieses Projekt verwendet **PySide6**.

## Projektstruktur

```
NotenKnacker/
├── src/
│   ├── __init__.py
│   ├── audio/          # Laden, Aufnahme, Wellenform-Berechnung
│   ├── transcription/  # Tonhöhe → Noten, Tonart, Tempo, Notennamen
│   ├── ui/             # Hauptfenster, Wellenform-Ansicht, Themes, Worker
│   ├── main.py
│   ├── build.py
│   └── tools.py
├── tests/
│   ├── test_audio.py
│   ├── test_load_thread.py
│   ├── test_main.py
│   ├── test_main_window.py
│   └── test_transcription.py
├── pyproject.toml
└── README.md
```