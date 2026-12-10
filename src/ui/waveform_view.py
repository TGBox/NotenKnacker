"""Widget that draws an audio clip's waveform."""

import numpy as np
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QSizePolicy, QWidget

from src.audio.waveform import compute_envelope


class WaveformView(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._samples = np.zeros(0, dtype=np.float32)
        self._background = QColor("#2b2d31")
        self._wave = QColor("#5aa9ff")
        self.setMinimumHeight(160)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_samples(self, samples: np.ndarray) -> None:
        self._samples = samples
        self.update()

    def set_colors(self, background: str, wave: str) -> None:
        self._background = QColor(background)
        self._wave = QColor(wave)
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), self._background)
        width, height = self.width(), self.height()
        middle = height / 2
        painter.setPen(QPen(self._wave.darker(160), 1))
        painter.drawLine(0, int(middle), width, int(middle))

        mins, maxs = compute_envelope(self._samples, width)
        if len(mins) == 0:
            return
        scale = middle * 0.95
        xs = np.linspace(0, width, len(mins))
        top = [QPointF(x, middle - hi * scale) for x, hi in zip(xs, maxs, strict=True)]
        bottom = [QPointF(x, middle - lo * scale) for x, lo in zip(xs, mins, strict=True)]
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self._wave)
        painter.drawPolygon(QPolygonF(top + bottom[::-1]))
