from __future__ import annotations

import sys

import keyboard
from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtWidgets import QApplication

from config import SmartWipeConfig, load_config
from overlay import WipeOverlay
from state import UnlockReason, WipeStateMachine
from tray import WipeTray


class HotkeyBridge(QObject):
    """Passes hotkey presses from the keyboard thread to Qt's main thread."""

    start_requested = Signal()
    emergency_unlock_requested = Signal()


def add_hotkey(combo: str, fallback: str, callback) -> None:
    try:
        keyboard.add_hotkey(combo, callback)
    except ValueError:
        print(f"Invalid hotkey {combo!r}, using {fallback!r}")
        keyboard.add_hotkey(fallback, callback)


def main() -> int:
    cfg = load_config()
    defaults = SmartWipeConfig()

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    state = WipeStateMachine()
    bridge = HotkeyBridge()
    overlay: WipeOverlay | None = None

    def handle_unlocked() -> None:
        nonlocal overlay
        if overlay is None:
            return
        state.finish_unlock(UnlockReason.HOLD_ESC)  # also used for timeouts
        overlay.deleteLater()  # delete only after its signal has finished
        overlay = None

    def start_wipe() -> None:
        nonlocal overlay
        if state.is_locked:
            return

        window = WipeOverlay(hold_ms=cfg.hold_ms, timeout_sec=cfg.timeout_sec)
        window.setStyleSheet(f"background-color: {cfg.overlay_color};")
        window.hint_label.setText(
            "Clean your screen safely. "
            f"Hold ESC for {cfg.hold_ms / 1000:g} seconds to unlock."
        )
        window.unlocked.connect(handle_unlocked)

        state.start_wipe()
        overlay = window
        window.show_on_active_screen()

    def emergency_unlock() -> None:
        if overlay is not None:
            overlay._unlock()  # same cleanup path as a normal unlock

    queued = Qt.ConnectionType.QueuedConnection
    bridge.start_requested.connect(start_wipe, queued)
    bridge.emergency_unlock_requested.connect(emergency_unlock, queued)

    tray = WipeTray(on_start_wipe=start_wipe, on_quit=app.quit)
    tray.start()

    add_hotkey(cfg.start_hotkey, defaults.start_hotkey,
               bridge.start_requested.emit)
    add_hotkey(cfg.emergency_hotkey, defaults.emergency_hotkey,
               bridge.emergency_unlock_requested.emit)

    try:
        return app.exec()
    finally:
        keyboard.unhook_all_hotkeys()
        tray.stop()


if __name__ == "__main__":
    sys.exit(main())