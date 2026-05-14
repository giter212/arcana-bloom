from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QTimer

from tarot_app.app import build_window, create_app
from tarot_app.assets import ensure_assets
from tarot_app.cards import MAJOR_ARCANA, display_name
from tarot_app.runtime import bundle_root, display_root


def main() -> int:
    assets_dir = ensure_assets(bundle_root(), display_root())
    expected_files = {f"{index}.png" for index in range(22)}
    assert {path.name for path in assets_dir.glob("*.png")} >= expected_files, "Expected tarot card images 0.png to 21.png."
    assert len(MAJOR_ARCANA) == 22, "Expected 22 major arcana cards."
    assert all(display_name(card) for card in MAJOR_ARCANA), "Expected every card to have a display name."
    app = create_app()
    window = build_window(Path(__file__).resolve().parent)
    window.draw_three()
    window.show()
    app.processEvents()
    output = Path(__file__).resolve().parent / "preview.png"
    window.grab().save(str(output))
    QTimer.singleShot(0, app.quit)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
