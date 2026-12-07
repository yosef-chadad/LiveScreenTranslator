"""PyQt6 overlay windows: hollow glowing border (full/region), 3-button dock, interactive crop selector, and AR text."""

import ctypes
import math
import time
from PyQt6.QtCore import (
    QEasingCurve,
    QPoint,
    QPointF,
    QPropertyAnimation,
    QRect,
    QRectF,
    Qt,
    QTimer,
    pyqtSignal,
)
from PyQt6.QtGui import (
    QColor,
    QConicalGradient,
    QCursor,
    QFont,
    QFontMetricsF,
    QGuiApplication,
    QPainter,
    QPainterPath,
    QPen,
    QRegion,
)
from PyQt6.QtWidgets import QHBoxLayout, QPushButton, QWidget

from config import (
    BORDER_ANIMATION_FPS,
    BORDER_ROTATION_DEG_PER_SEC,
    BORDER_THICKNESS_PX,
)

# Win32 constants for click-through and excluding overlays from screen capture
GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_NOACTIVATE = 0x08000000
WDA_EXCLUDEFROMCAPTURE = 0x00000011


def _exclude_from_capture(widget: QWidget) -> None:
    """Hides the window from Windows screen capture (mss / BitBlt) on Win10 2004+ / Win11."""
    try:
        hwnd = int(widget.winId())
        ctypes.windll.user32.SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE)
    except Exception:
        pass


def _make_click_through(widget: QWidget) -> None:
    """Applies Win32 WS_EX_TRANSPARENT | WS_EX_LAYERED | WS_EX_NOACTIVATE for guaranteed click-through."""
    try:
        hwnd = int(widget.winId())
        user32 = ctypes.windll.user32
        style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(
            hwnd,
            GWL_EXSTYLE,
            style | WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_NOACTIVATE,
        )
    except Exception:
        pass


class BorderOverlayWindow(QWidget):
    """Full-screen, frameless, click-through hollow glowing border supporting rainbow, solid, none, and custom region."""

    CORNER_RADIUS = 16.0

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowTransparentForInput
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)

        self._angle = 0.0
        self._last_tick = time.monotonic()
        self._border_mode = "rainbow"   # "rainbow" | "solid" | "none"
        self._solid_color = QColor("#00F5D4")
        self._target_rect: QRect | None = None

        self._rim_ring: QPainterPath | None = None
        self._glow_ring: QPainterPath | None = None
        self._border_region: QRegion | None = None
        self._timer = QTimer(self)
        self._timer.setInterval(int(1000 / BORDER_ANIMATION_FPS))
        self._timer.timeout.connect(self._advance_animation)

    def set_border_style(self, mode: str, color_hex: str = "#00F5D4") -> None:
        self._border_mode = mode if mode in ("rainbow", "solid", "none") else "rainbow"
        c = QColor(color_hex)
        if c.isValid():
            self._solid_color = c
        if self._border_mode == "rainbow" and self.isVisible():
            if not self._timer.isActive():
                self._last_tick = time.monotonic()
                self._timer.start()
        else:
            self._timer.stop()
        self.update()

    def set_target_rect(self, rect: QRect | None) -> None:
        self._target_rect = QRect(rect) if rect is not None else None
        self._rebuild_border_paths()
        self.update()

    def _rebuild_border_paths(self) -> None:
        full = QRectF(self.rect())
        if full.isEmpty():
            return
        rect = QRectF(self._target_rect) if self._target_rect is not None else full
        rect = rect.intersected(full)
        if rect.width() < 20 or rect.height() < 20:
            return

        t = float(BORDER_THICKNESS_PX)
        r = min(self.CORNER_RADIUS, rect.width() / 4.0, rect.height() / 4.0)

        outer_path = QPainterPath()
        if self._target_rect is None:
            outer_path.addRect(rect)
        else:
            outer_path.addRoundedRect(rect, r, r)

        inner_rect = rect.adjusted(t, t, -t, -t)
        inner_path = QPainterPath()
        inner_path.addRoundedRect(inner_rect, max(2.0, r - 2.0), max(2.0, r - 2.0))

        glow_depth = t + 6.0
        glow_inner_rect = rect.adjusted(glow_depth, glow_depth, -glow_depth, -glow_depth)
        glow_inner_path = QPainterPath()
        glow_inner_path.addRoundedRect(glow_inner_rect, max(2.0, r - 4.0), max(2.0, r - 4.0))

        self._glow_ring = inner_path.subtracted(glow_inner_path)
        self._rim_ring = outer_path.subtracted(inner_path)

        band = int(r + glow_depth + 4)
        rx, ry, rw, rh = int(rect.x()), int(rect.y()), int(rect.width()), int(rect.height())
        reg = QRegion(rx, ry, rw, min(band, rh))
        reg = reg.united(QRegion(rx, max(ry, ry + rh - band), rw, min(band, rh)))
        reg = reg.united(QRegion(rx, ry, min(band, rw), rh))
        reg = reg.united(QRegion(max(rx, rx + rw - band), ry, min(band, rw), rh))
        self._border_region = reg

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._rebuild_border_paths()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        screen = QGuiApplication.primaryScreen()
        if screen is not None:
            self.setGeometry(screen.geometry())
        self._rebuild_border_paths()
        _make_click_through(self)
        _exclude_from_capture(self)
        self._last_tick = time.monotonic()
        if self._border_mode == "rainbow" and not self._timer.isActive():
            self._timer.start()

    def hideEvent(self, event) -> None:
        self._timer.stop()
        super().hideEvent(event)

    def _advance_animation(self) -> None:
        if self._border_mode != "rainbow":
            self._timer.stop()
            return
        now = time.monotonic()
        dt = min(0.1, max(0.0, now - self._last_tick))
        self._last_tick = now
        self._angle = (self._angle + BORDER_ROTATION_DEG_PER_SEC * dt) % 360.0
        if self._border_region is not None:
            self.update(self._border_region)
        else:
            self.update()

    def paintEvent(self, event) -> None:
        if self._border_mode == "none":
            return
        if self._rim_ring is None or self._glow_ring is None:
            self._rebuild_border_paths()
        if self._rim_ring is None or self._glow_ring is None:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(Qt.PenStyle.NoPen)

        if self._border_mode == "solid":
            glow_c = QColor(self._solid_color)
            glow_c.setAlpha(75)
            rim_c = QColor(self._solid_color)
            rim_c.setAlpha(245)
            painter.fillPath(self._glow_ring, glow_c)
            painter.fillPath(self._rim_ring, rim_c)
            return

        center = (
            QRectF(self._target_rect).center()
            if self._target_rect is not None
            else QRectF(self.rect()).center()
        )
        gradient = QConicalGradient(center, self._angle)
        for cycle in range(3):
            base = cycle / 3.0
            gradient.setColorAt(base + 0.00, QColor(100, 116, 139, 200))
            gradient.setColorAt(base + 0.07, QColor(37, 99, 235, 250))
            gradient.setColorAt(base + 0.14, QColor(0, 245, 212, 255))
            gradient.setColorAt(base + 0.21, QColor(241, 245, 249, 255))
            gradient.setColorAt(base + 0.27, QColor(56, 189, 248, 250))
        gradient.setColorAt(1.00, QColor(100, 116, 139, 200))

        painter.setOpacity(0.28)
        painter.fillPath(self._glow_ring, gradient)

        painter.setOpacity(0.96)
        painter.fillPath(self._rim_ring, gradient)


class InPlaceOverlayWindow(QWidget):
    """Full-screen, click-through overlay that renders Hebrew translations directly over English text."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowTransparentForInput
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self._blocks = []
        self._clip_rect: QRect | None = None
        self._match_bold = True

    def set_clip_rect(self, rect: QRect | None) -> None:
        self._clip_rect = QRect(rect) if rect is not None else None
        self.update()

    def set_match_bold(self, enabled: bool) -> None:
        self._match_bold = bool(enabled)
        self.update()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        screen = QGuiApplication.primaryScreen()
        if screen is not None:
            self.setGeometry(screen.geometry())
        _make_click_through(self)
        _exclude_from_capture(self)

    def set_blocks(self, blocks: list) -> None:
        self._blocks = blocks
        self.update()

    def clear_blocks(self) -> None:
        if self._blocks:
            self._blocks = []
            self.update()

    def paintEvent(self, event) -> None:
        if not self._blocks:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        if self._clip_rect is not None:
            painter.setClipRect(QRectF(self._clip_rect))

        for block in self._blocks:
            pad_x = 3.0
            pad_y = 2.0
            box = QRectF(
                block.x - pad_x,
                block.y - pad_y,
                block.width + pad_x * 2,
                block.height + pad_y * 2,
            )

            base_h = getattr(block, "ink_height", 0.0) or block.height
            est_px = max(block.height * 0.84, base_h * 1.08)
            font_px = max(10.5, min(42.0, min(est_px, block.height * 1.05)))
            font = QFont("Segoe UI")
            font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
            if self._match_bold and getattr(block, "is_bold", False):
                font.setWeight(QFont.Weight.DemiBold)
            font.setPixelSize(int(round(font_px)))
            fm = QFontMetricsF(font)
            text_w = fm.horizontalAdvance(block.hebrew_text)

            min_left = float(self._clip_rect.left() + 2) if self._clip_rect is not None else 2.0
            if text_w > (box.width() - 4.0):
                excess = text_w - (box.width() - 4.0)
                left_expand = min(excess, 70.0, max(0.0, box.left() - min_left))
                if left_expand > 0.0:
                    box.adjust(-left_expand, 0.0, 0.0, 0.0)

            while text_w > (box.width() - 2.0) and font_px > 9.5:
                font_px = max(9.5, font_px * 0.92)
                font.setPixelSize(int(round(font_px)))
                fm = QFontMetricsF(font)
                text_w = fm.horizontalAdvance(block.hebrew_text)

            bg_color = QColor(*block.bg_rgb, 255)
            fg_color = QColor(*block.fg_rgb, 255)

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(bg_color)
            painter.drawRoundedRect(box, 3.0, 3.0)

            painter.setFont(font)
            painter.setPen(fg_color)
            align_flag = (
                Qt.AlignmentFlag.AlignCenter
                if block.width < 120
                else Qt.AlignmentFlag.AlignRight
            )
            painter.drawText(
                box.adjusted(2.0, 0.0, -2.0, 0.0),
                int(align_flag | Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextSingleLine),
                block.hebrew_text,
            )


class ExitTabWindow(QWidget):
    """Floating side handle that expands on hover to 3 crisp buttons: Exit (X), Region Crop, Settings."""

    exit_requested = pyqtSignal()
    region_toggled = pyqtSignal()
    settings_requested = pyqtSignal()

    COLLAPSED_W = 14
    COLLAPSED_H = 68
    EXPANDED_W = 54
    EXPANDED_H = 152

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setMouseTracking(True)

        self._hovered = False
        self._hover_idx = -1
        self._region_active = False
        self._anchor_rect: QRect | None = None
        self._anim = QPropertyAnimation(self, b"geometry", self)
        self._anim.setDuration(150)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.setToolTip("בקרת תרגום: סגירה / סימון אזור / הגדרות")

    def set_region_active(self, active: bool) -> None:
        self._region_active = bool(active)
        self.update()

    def set_anchor_rect(self, rect: QRect | None) -> None:
        self._anchor_rect = QRect(rect) if rect is not None else None
        if self.isVisible():
            self._anim.stop()
            self.setGeometry(self._target_geometry(self._hovered))

    def _target_geometry(self, expanded: bool) -> QRect:
        screen = QGuiApplication.primaryScreen()
        screen_geo = screen.geometry() if screen else QRect(0, 0, 1920, 1080)
        anchor = self._anchor_rect if self._anchor_rect is not None else screen_geo
        w = self.EXPANDED_W if expanded else self.COLLAPSED_W
        h = self.EXPANDED_H if expanded else self.COLLAPSED_H
        mid_y = anchor.y() + anchor.height() // 2
        y = max(screen_geo.y() + 6, min(screen_geo.bottom() - h - 6, mid_y - h // 2))
        x = max(screen_geo.x(), min(screen_geo.right() - w, anchor.x()))
        return QRect(x, y, w, h)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._hovered = False
        self._hover_idx = -1
        self.setGeometry(self._target_geometry(False))
        _exclude_from_capture(self)

    def enterEvent(self, event) -> None:
        self._hovered = True
        self._anim.stop()
        self._anim.setStartValue(self.geometry())
        self._anim.setEndValue(self._target_geometry(True))
        self._anim.start()
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._hovered = False
        self._hover_idx = -1
        self._anim.stop()
        self._anim.setStartValue(self.geometry())
        self._anim.setEndValue(self._target_geometry(False))
        self._anim.start()
        self.update()
        super().leaveEvent(event)

    def _button_rects(self) -> list[QRectF]:
        btn_s = 40.0
        pad_x = (self.EXPANDED_W - btn_s) / 2.0 - 1.0
        gap = 8.0
        top0 = (self.EXPANDED_H - (3 * btn_s + 2 * gap)) / 2.0
        return [
            QRectF(pad_x, top0 + i * (btn_s + gap), btn_s, btn_s)
            for i in range(3)
        ]

    def mouseMoveEvent(self, event) -> None:
        if self._hovered:
            pos = QPointF(event.position())
            new_idx = -1
            for i, br in enumerate(self._button_rects()):
                if br.contains(pos):
                    new_idx = i
                    break
            if new_idx != self._hover_idx:
                self._hover_idx = new_idx
                self.update()
        super().mouseMoveEvent(event)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            pos = QPointF(event.position())
            for i, br in enumerate(self._button_rects()):
                if br.contains(pos):
                    if i == 0:
                        self.exit_requested.emit()
                    elif i == 1:
                        self.region_toggled.emit()
                    elif i == 2:
                        self.settings_requested.emit()
                    return
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        rect = QRectF(self.rect()).adjusted(0.5, 1.0, -1.0, -1.0)
        radius = 14.0 if self._hovered else 7.0

        path = QPainterPath()
        path.moveTo(rect.left(), rect.top())
        path.lineTo(rect.right() - radius, rect.top())
        path.quadTo(rect.right(), rect.top(), rect.right(), rect.top() + radius)
        path.lineTo(rect.right(), rect.bottom() - radius)
        path.quadTo(rect.right(), rect.bottom(), rect.right() - radius, rect.bottom())
        path.lineTo(rect.left(), rect.bottom())
        path.closeSubpath()

        if not self._hovered:
            painter.fillPath(path, QColor(15, 23, 42, 215))
            painter.setPen(QPen(QColor(56, 189, 248, 170), 1.0))
            painter.drawPath(path)

            bar_x = rect.center().x() + 1.0
            bar_color = QColor(0, 245, 212, 235) if self._region_active else QColor(56, 189, 248, 220)
            painter.setPen(QPen(bar_color, 2.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawLine(
                QPoint(int(bar_x), int(rect.center().y() - 14)),
                QPoint(int(bar_x), int(rect.center().y() + 14)),
            )
            return

        painter.fillPath(path, QColor(20, 24, 32, 245))
        painter.setPen(QPen(QColor(72, 85, 106, 220), 1.2))
        painter.drawPath(path)

        rects = self._button_rects()
        for idx, br in enumerate(rects):
            is_h = (idx == self._hover_idx)
            if idx == 0:
                fill = QColor(225, 29, 72, 225) if is_h else QColor(34, 40, 52, 240)
            elif idx == 1:
                if self._region_active:
                    fill = QColor(13, 148, 136, 240) if is_h else QColor(20, 184, 166, 210)
                else:
                    fill = QColor(13, 148, 136, 200) if is_h else QColor(34, 40, 52, 240)
            else:
                fill = QColor(37, 99, 235, 215) if is_h else QColor(34, 40, 52, 240)

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(fill)
            painter.drawRoundedRect(br, 9.0, 9.0)

            cx, cy = br.center().x(), br.center().y()
            fg = QColor(248, 250, 252) if (is_h or (idx == 1 and self._region_active)) else QColor(210, 220, 235)
            painter.setPen(QPen(fg, 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))

            if idx == 0:
                d = 6.5
                painter.drawLine(QPointF(cx - d, cy - d), QPointF(cx + d, cy + d))
                painter.drawLine(QPointF(cx + d, cy - d), QPointF(cx - d, cy + d))
            elif idx == 1:
                # Crisp crop / region icon
                s = 7.0
                painter.drawLine(QPointF(cx - s, cy - s + 3), QPointF(cx - s, cy + s - 3))
                painter.drawLine(QPointF(cx - s - 3, cy - s + 3), QPointF(cx + s - 3, cy - s + 3))
                painter.drawLine(QPointF(cx + s, cy - s + 3), QPointF(cx + s, cy + s))
                painter.drawLine(QPointF(cx - s + 3, cy + s - 3), QPointF(cx + s + 3, cy + s - 3))
            else:
                # Crisp vector gear icon
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawEllipse(QPointF(cx, cy), 4.2, 4.2)
                for deg in range(0, 360, 45):
                    rad = math.radians(deg)
                    r1, r2 = 6.3, 8.6
                    painter.drawLine(
                        QPointF(cx + math.cos(rad) * r1, cy + math.sin(rad) * r1),
                        QPointF(cx + math.cos(rad) * r2, cy + math.sin(rad) * r2),
                    )


class RegionSelectorWindow(QWidget):
    """Snip-style interactive region selector: draw, drag-to-move, 8-handle resize, Confirm / Cancel."""

    region_confirmed = pyqtSignal(QRect)
    region_cancelled = pyqtSignal()

    MIN_W = 150
    MIN_H = 90
    HANDLE_HIT = 11

    def __init__(self, initial_rect: QRect | None = None, parent=None):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMouseTracking(True)

        screen = QGuiApplication.primaryScreen()
        self._screen_geo = screen.geometry() if screen else QRect(0, 0, 1920, 1080)
        self.setGeometry(self._screen_geo)

        if initial_rect is not None and initial_rect.width() >= self.MIN_W and initial_rect.height() >= self.MIN_H:
            self._rect = QRect(initial_rect).intersected(QRect(0, 0, self._screen_geo.width(), self._screen_geo.height()))
        else:
            self._rect = QRect()

        self._mode: str | None = None  # "draw" | "move" | handle name
        self._drag_origin = QPoint()
        self._orig_rect = QRect()

        self._bar = QWidget(self)
        self._bar.setStyleSheet(
            "QWidget { background-color: #151922; border: 1px solid #334155; border-radius: 12px; }"
        )
        lay = QHBoxLayout(self._bar)
        lay.setContentsMargins(10, 6, 10, 6)
        lay.setSpacing(8)

        self._btn_ok = QPushButton("✓ תרגם אזור זה", self._bar)
        self._btn_ok.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_ok.setStyleSheet(
            "QPushButton { background: #14b8a6; color: #09111a; font-weight: bold; border: none; border-radius: 8px; padding: 6px 14px; font-size: 13px; }"
            "QPushButton:hover { background: #2dd4bf; }"
        )
        self._btn_ok.clicked.connect(self._confirm)

        self._btn_cancel = QPushButton("ביטול", self._bar)
        self._btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_cancel.setStyleSheet(
            "QPushButton { background: #27303f; color: #e2e8f0; border: 1px solid #475569; border-radius: 8px; padding: 6px 12px; font-size: 13px; }"
            "QPushButton:hover { background: #334155; }"
        )
        self._btn_cancel.clicked.connect(self._cancel)

        lay.addWidget(self._btn_cancel)
        lay.addWidget(self._btn_ok)
        self._bar.adjustSize()
        self._reposition_bar()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        _exclude_from_capture(self)
        self.activateWindow()
        self.raise_()
        self.setFocus()
        self._reposition_bar()

    def _reposition_bar(self) -> None:
        if self._rect.width() < self.MIN_W or self._rect.height() < self.MIN_H or self._mode is not None:
            self._bar.hide()
            return
        bw, bh = self._bar.width(), self._bar.height()
        x = max(8, min(self.width() - bw - 8, self._rect.center().x() - bw // 2))
        y = self._rect.bottom() + 10
        if y + bh > self.height() - 8:
            y = max(8, self._rect.top() - bh - 10)
        self._bar.move(x, y)
        self._bar.show()

    def _handles(self) -> dict[str, QPoint]:
        r = self._rect
        mx, my = r.center().x(), r.center().y()
        return {
            "tl": r.topLeft(),
            "t": QPoint(mx, r.top()),
            "tr": r.topRight(),
            "r": QPoint(r.right(), my),
            "br": r.bottomRight(),
            "b": QPoint(mx, r.bottom()),
            "bl": r.bottomLeft(),
            "l": QPoint(r.left(), my),
        }

    def _hit_test(self, pos: QPoint) -> str | None:
        if self._rect.isEmpty():
            return None
        for name, pt in self._handles().items():
            if abs(pos.x() - pt.x()) <= self.HANDLE_HIT and abs(pos.y() - pt.y()) <= self.HANDLE_HIT:
                return name
        if self._rect.contains(pos):
            return "move"
        return None

    def _cursor_for(self, hit: str | None) -> Qt.CursorShape:
        if hit in ("tl", "br"):
            return Qt.CursorShape.SizeFDiagCursor
        if hit in ("tr", "bl"):
            return Qt.CursorShape.SizeBDiagCursor
        if hit in ("t", "b"):
            return Qt.CursorShape.SizeVerCursor
        if hit in ("l", "r"):
            return Qt.CursorShape.SizeHorCursor
        if hit == "move":
            return Qt.CursorShape.SizeAllCursor
        return Qt.CursorShape.CrossCursor

    def mousePressEvent(self, event) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            return
        pos = event.position().toPoint()
        hit = self._hit_test(pos)
        self._drag_origin = pos
        if hit is None:
            self._mode = "draw"
            self._rect = QRect(pos, pos)
        else:
            self._mode = hit
            self._orig_rect = QRect(self._rect)
        self._reposition_bar()
        self.update()

    def mouseMoveEvent(self, event) -> None:
        pos = event.position().toPoint()
        if self._mode is None:
            self.setCursor(self._cursor_for(self._hit_test(pos)))
            return

        if self._mode == "draw":
            self._rect = QRect(self._drag_origin, pos).normalized()
        elif self._mode == "move":
            dx = pos.x() - self._drag_origin.x()
            dy = pos.y() - self._drag_origin.y()
            nr = self._orig_rect.translated(dx, dy)
            if nr.left() < 0:
                nr.moveLeft(0)
            if nr.top() < 0:
                nr.moveTop(0)
            if nr.right() >= self.width():
                nr.moveRight(self.width() - 1)
            if nr.bottom() >= self.height():
                nr.moveBottom(self.height() - 1)
            self._rect = nr
        else:
            nr = QRect(self._orig_rect)
            if "l" in self._mode:
                nr.setLeft(min(pos.x(), nr.right() - self.MIN_W))
            if "r" in self._mode:
                nr.setRight(max(pos.x(), nr.left() + self.MIN_W))
            if "t" in self._mode:
                nr.setTop(min(pos.y(), nr.bottom() - self.MIN_H))
            if "b" in self._mode:
                nr.setBottom(max(pos.y(), nr.top() + self.MIN_H))
            self._rect = nr.intersected(QRect(0, 0, self.width() - 1, self.height() - 1))

        self.update()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._mode is not None:
            self._mode = None
            if self._rect.width() < self.MIN_W or self._rect.height() < self.MIN_H:
                self._rect = QRect()
            self._reposition_bar()
            self.update()

    def mouseDoubleClickEvent(self, event) -> None:
        if self._rect.contains(event.position().toPoint()):
            self._confirm()

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._confirm()
        elif event.key() == Qt.Key.Key_Escape:
            self._cancel()

    def _confirm(self) -> None:
        if self._rect.width() >= self.MIN_W and self._rect.height() >= self.MIN_H:
            global_rect = QRect(
                self._screen_geo.x() + self._rect.x(),
                self._screen_geo.y() + self._rect.y(),
                self._rect.width(),
                self._rect.height(),
            )
            self.hide()
            self.region_confirmed.emit(global_rect)

    def _cancel(self) -> None:
        self.hide()
        self.region_cancelled.emit()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        full = QPainterPath()
        full.addRect(QRectF(self.rect()))
        if not self._rect.isEmpty():
            cut = QPainterPath()
            cut.addRoundedRect(QRectF(self._rect), 8.0, 8.0)
            dim = full.subtracted(cut)
        else:
            dim = full

        painter.fillPath(dim, QColor(8, 12, 18, 125))

        # Top hint badge
        hint = "גרור לסימון ריבוע לתרגום • גרור מבפנים להזזה ומהקצוות להגדלה/הקטנה • Esc לביטול"
        font = QFont("Segoe UI", 10)
        painter.setFont(font)
        fm = QFontMetricsF(font)
        hw = fm.horizontalAdvance(hint) + 32.0
        hx = (self.width() - hw) / 2.0
        hint_rect = QRectF(hx, 16.0, hw, 34.0)
        painter.setPen(QPen(QColor(51, 65, 85), 1.0))
        painter.setBrush(QColor(20, 24, 32, 235))
        painter.drawRoundedRect(hint_rect, 17.0, 17.0)
        painter.setPen(QColor(226, 232, 240))
        painter.drawText(hint_rect, int(Qt.AlignmentFlag.AlignCenter), hint)

        if not self._rect.isEmpty():
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor(0, 245, 212), 2.2))
            painter.drawRoundedRect(QRectF(self._rect), 8.0, 8.0)

            # 8 crisp resize handles
            for pt in self._handles().values():
                painter.setPen(QPen(QColor(15, 23, 42), 1.5))
                painter.setBrush(QColor(0, 245, 212))
                painter.drawEllipse(QPointF(pt), 5.5, 5.5)
