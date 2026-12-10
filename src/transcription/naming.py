"""German note and key names (H instead of B, Cis/Es style accidentals)."""

SHARP_NAMES = ("C", "Cis", "D", "Dis", "E", "F", "Fis", "G", "Gis", "A", "B", "H")
FLAT_NAMES = ("C", "Des", "D", "Es", "E", "F", "Ges", "G", "As", "A", "B", "H")

# Major-key tonics (pitch classes) whose signature uses flats: F, B, Es, As, Des, Ges.
FLAT_MAJOR_TONICS = {5, 10, 3, 8, 1, 6}


def key_uses_flats(tonic: int, is_major: bool) -> bool:
    relative_major = tonic if is_major else (tonic + 3) % 12
    return relative_major in FLAT_MAJOR_TONICS


def note_name(midi: int, use_flats: bool = False) -> str:
    """German note name with octave in scientific notation, e.g. 60 -> 'C4', 70 -> 'B4'."""
    names = FLAT_NAMES if use_flats else SHARP_NAMES
    return f"{names[midi % 12]}{midi // 12 - 1}"


def key_name(tonic: int, is_major: bool) -> str:
    """German key name, e.g. 'D-Dur' or 'fis-Moll'."""
    name = (FLAT_NAMES if key_uses_flats(tonic, is_major) else SHARP_NAMES)[tonic % 12]
    return f"{name}-Dur" if is_major else f"{name.lower()}-Moll"
