from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tarot_app.assets import build_app_icon


def main() -> int:
    output = ROOT / "branding" / "arcana_bloom.ico"
    build_app_icon(output)
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
