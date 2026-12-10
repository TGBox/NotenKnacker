"""Snap detected notes to a rhythmic grid (4/4 time, eighth notes)."""

from dataclasses import dataclass

from src.transcription.models import Transcription

STEPS_PER_BEAT = 2  # eighth-note grid keeps sung rhythms readable
MAX_FILLED_GAP = 2  # gaps up to a quarter note are joined to the previous note
BEATS_PER_BAR = 4


@dataclass(frozen=True)
class GridNote:
    """A note on the grid; start and length are counted in grid steps."""

    midi: int
    start: int
    length: int

    @property
    def end(self) -> int:
        return self.start + self.length


def quantize(result: Transcription) -> list[GridNote]:
    """Place notes on the grid, starting at the first note; short gaps become legato."""
    if not result.notes:
        return []
    step = 60.0 / result.tempo_bpm / STEPS_PER_BEAT
    origin = result.notes[0].start
    grid: list[GridNote] = []
    for note in result.notes:
        start = round((note.start - origin) / step)
        end = max(start + 1, round((note.end - origin) / step))
        if grid and start < grid[-1].end:
            # Two notes landed on the same step: shorten the earlier one.
            previous = grid[-1]
            if start <= previous.start:
                start = previous.start + 1
                end = max(end, start + 1)
            grid[-1] = GridNote(previous.midi, previous.start, start - previous.start)
        if grid and 0 < start - grid[-1].end <= MAX_FILLED_GAP:
            previous = grid[-1]
            grid[-1] = GridNote(previous.midi, previous.start, start - previous.start)
        grid.append(GridNote(note.midi, start, end - start))
    return grid


def bar_count(grid: list[GridNote]) -> int:
    steps_per_bar = STEPS_PER_BEAT * BEATS_PER_BAR
    return -(-grid[-1].end // steps_per_bar) if grid else 0
