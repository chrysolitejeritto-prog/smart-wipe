import sys
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QProgressBar,
    QVBoxLayout,
    QWidget,
)


class WipeOverlay(QWidget):
    unlocked = Signal()

    def __init__(self, hold_ms: int = 2000, timeout_sec: int = 90):
        super().__init__()
        self.hold_ms = hold_ms
        self.timeout_sec = timeout_sec
        self.elapsed_ms = 0
        self.tick_ms = 50
        self._allow_close = False

        self.setWindowTitle("Smart Wipe")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet("background-color: #0B0F14;")

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.title_label = QLabel("SMART WIPE — TOUCH LOCKED")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setStyleSheet(
            "color: #E2E8F0; font-size: 26px; font-weight: 600;"
        )

        self.hint_label = QLabel(
            "Clean your screen safely. Hold ESC for 2 seconds to unlock."
        )
        self.hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hint_label.setStyleSheet(
            "color: #94A3B8; font-size: 15px; margin-top: 8px;"
        )

        self.progress = QProgressBar(self)
        self.progress.setRange(0, self.hold_ms)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        self.progress.setFixedSize(320, 10)
        self.progress.setStyleSheet(
            """
            QProgressBar {
                background-color: #1E293B;
                border-radius: 5px;
            }
            QProgressBar::chunk {
                background-color: #38BDF8;
                border-radius: 5px;
            }
            """
        )

        layout.addWidget(self.title_label)
        layout.addWidget(self.hint_label)
        layout.addSpacing(18)
        layout.addWidget(self.progress, alignment=Qt.AlignmentFlag.AlignCenter)

        self.hold_timer = QTimer(self)
        self.hold_timer.setInterval(self.tick_ms)
        self.hold_timer.timeout.connect(self._on_hold_tick)

        self.failsafe_timer = QTimer(self)
        self.failsafe_timer.setSingleShot(True)
        self.failsafe_timer.timeout.connect(self._unlock)

    def show_on_active_screen(self):
        screen = (
            QApplication.screenAt(self.cursor().pos())
            or QApplication.primaryScreen()
        )
        self.setGeometry(screen.geometry())
        self.showFullScreen()
        self.raise_()
        self.activateWindow()
        self.setFocus()

        self.failsafe_timer.stop()
        self.failsafe_timer.start(self.timeout_sec * 1000)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape and not event.isAutoRepeat():
            if not self.hold_timer.isActive():
                self.elapsed_ms = 0
                self.progress.setValue(0)
                self.hold_timer.start()
        event.accept()

    def keyReleaseEvent(self, event):
        if event.key() == Qt.Key.Key_Escape and not event.isAutoRepeat():
            self._cancel_hold()
        event.accept()

    def focusOutEvent(self, event):
        self._cancel_hold()
        super().focusOutEvent(event)

    def closeEvent(self, event):
        if self._allow_close:
            event.accept()
        else:
            event.ignore()

    def mousePressEvent(self, event):
        event.accept()

    def mouseMoveEvent(self, event):
        event.accept()

    def mouseReleaseEvent(self, event):
        event.accept()

    def _on_hold_tick(self):
        self.elapsed_ms += self.tick_ms
        self.progress.setValue(min(self.elapsed_ms, self.hold_ms))
        if self.elapsed_ms >= self.hold_ms:
            self._unlock()

    def _cancel_hold(self):
        self.hold_timer.stop()
        self.elapsed_ms = 0
        self.progress.setValue(0)

    def _unlock(self):
        self.hold_timer.stop()
        self.failsafe_timer.stop()
        self._allow_close = True
        self.unlocked.emit()
        self.close()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    overlay = WipeOverlay(hold_ms=2000, timeout_sec=90)
    overlay.unlocked.connect(app.quit)
    overlay.show_on_active_screen()
    sys.exit(app.exec())
