from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from threading import Lock
from typing import Callable


class WipeState(str, Enum):
    IDLE = "IDLE"
    WIPING = "WIPING"
    UNLOCK_PENDING = "UNLOCK_PENDING"


class UnlockReason(str, Enum):
    HOLD_ESC = "HOLD_ESC"
    TIMEOUT = "TIMEOUT"
    EMERGENCY_HOTKEY = "EMERGENCY_HOTKEY"
    FORCE_RESET = "FORCE_RESET"


@dataclass(frozen=True)
class StateSnapshot:
    state: WipeState
    last_unlock_reason: UnlockReason | None = None


StateListener = Callable[[StateSnapshot, StateSnapshot], None]


class WipeStateMachine:
    """Thread-safe, minimal state machine for Smart Wipe v1."""

    def __init__(self, on_change: StateListener | None = None) -> None:
        self._lock = Lock()
        self._state = WipeState.IDLE
        self._last_unlock_reason: UnlockReason | None = None
        self._on_change = on_change

    def snapshot(self) -> StateSnapshot:
        with self._lock:
            return StateSnapshot(self._state, self._last_unlock_reason)

    @property
    def is_locked(self) -> bool:
        with self._lock:
            return self._state in (WipeState.WIPING, WipeState.UNLOCK_PENDING)

    def start_wipe(self) -> StateSnapshot:
        return self._transition({WipeState.IDLE}, WipeState.WIPING)

    def begin_unlock(self) -> StateSnapshot:
        return self._transition({WipeState.WIPING}, WipeState.UNLOCK_PENDING)

    def cancel_unlock(self) -> StateSnapshot:
        return self._transition({WipeState.UNLOCK_PENDING}, WipeState.WIPING)

    def finish_unlock(self, reason: UnlockReason) -> StateSnapshot:
        return self._transition(
            {WipeState.WIPING, WipeState.UNLOCK_PENDING},
            WipeState.IDLE,
            unlock_reason=reason,
        )

    def force_idle(
        self, reason: UnlockReason = UnlockReason.FORCE_RESET
    ) -> StateSnapshot:
        with self._lock:
            previous = StateSnapshot(self._state, self._last_unlock_reason)
            self._state = WipeState.IDLE
            self._last_unlock_reason = reason
            current = StateSnapshot(self._state, self._last_unlock_reason)
        if self._on_change and previous != current:
            self._on_change(previous, current)
        return current

    def _transition(
        self,
        allowed_from: set[WipeState],
        target: WipeState,
        unlock_reason: UnlockReason | None = None,
    ) -> StateSnapshot:
        with self._lock:
            if self._state not in allowed_from:
                return StateSnapshot(self._state, self._last_unlock_reason)
            previous = StateSnapshot(self._state, self._last_unlock_reason)
            self._state = target
            if unlock_reason is not None:
                self._last_unlock_reason = unlock_reason
            current = StateSnapshot(self._state, self._last_unlock_reason)

        if self._on_change and previous != current:
            self._on_change(previous, current)
        return current
