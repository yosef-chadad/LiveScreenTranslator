"""Generates high-DPI app icon (icon.ico/icon.png) and animated shortcut guide GIF (guide.gif) using PyQt6 + Pillow."""

from __future__ import annotations

import math
import os
from pathlib import Path
import sys

from PIL import Image
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (
    QColor,
    QConicalGradient,
    QFont,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PyQt6.QtWidgets import QApplication


ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


def _ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def _qimage_to_pil(img: QImage) -> Image.Image:
    rgba = img.convertToFormat(QImage.Format.Format_RGBA8888)
    ptr = rgba.constBits()
    ptr.setsize(rgba.sizeInBytes())
    return Image.frombytes("RGBA", (rgba.width(), rgba.height()), bytes(ptr)).copy()


def build_app_icon() -> None:
    size = 512
    img = QImage(size, size, QImage.Format.Format_RGBA8888)
    img.fill(Qt.GlobalColor.transparent)

    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

    # Outer soft ambient glow
    glow = QRadialGradient(QPointF(size / 2, size / 2), size * 0.49)
    glow.setColorAt(0.75, QColor(20, 216, 196, 55))
    glow.setColorAt(1.0, QColor(20, 216, 196, 0))
    p.setBrush(glow)
    p.setPen(Qt.PenStyle.NoPen)
    p.drawEllipse(QRectF(4, 4, size - 8, size - 8))

    # Main rounded dark slate circle/squircle badge
    body_rect = QRectF(32, 32, size - 64, size - 64)
    bg_grad = QLinearGradient(body_rect.topLeft(), body_rect.bottomRight())
    bg_grad.setColorAt(0.0, QColor("#152238"))
    bg_grad.setColorAt(1.0, QColor("#0B1322"))

    ring_grad = QLinearGradient(body_rect.topLeft(), body_rect.bottomRight())
    ring_grad.setColorAt(0.0, QColor("#14D8C4"))
    ring_grad.setColorAt(0.55, QColor("#3898FF"))
    ring_grad.setColorAt(1.0, QColor("#14D8C4"))

    p.setBrush(bg_grad)
    p.setPen(QPen(ring_grad, 22))
    p.drawRoundedRect(body_rect, 118, 118)

    # Inner subtle highlight
    inner_rect = body_rect.adjusted(14, 14, -14, -14)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor(255, 255, 255, 22), 3))
    p.drawRoundedRect(inner_rect, 104, 104)

    # Center Hebrew letter "ת"
    text_grad = QLinearGradient(QPointF(size * 0.35, size * 0.25), QPointF(size * 0.65, size * 0.75))
    text_grad.setColorAt(0.0, QColor("#6FF7E8"))
    text_grad.setColorAt(0.5, QColor("#2AE3D0"))
    text_grad.setColorAt(1.0, QColor("#4FA8FF"))

    font = QFont("Segoe UI", 230, QFont.Weight.Bold)
    p.setFont(font)
    p.setPen(QPen(text_grad, 1))
    p.drawText(QRectF(0, -14, size, size), Qt.AlignmentFlag.AlignCenter, "ת")

    p.end()

    pil_icon = _qimage_to_pil(img)
    pil_icon.resize((256, 256), Image.Resampling.LANCZOS).save(ASSETS_DIR / "icon.png")
    pil_icon.save(
        ASSETS_DIR / "icon.ico",
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )


def _draw_keycap(
    p: QPainter,
    rect: QRectF,
    label: str,
    sub_label: str = "",
    pressed: float = 0.0,
    accent: str | None = None,
    font_size: int = 12,
    bold: bool = False,
) -> None:
    depth = 6.0 * (1.0 - pressed)
    cap = rect.translated(0, pressed * 4.5)

    # Key shadow / base
    base_rect = rect.translated(0, 5.0)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(5, 10, 18, 220))
    p.drawRoundedRect(base_rect, 10, 10)

    if accent and pressed > 0.05:
        glow_col = QColor(accent)
        glow_col.setAlpha(int(105 * pressed))
        p.setBrush(glow_col)
        p.drawRoundedRect(cap.adjusted(-5, -5, 5, 5), 14, 14)

    # Key side/bevel
    if depth > 0.5:
        side_rect = cap.adjusted(0, 2, 0, depth)
        p.setBrush(QColor("#0F1A2C") if not accent else QColor(accent).darker(240))
        p.drawRoundedRect(side_rect, 10, 10)

    # Key top face
    if accent:
        c_hi = QColor(accent)
        c_lo = QColor(accent).darker(145)
        mix = 0.25 + 0.75 * pressed
        top_bg = QLinearGradient(cap.topLeft(), cap.bottomLeft())
        top_bg.setColorAt(0.0, QColor(
            int(26 + (c_hi.red() - 26) * mix * 0.48),
            int(38 + (c_hi.green() - 38) * mix * 0.48),
            int(58 + (c_hi.blue() - 58) * mix * 0.48),
        ))
        top_bg.setColorAt(1.0, QColor(
            int(18 + (c_lo.red() - 18) * mix * 0.42),
            int(28 + (c_lo.green() - 28) * mix * 0.42),
            int(44 + (c_lo.blue() - 44) * mix * 0.42),
        ))
        border_col = QColor(accent)
        border_col.setAlpha(int(120 + 135 * pressed))
        p.setBrush(top_bg)
        p.setPen(QPen(border_col, 2.0 if pressed > 0.2 else 1.4))
    else:
        top_bg = QLinearGradient(cap.topLeft(), cap.bottomLeft())
        top_bg.setColorAt(0.0, QColor("#1B283E"))
        top_bg.setColorAt(1.0, QColor("#131D2E"))
        p.setBrush(top_bg)
        p.setPen(QPen(QColor(255, 255, 255, 26), 1.2))

    p.drawRoundedRect(cap, 10, 10)

    # Text
    p.setPen(QColor("#F3FAFF") if accent else QColor("#7E90AC"))
    f = QFont("Segoe UI", font_size, QFont.Weight.Bold if bold else QFont.Weight.Medium)
    p.setFont(f)
    if sub_label:
        p.drawText(cap.adjusted(4, 5, -4, -14), Qt.AlignmentFlag.AlignCenter, label)
        sf = QFont("Segoe UI", 9, QFont.Weight.DemiBold)
        p.setFont(sf)
        sub_col = QColor(accent) if accent else QColor("#64748B")
        p.setPen(sub_col)
        p.drawText(cap.adjusted(4, 22, -4, -3), Qt.AlignmentFlag.AlignCenter, sub_label)
    else:
        p.drawText(cap, Qt.AlignmentFlag.AlignCenter, label)


def build_guide_gif() -> None:
    # Render at 2x scale for crisp anti-aliased typography, then downsample to 580x264
    w, h = 580, 264
    scale = 2
    total_frames = 84  # ~4.2 seconds at 20 fps

    pil_frames: list[Image.Image] = []
    preview_saved = False

    for i in range(total_frames):
        t = i / total_frames
        press_1 = 0.0
        if 0.12 <= t < 0.20:
            press_1 = _ease_out_cubic((t - 0.12) / 0.08)
        elif 0.20 <= t < 0.28:
            press_1 = 1.0 - _ease_out_cubic((t - 0.20) / 0.08)

        press_2 = 0.0
        if 0.56 <= t < 0.64:
            press_2 = _ease_out_cubic((t - 0.56) / 0.08)
        elif 0.64 <= t < 0.72:
            press_2 = 1.0 - _ease_out_cubic((t - 0.64) / 0.08)

        press = max(press_1, press_2)

        active_amount = 0.0
        if 0.19 <= t < 0.27:
            active_amount = _ease_out_cubic((t - 0.19) / 0.08)
        elif 0.27 <= t < 0.60:
            active_amount = 1.0
        elif 0.60 <= t < 0.68:
            active_amount = 1.0 - _ease_out_cubic((t - 0.60) / 0.08)

        img = QImage(w * scale, h * scale, QImage.Format.Format_RGBA8888)
        p = QPainter(img)
        p.scale(scale, scale)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        # Background slate canvas
        bg = QLinearGradient(0, 0, w, h)
        bg.setColorAt(0.0, QColor("#0E1726"))
        bg.setColorAt(1.0, QColor("#121E31"))
        p.fillRect(0, 0, w, h, bg)

        # Subtle dot grid
        p.setPen(QColor(56, 152, 255, 18))
        for gx in range(18, w, 24):
            for gy in range(18, h, 24):
                p.drawPoint(gx, gy)

        # ---------------- LEFT PANEL: Mini Screen Preview ----------------
        scr = QRectF(18, 20, 234, 224)
        p.setBrush(QColor("#0B1220"))
        p.setPen(QPen(QColor(255, 255, 255, 24), 1.3))
        p.drawRoundedRect(scr, 16, 16)

        if active_amount > 0.02:
            cgrad = QConicalGradient(scr.center(), (i * 11) % 360)
            cgrad.setColorAt(0.0, QColor(20, 216, 196, int(240 * active_amount)))
            cgrad.setColorAt(0.35, QColor(56, 152, 255, int(240 * active_amount)))
            cgrad.setColorAt(0.7, QColor(148, 163, 184, int(190 * active_amount)))
            cgrad.setColorAt(1.0, QColor(20, 216, 196, int(240 * active_amount)))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(cgrad, 3.2))
            p.drawRoundedRect(scr.adjusted(2, 2, -2, -2), 14, 14)

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#142034"))
        p.drawRoundedRect(QRectF(26, 28, 218, 26), 8, 8)

        badge_col = QColor("#14D8C4") if active_amount > 0.5 else QColor("#64748B")
        badge_bg = QColor(20, 216, 196, 36) if active_amount > 0.5 else QColor(148, 163, 184, 26)
        p.setBrush(badge_bg)
        p.setPen(QPen(badge_col, 1.0))
        p.drawRoundedRect(QRectF(34, 32, 92, 18), 9, 9)
        p.setPen(QColor("#7CF6E8") if active_amount > 0.5 else QColor("#94A3B8"))
        p.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        status_txt = "תרגום פעיל" if active_amount > 0.5 else "מצב המתנה"
        p.drawText(QRectF(34, 32, 92, 18), Qt.AlignmentFlag.AlignCenter, status_txt)

        for d_idx, d_col in enumerate(["#334155", "#334155", "#3898FF" if active_amount > 0.5 else "#334155"]):
            p.setBrush(QColor(d_col))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawEllipse(QPointF(228 - d_idx * 11, 41), 3.2, 3.2)

        rows = [
            ("Display Settings", "הגדרות תצוגה"),
            ("Network & Internet", "רשת ואינטרנט"),
            ("Privacy & Security", "פרטיות ואבטחה"),
            ("System Updates", "עדכוני מערכת"),
        ]
        for r_idx, (en_txt, he_txt) in enumerate(rows):
            ry = 68 + r_idx * 41
            row_rect = QRectF(30, ry, 210, 32)
            p.setBrush(QColor("#111B2D"))
            p.setPen(QPen(QColor(255, 255, 255, 16), 1.0))
            p.drawRoundedRect(row_rect, 8, 8)

            if active_amount < 0.98:
                p.setOpacity(1.0 - active_amount)
                p.setPen(QColor("#CBD5E1"))
                p.setFont(QFont("Segoe UI", 10, QFont.Weight.Medium))
                p.drawText(row_rect.adjusted(12, 0, -12, 0), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, en_txt)
            if active_amount > 0.02:
                p.setOpacity(active_amount)
                p.setBrush(QColor(20, 216, 196, 22))
                p.setPen(QPen(QColor(20, 216, 196, 95), 1.0))
                p.drawRoundedRect(row_rect, 8, 8)
                p.setPen(QColor("#E6FFFC"))
                p.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
                p.drawText(row_rect.adjusted(12, 0, -12, 0), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, he_txt)
            p.setOpacity(1.0)

        # ---------------- RIGHT PANEL: Right-Side Keyboard Area ----------------
        kb_rect = QRectF(268, 20, 294, 224)
        p.setBrush(QColor("#131E30"))
        p.setPen(QPen(QColor(255, 255, 255, 24), 1.3))
        p.drawRoundedRect(kb_rect, 16, 16)

        p.setPen(QColor("#9FB2CA"))
        p.setFont(QFont("Segoe UI", 9, QFont.Weight.DemiBold))
        p.drawText(QRectF(278, 28, 274, 22), Qt.AlignmentFlag.AlignCenter, "הצד הימני של המקלדת — לחיצה משולבת")

        # Top helper row for spatial context (Enter + Right Shift)
        _draw_keycap(p, QRectF(286, 58, 84, 40), "Enter", pressed=0.0, font_size=10)
        _draw_keycap(p, QRectF(378, 58, 166, 40), "Right Shift", pressed=0.0, font_size=10)

        # Bottom row: Alt (dim) | Right Ctrl (TURQUOISE) | Arrow Cluster (Left Arrow = BLUE)
        _draw_keycap(p, QRectF(286, 110, 50, 54), "Alt", pressed=0.0, font_size=10)
        _draw_keycap(
            p,
            QRectF(344, 110, 82, 54),
            "Ctrl",
            sub_label="ימני",
            pressed=press,
            accent="#14D8C4",
            font_size=13,
            bold=True,
        )

        # Arrow cluster
        _draw_keycap(p, QRectF(472, 108, 34, 26), "↑", pressed=0.0, font_size=11)
        _draw_keycap(
            p,
            QRectF(435, 138, 34, 26),
            "←",
            pressed=press,
            accent="#3898FF",
            font_size=12,
            bold=True,
        )
        _draw_keycap(p, QRectF(472, 138, 34, 26), "↓", pressed=0.0, font_size=11)
        _draw_keycap(p, QRectF(509, 138, 34, 26), "→", pressed=0.0, font_size=11)

        # Bottom instruction pill
        pill_rect = QRectF(286, 186, 258, 40)
        p.setBrush(QColor("#0D1523"))
        pill_border = QColor("#14D8C4") if press > 0.2 else QColor(56, 152, 255, 85)
        p.setPen(QPen(pill_border, 1.4))
        p.drawRoundedRect(pill_rect, 11, 11)

        p.setPen(QColor("#E8F3FF"))
        p.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        p.drawText(pill_rect.adjusted(8, 0, -8, 0), Qt.AlignmentFlag.AlignCenter, "קונטרול ימני (Ctrl) + חץ שמאלה ←")

        p.end()

        pil_img = _qimage_to_pil(img).resize((w, h), Image.Resampling.LANCZOS)
        if not preview_saved and active_amount > 0.95 and press > 0.5:
            pil_img.save(ASSETS_DIR / "guide_preview.png")
            preview_saved = True
        pil_frames.append(pil_img.convert("P", palette=Image.Palette.ADAPTIVE, colors=128))

    if not preview_saved and pil_frames:
        _qimage_to_pil(img).resize((w, h), Image.Resampling.LANCZOS).save(ASSETS_DIR / "guide_preview.png")

    pil_frames[0].save(
        ASSETS_DIR / "guide.gif",
        save_all=True,
        append_images=pil_frames[1:],
        duration=50,
        loop=0,
        optimize=True,
    )


def main() -> int:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    app = QApplication(sys.argv)
    build_app_icon()
    build_guide_gif()
    print("Generated:", ASSETS_DIR / "icon.ico", (ASSETS_DIR / "icon.ico").stat().st_size)
    print("Generated:", ASSETS_DIR / "guide.gif", (ASSETS_DIR / "guide.gif").stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
