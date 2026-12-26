from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class SmartWipeConfig:
    start_hotkey: str = "ctrl+alt+w"
    emergency_hotkey: str = "ctrl+alt+shift+u"
    hold_ms: int = 2000
    timeout_sec: int = 90
    overlay_color: str = "#0B0F14"


def get_config_path() -> Path:
    appdata = os.getenv("APPDATA")
    base_dir = Path(appdata) if appdata else Path.home()
    return base_dir / "SmartWipe" / "config.json"


def _clamp_int(value: object, default: int, minimum: int, maximum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    return max(minimum, min(maximum, value))


def _valid_str(value: object, default: str) -> str:
    if isinstance(value, str) and value.strip():
        return value.strip()
    return default


def _valid_color(value: object, default: str) -> str:
    text = _valid_str(value, default)
    return text if re.fullmatch(r"#[0-9a-fA-F]{6}", text) else default


def load_config(path: Path | None = None) -> SmartWipeConfig:
    cfg_path = path or get_config_path()
    defaults = SmartWipeConfig()

    try:
        # utf-8-sig also accepts files saved with a BOM
        raw = json.loads(cfg_path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        try:
            save_config(defaults, cfg_path)
        except OSError:
            pass  # run on defaults if the folder isn't writable
        return defaults
    except (OSError, ValueError):
        return defaults

    if not isinstance(raw, dict):
        return defaults

    return SmartWipeConfig(
        start_hotkey=_valid_str(raw.get("start_hotkey"), defaults.start_hotkey),
        emergency_hotkey=_valid_str(
            raw.get("emergency_hotkey"), defaults.emergency_hotkey
        ),
        hold_ms=_clamp_int(raw.get("hold_ms"), defaults.hold_ms, 500, 10000),
        timeout_sec=_clamp_int(raw.get("timeout_sec"), defaults.timeout_sec, 10, 600),
        overlay_color=_valid_color(raw.get("overlay_color"), defaults.overlay_color),
    )


def save_config(config: SmartWipeConfig, path: Path | None = None) -> Path:
    cfg_path = path or get_config_path()
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    # write to a temp file first so a crash can't leave a half-written config
    tmp_path = cfg_path.with_suffix(".tmp")
    tmp_path.write_text(json.dumps(asdict(config), indent=2), encoding="utf-8")
    os.replace(tmp_path, cfg_path)
    return cfg_path