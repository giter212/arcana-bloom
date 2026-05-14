from __future__ import annotations

import ctypes
import traceback
from datetime import datetime

from .app_en import main as app_main
from .runtime import logs_root


def _show_error_dialog(message: str) -> None:
    try:
        ctypes.windll.user32.MessageBoxW(0, message, "Arcana Bloom English Error", 0x10)
    except Exception:
        pass


def safe_main() -> int:
    try:
        return app_main()
    except Exception:
        log_dir = logs_root()
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        log_file = log_dir / f"crash-en-{stamp}.log"
        log_file.write_text(traceback.format_exc(), encoding="utf-8")
        _show_error_dialog(f"Application failed to start. Full error log:\n{log_file}")
        return 1
