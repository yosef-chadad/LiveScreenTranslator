from __future__ import annotations

import sys
from pathlib import Path
from PIL import Image, ImageFilter
from PyQt6.QtCore import Qt, QPointF, QRectF
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QFontMetricsF,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
)

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


def _pick_font(candidates: list[str], size: int, italic: bool = False, bold: bool = True) -> QFont:
    families = set(QFontDatabase.families())
    chosen = candidates[-1]
    for c in candidates:
        if c in families:
            chosen = c
            break
    f = QFont(chosen, size)
    f.setBold(bold)
    f.setItalic(italic)
    return f


def render_word_lockup(out_png: Path) -> None:
    app = QApplication.instance() or QApplication(sys.argv)

    w, h = 980, 260
    base = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
    base.fill(Qt.GlobalColor.transparent)

    glow_img = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
    glow_img.fill(Qt.GlobalColor.transparent)

    font_yos = _pick_font(["Shrikhand", "Arial Black", "Segoe UI Black", "Georgia"], 90, italic=True, bold=True)
    font_tr = _pick_font(["Space Grotesk", "Bahnschrift SemiBold", "Bahnschrift", "Calibri"], 43, italic=False, bold=False)
    font_tr.setWeight(QFont.Weight.DemiBold)
    font_tr.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 0.9)

    fm_yos = QFontMetricsF(font_yos)
    fm_tr = QFontMetricsF(font_tr)

    yos_w = fm_yos.horizontalAdvance("Yos")
    tr_w = fm_tr.horizontalAdvance("Translate")
    bang_w = fm_yos.horizontalAdvance("!")
    gap1 = 26.0
    gap2 = 12.0
    total_w = yos_w + gap1 + tr_w + gap2 + bang_w
    start_x = (w - total_w) / 2.0
    baseline_y = h * 0.69

    path_yos = QPainterPath()
    path_yos.addText(QPointF(start_x, baseline_y), font_yos, "Yos")

    tr_x = start_x + yos_w + gap1
    tr_y = baseline_y - 12.0
    path_tr = QPainterPath()
    path_tr.addText(QPointF(tr_x, tr_y), font_tr, "Translate")

    bang_x = tr_x + tr_w + gap2
    path_bang = QPainterPath()
    path_bang.addText(QPointF(bang_x, baseline_y), font_yos, "!")

    pg = QPainter(glow_img)
    pg.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    pg.setPen(QPen(QColor(42, 168, 158, 175), 14, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    pg.setBrush(QColor(38, 150, 146, 130))
    pg.drawPath(path_yos)
    pg.drawPath(path_bang)
    pg.setPen(QPen(QColor(45, 118, 184, 70), 5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    pg.setBrush(Qt.BrushStyle.NoBrush)
    pg.drawPath(path_tr)
    pg.end()

    raw_bytes = glow_img.bits().asstring(glow_img.sizeInBytes())
    pil_glow = Image.frombuffer("RGBA", (w, h), raw_bytes, "raw", "BGRA", 0, 1)
    pil_glow = pil_glow.filter(ImageFilter.GaussianBlur(radius=14))

    p = QPainter(base)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

    for depth in range(7, 0, -1):
        p.save()
        p.translate(-depth * 0.75, depth * 0.9)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(15, 17, 22, 235))
        p.drawPath(path_yos)
        p.drawPath(path_bang)
        p.restore()

    grad_face = QLinearGradient(0, baseline_y - 100, 0, baseline_y + 10)
    grad_face.setColorAt(0.0, QColor("#3a404c"))
    grad_face.setColorAt(0.45, QColor("#252932"))
    grad_face.setColorAt(1.0, QColor("#181b21"))

    p.setPen(QPen(QColor("#525a69"), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(grad_face)
    p.drawPath(path_yos)
    p.drawPath(path_bang)

    p.setPen(QPen(QColor("#596170"), 4.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(path_tr)

    grad_tr = QLinearGradient(0, tr_y - 46, 0, tr_y + 6)
    grad_tr.setColorAt(0.0, QColor("#eaedf2"))
    grad_tr.setColorAt(1.0, QColor("#cfd5df"))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(grad_tr)
    p.drawPath(path_tr)
    p.end()

    fg_bytes = base.bits().asstring(base.sizeInBytes())
    pil_fg = Image.frombuffer("RGBA", (w, h), fg_bytes, "raw", "BGRA", 0, 1)

    composed = Image.alpha_composite(pil_glow, pil_fg)
    bbox = composed.getbbox()
    if bbox:
        pad = 14
        crop_box = (
            max(0, bbox[0] - pad),
            max(0, bbox[1] - pad),
            min(w, bbox[2] + pad),
            min(h, bbox[3] + pad),
        )
        composed = composed.crop(crop_box)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    composed.save(out_png, "PNG")


def render_app_icon_ico(out_ico: Path) -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    size = 256

    tile_img = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    tile_img.fill(Qt.GlobalColor.transparent)
    pt = QPainter(tile_img)
    pt.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    rect = QRectF(14, 14, 228, 228)
    bg_grad = QLinearGradient(14, 14, 242, 242)
    bg_grad.setColorAt(0.0, QColor("#1f2228"))
    bg_grad.setColorAt(1.0, QColor("#121418"))
    border_grad = QLinearGradient(14, 14, 242, 242)
    border_grad.setColorAt(0.0, QColor("#2a8c86"))
    border_grad.setColorAt(0.45, QColor("#2a2f39"))
    border_grad.setColorAt(1.0, QColor("#235087"))
    pt.setPen(QPen(border_grad, 4.0))
    pt.setBrush(bg_grad)
    pt.drawRoundedRect(rect, 52, 52)
    pt.end()

    font_yos = _pick_font(["Shrikhand", "Arial Black", "Segoe UI Black", "Georgia"], 56, italic=True, bold=True)
    font_sub = _pick_font(["Space Grotesk", "Bahnschrift SemiBold", "Bahnschrift", "Calibri"], 24, italic=False, bold=False)
    font_sub.setWeight(QFont.Weight.DemiBold)
    font_sub.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 0.6)

    fm_yos = QFontMetricsF(font_yos)
    yw = fm_yos.horizontalAdvance("Yos!")
    yx = (size - yw) / 2.0 - 4
    yy = 134.0
    path_y = QPainterPath()
    path_y.addText(QPointF(yx, yy), font_yos, "Yos!")

    glow_img = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    glow_img.fill(Qt.GlobalColor.transparent)
    pg = QPainter(glow_img)
    pg.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    pg.setPen(QPen(QColor(40, 165, 155, 165), 11, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    pg.setBrush(QColor(40, 165, 155, 110))
    pg.drawPath(path_y)
    pg.end()
    pil_glow = Image.frombuffer("RGBA", (size, size), glow_img.bits().asstring(glow_img.sizeInBytes()), "raw", "BGRA", 0, 1)
    pil_glow = pil_glow.filter(ImageFilter.GaussianBlur(radius=9))

    fg_img = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    fg_img.fill(Qt.GlobalColor.transparent)
    pf = QPainter(fg_img)
    pf.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    pf.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
    for d in range(5, 0, -1):
        pf.save()
        pf.translate(-d * 0.6, d * 0.8)
        pf.setPen(Qt.PenStyle.NoPen)
        pf.setBrush(QColor(10, 12, 16, 225))
        pf.drawPath(path_y)
        pf.restore()
    yface = QLinearGradient(0, yy - 68, 0, yy + 6)
    yface.setColorAt(0.0, QColor("#3f4552"))
    yface.setColorAt(1.0, QColor("#20242c"))
    pf.setPen(QPen(QColor("#5b6373"), 1.4))
    pf.setBrush(yface)
    pf.drawPath(path_y)

    fm_sub = QFontMetricsF(font_sub)
    sw = fm_sub.horizontalAdvance("Translate")
    sx = (size - sw) / 2.0
    sy = 186.0
    path_sub = QPainterPath()
    path_sub.addText(QPointF(sx, sy), font_sub, "Translate")
    pf.setPen(QPen(QColor("#5a6271"), 3.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    pf.setBrush(Qt.BrushStyle.NoBrush)
    pf.drawPath(path_sub)
    pf.setPen(Qt.PenStyle.NoPen)
    pf.setBrush(QColor("#e1e5ec"))
    pf.drawPath(path_sub)
    pf.end()

    pil_tile = Image.frombuffer("RGBA", (size, size), tile_img.bits().asstring(tile_img.sizeInBytes()), "raw", "BGRA", 0, 1)
    pil_fg = Image.frombuffer("RGBA", (size, size), fg_img.bits().asstring(fg_img.sizeInBytes()), "raw", "BGRA", 0, 1)

    composed = Image.alpha_composite(pil_tile, pil_glow)
    composed = Image.alpha_composite(composed, pil_fg)
    out_ico.parent.mkdir(parents=True, exist_ok=True)
    composed.save(out_ico, format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])


if __name__ == "__main__":
    render_word_lockup(ASSETS_DIR / "icon.png")
    render_app_icon_ico(ASSETS_DIR / "icon.ico")
    print("Generated refined icon.png and icon.ico successfully.")
