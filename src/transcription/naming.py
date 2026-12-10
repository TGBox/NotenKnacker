"""Note, key and chord names in German or English notation.

German: H for B natural, B for B flat, Cis/Des style accidentals.
English: B / Bb, C#/Db style accidentals.
"""

from dataclasses import dataclass
from enum import StrEnum


class Language(StrEnum):
    GERMAN = "de"
    ENGLISH = "en"


class Accidentals(StrEnum):
    AUTO = "auto"  # follow the key signature
    SHARPS = "sharps"
    FLATS = "flats"


NAMES: dict[tuple[Language, bool], tuple[str, ...]] = {
    (Language.GERMAN, False): (
        "C",
        "Cis",
        "D",
        "Dis",
        "E",
        "F",
        "Fis",
        "G",
        "Gis",
        "A",
        "Ais",
        "H",
    ),
    (Language.GERMAN, True): ("C", "Des", "D", "Es", "E", "F", "Ges", "G", "As", "A", "B", "H"),
    (Language.ENGLISH, False): ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"),
    (Language.ENGLISH, True): ("C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"),
}

# Major-key tonics (pitch classes) whose signature uses flats: F, Bb, Eb, Ab, Db, Gb.
FLAT_MAJOR_TONICS = {5, 10, 3, 8, 1, 6}


def key_uses_flats(tonic: int, is_major: bool) -> bool:
    relative_major = tonic if is_major else (tonic + 3) % 12
    return relative_major in FLAT_MAJOR_TONICS


@dataclass(frozen=True)
class Notation:
    language: Language = Language.GERMAN
    accidentals: Accidentals = Accidentals.AUTO

    def uses_flats(self, key_tonic: int, key_is_major: bool) -> bool:
        if self.accidentals == Accidentals.AUTO:
            return key_uses_flats(key_tonic, key_is_major)
        return self.accidentals == Accidentals.FLATS

    def pitch_class_name(self, pitch_class: int, flats: bool) -> str:
        return NAMES[(self.language, flats)][pitch_class % 12]


def note_name(midi: int, use_flats: bool = False, notation: Notation | None = None) -> str:
    """Note name with octave in scientific notation, e.g. 60 -> 'C4'."""
    notation = notation or Notation()
    return f"{notation.pitch_class_name(midi, use_flats)}{midi // 12 - 1}"


def key_name(tonic: int, is_major: bool, notation: Notation | None = None) -> str:
    """'D-Dur' / 'fis-Moll' in German, 'D major' / 'F# minor' in English."""
    notation = notation or Notation()
    name = notation.pitch_class_name(tonic, notation.uses_flats(tonic, is_major))
    if notation.language == Language.ENGLISH:
        return f"{name} {'major' if is_major else 'minor'}"
    return f"{name}-Dur" if is_major else f"{name.lower()}-Moll"


def chord_name(root: int, is_minor: bool, use_flats: bool, notation: Notation | None = None) -> str:
    """Chord symbol such as 'Hm' (German) or 'Bm' (English)."""
    notation = notation or Notation()
    return notation.pitch_class_name(root, use_flats) + ("m" if is_minor else "")
