from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .cards import MAJOR_ARCANA

ICON_SIZE = 256
FRAME = "#d3b06b"
INK = "#efe5cc"
EXPECTED_CARD_FILES = {f"{index}.png" for index in range(len(MAJOR_ARCANA))}


def _hex_to_rgb(color: str) -> tuple[int, int, int]:
    color = color.lstrip("#")
    return tuple(int(color[index:index + 2], 16) for index in (0, 2, 4))


def _interpolate(c1: tuple[int, int, int], c2: tuple[int, int, int], factor: float) -> tuple[int, int, int]:
    return tuple(int(a + (b - a) * factor) for a, b in zip(c1, c2))


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/georgiab.ttf" if bold else "C:/Windows/Fonts/georgia.ttf",
        "C:/Windows/Fonts/GARA.TTF",
        "C:/Windows/Fonts/timesbd.ttf" if bold else "C:/Windows/Fonts/times.ttf",
        "arial.ttf",
    ]
    for font_path in candidates:
        try:
            return ImageFont.truetype(font_path, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def _paint_background(card: Image.Image, accent: str) -> None:
    draw = ImageDraw.Draw(card)
    top = _hex_to_rgb("#111a24")
    bottom = _interpolate(_hex_to_rgb(accent), _hex_to_rgb("#111a24"), 0.65)
    width, height = card.size
    for y in range(height):
        blend = y / max(1, height - 1)
        color = _interpolate(top, bottom, blend)
        draw.line((0, y, width, y), fill=color)


def _paint_stars(draw: ImageDraw.ImageDraw, width: int, height: int, accent: str) -> None:
    accent_rgb = _hex_to_rgb(accent)
    for idx in range(18):
        x = 34 + (idx * 53) % (width - 68)
        y = 132 + (idx * 97) % (height - 190)
        radius = 2 + (idx % 3)
        alpha = 110 + (idx % 5) * 20
        fill = (*_interpolate(accent_rgb, _hex_to_rgb("#ffffff"), 0.45), alpha)
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=fill)


def _draw_halo(draw: ImageDraw.ImageDraw, cx: int, cy: int, accent_rgb: tuple[int, int, int]) -> None:
    ring = (*_interpolate(accent_rgb, _hex_to_rgb("#ffffff"), 0.2), 80)
    fill = (*accent_rgb, 20)
    for radius in (138, 104, 72):
        draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), outline=ring, width=2)
    draw.ellipse((cx - 58, cy - 58, cx + 58, cy + 58), fill=fill)


def _line(draw: ImageDraw.ImageDraw, points: list[tuple[float, float]], fill: tuple[int, int, int, int], width: int = 4) -> None:
    draw.line(points, fill=fill, width=width, joint="curve")


def _figure(draw: ImageDraw.ImageDraw, cx: int, cy: int, fill: tuple[int, int, int, int], *, scale: float = 1.0, upside_down: bool = False) -> None:
    head_r = 10 * scale
    body_top = cy - 6 * scale
    body_bottom = cy + 42 * scale
    if upside_down:
        head_y = cy + 52 * scale
        body_top, body_bottom = cy + 8 * scale, cy - 40 * scale
    else:
        head_y = cy - 26 * scale
    draw.ellipse((cx - head_r, head_y - head_r, cx + head_r, head_y + head_r), fill=fill)
    _line(draw, [(cx, body_top), (cx, body_bottom)], fill, max(2, int(4 * scale)))
    arm_y = cy + (8 if upside_down else 6) * scale
    _line(draw, [(cx - 18 * scale, arm_y), (cx, arm_y - 6 * scale), (cx + 18 * scale, arm_y)], fill, max(2, int(3 * scale)))
    if upside_down:
        _line(draw, [(cx, body_bottom), (cx - 16 * scale, body_bottom - 16 * scale)], fill, max(2, int(3 * scale)))
        _line(draw, [(cx, body_bottom), (cx + 16 * scale, body_bottom - 16 * scale)], fill, max(2, int(3 * scale)))
    else:
        _line(draw, [(cx, body_bottom), (cx - 16 * scale, body_bottom + 16 * scale)], fill, max(2, int(3 * scale)))
        _line(draw, [(cx, body_bottom), (cx + 16 * scale, body_bottom + 16 * scale)], fill, max(2, int(3 * scale)))


def _draw_symbol(base: Image.Image, symbol: str, accent: str, center_y: int = 320) -> None:
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    width, _ = base.size
    cx, cy = width // 2, center_y
    accent_rgb = _hex_to_rgb(accent)
    soft = (*_interpolate(accent_rgb, _hex_to_rgb("#ffffff"), 0.25), 255)
    fill_soft = (*_interpolate(accent_rgb, _hex_to_rgb("#ffffff"), 0.1), 52)
    _draw_halo(draw, cx, cy, accent_rgb)

    if symbol in {"moon", "crescent"}:
        for dx in (-78, 78):
            draw.rounded_rectangle((cx + dx - 18, cy - 118, cx + dx + 18, cy + 90), radius=12, outline=soft, width=3)
        draw.ellipse((cx - 70, cy - 36, cx + 26, cy + 60), outline=soft, width=5)
        draw.ellipse((cx - 50, cy - 30, cx + 46, cy + 66), fill=(0, 0, 0, 0), outline=None)
        draw.ellipse((cx - 12, cy + 92, cx + 12, cy + 116), fill=soft)
    else:
        points = []
        for idx in range(12):
            angle = math.radians(-90 + idx * 30)
            radius = 58 if idx % 2 == 0 else 24
            points.append((cx + math.cos(angle) * radius, cy + math.sin(angle) * radius))
        draw.polygon(points, fill=fill_soft, outline=soft, width=4)

    glow = overlay.filter(ImageFilter.GaussianBlur(radius=8))
    base.alpha_composite(glow)
    base.alpha_composite(overlay)


def _candidate_asset_dirs(bundle_dir: Path, writable_dir: Path) -> list[Path]:
    return [
        bundle_dir / "cards",
        writable_dir / "cards",
    ]


def ensure_assets(bundle_dir: Path, writable_dir: Path) -> Path:
    for candidate in _candidate_asset_dirs(bundle_dir, writable_dir):
        existing = {path.name for path in candidate.glob("*.png")} if candidate.exists() else set()
        if EXPECTED_CARD_FILES.issubset(existing):
            return candidate

    expected = ", ".join(sorted(EXPECTED_CARD_FILES))
    searched = "\n".join(str(path) for path in _candidate_asset_dirs(bundle_dir, writable_dir))
    raise FileNotFoundError(
        f"Tarot card images not found. Expected files: {expected}\nSearched:\n{searched}"
    )


def build_app_icon(output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGBA", (ICON_SIZE, ICON_SIZE), (0, 0, 0, 0))
    _paint_background(image, "#b8c7ff")
    draw = ImageDraw.Draw(image, "RGBA")
    draw.rounded_rectangle((10, 10, ICON_SIZE - 10, ICON_SIZE - 10), radius=46, outline=FRAME, width=6)
    draw.rounded_rectangle((24, 24, ICON_SIZE - 24, ICON_SIZE - 24), radius=36, outline=(239, 229, 204, 108), width=3)
    _paint_stars(draw, ICON_SIZE, ICON_SIZE, "#b8c7ff")
    _draw_symbol(image, "moon", "#d7deff", center_y=128)
    title_font = _load_font(28, bold=True)
    draw.text((ICON_SIZE / 2, 208), "ARCANA", font=title_font, fill=INK, anchor="mm")
    image.save(output_path, format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
    return output_path
