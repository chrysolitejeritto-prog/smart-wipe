from __future__ import annotations

from typing import Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QMenu, QSystemTrayIcon


def _make_icon(color: str = "#38BDF8") -> QIcon:
    pixmap = QPixmap(64, 64)
    pixmap.fill(QColor("#0B0F14"))
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor(color), 5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawRoundedRect(6, 6, 52, 52, 14, 14)
    painter.drawLine(18, 42, 46, 20)
    painter.end()
    return QIcon(pixmap)


class WipeTray:
    """System-tray icon. Create it after QApplication."""

    def __init__(
        self,
        *,
        on_start_wipe: Callable[[], None],
        on_quit: Callable[[], None],
    ) -> None:
        self._on_start_wipe = on_start_wipe
        self._menu = QMenu()
        self._menu.addAction("Start Wipe Mode").triggered.connect(on_start_wipe)
        self._menu.addSeparator()
        self._menu.addAction("Quit").triggered.connect(on_quit)

        self._icon = QSystemTrayIcon(_make_icon())
        self._icon.setToolTip("Smart Wipe")
        self._icon.setContextMenu(self._menu)
        self._icon.activated.connect(self._on_activated)

    def start(self) -> None:
        self._icon.show()

    def stop(self) -> None:
        self._icon.hide()

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self._on_start_wipe()