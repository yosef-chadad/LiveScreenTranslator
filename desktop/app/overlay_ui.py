"""PyQt6 overlay windows: rounded animated border, hover-to-expand exit tab, and in-place AR translation."""

import ctypes
import time
from PyQt6.QtCore import (
    QEasingCurve,
    QPoint,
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
from PyQt6.QtWidgets import QWidget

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
    """Full-screen, frameless, click-through animated glowing border with smooth rounded corners."""

    CORNER_RADIUS = 18.0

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
        self._rim_ring: QPainterPath | None = None
        self._glow_ring: QPainterPath | None = None
        self._border_region: QRegion | None = None
        self._timer = QTimer(self)
        self._timer.setInterval(int(1000 / BORDER_ANIMATION_FPS))
        self._timer.timeout.connect(self._advance_animation)

    def _rebuild_border_paths(self) -> None:
        rect = QRectF(self.rect())
        if rect.isEmpty():
            return
        t = float(BORDER_THICKNESS_PX)
        r = self.CORNER_RADIUS

        outer_path = QPainterPath()
        outer_path.addRect(rect)

        inner_rect = rect.adjusted(t, t, -t, -t)
        inner_path = QPainterPath()
        inner_path.addRoundedRect(inner_rect, r, r)

        glow_depth = t + 6.0
        glow_inner_rect = rect.adjusted(glow_depth, glow_depth, -glow_depth, -glow_depth)
        glow_inner_path = QPainterPath()
        glow_inner_path.addRoundedRect(glow_inner_rect, max(4.0, r - 3.0), max(4.0, r - 3.0))

        self._glow_ring = inner_path.subtracted(glow_inner_path)
        self._rim_ring = outer_path.subtracted(inner_path)

        # Dirty region covers only the thin perimeter strips so DWM doesn't repaint the center
        w, h = self.width(), self.height()
        band = int(r + glow_depth + 4)
        reg = QRegion(0, 0, w, band)
        reg = reg.united(QRegion(0, max(0, h - band), w, band))
        reg = reg.united(QRegion(0, 0, band, h))
        reg = reg.united(QRegion(max(0, w - band), 0, band, h))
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
        if not self._timer.isActive():
            self._timer.start()

    def hideEvent(self, event) -> None:
        self._timer.stop()
        super().hideEvent(event)

    def _advance_animation(self) -> None:
        now = time.monotonic()
        dt = min(0.1, max(0.0, now - self._last_tick))
        self._last_tick = now
        self._angle = (self._angle + BORDER_ROTATION_DEG_PER_SEC * dt) % 360.0
        if self._border_region is not None:
            self.update(self._border_region)
        else:
            self.update()

    def paintEvent(self, event) -> None:
        if self._rim_ring is None or self._glow_ring is None:
            self._rebuild_border_paths()
        if self._rim_ring is None or self._glow_ring is None:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        center = QRectF(self.rect()).center()

        # 3 repeating high-contrast sweeps around the perimeter so light visibly glides
        gradient = QConicalGradient(center, self._angle)
        for cycle in range(3):
            base = cycle / 3.0
            gradient.setColorAt(base + 0.00, QColor(100, 116, 139, 200))   # Cool slate gray
            gradient.setColorAt(base + 0.07, QColor(37, 99, 235, 250))     # Vivid blue
            gradient.setColorAt(base + 0.14, QColor(0, 245, 212, 255))     # Glowing turquoise
            gradient.setColorAt(base + 0.21, QColor(241, 245, 249, 255))   # Bright light gray highlight
            gradient.setColorAt(base + 0.27, QColor(56, 189, 248, 250))    # Electric sky blue
        gradient.setColorAt(1.00, QColor(100, 116, 139, 200))

        painter.setPen(Qt.PenStyle.NoPen)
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

        for block in self._blocks:
            pad_x = 3.0
            pad_y = 2.0
            box = QRectF(
                block.x - pad_x,
                block.y - pad_y,
                block.width + pad_x * 2,
                block.height + pad_y * 2,
            )

            # Match English actual letter font size (EM height), weight (bold vs normal), and exact ink color
            base_h = getattr(block, "ink_height", 0.0) or block.height
            est_px = max(block.height * 0.84, base_h * 1.08)
            font_px = max(10.5, min(42.0, min(est_px, block.height * 1.05)))
            font = QFont("Segoe UI")
            font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
            if getattr(block, "is_bold", False):
                font.setWeight(QFont.Weight.DemiBold)
            font.setPixelSize(int(round(font_px)))
            fm = QFontMetricsF(font)
            text_w = fm.horizontalAdvance(block.hebrew_text)

            # If Hebrew is slightly longer than English, expand smoothly left without clipping screen edge
            if text_w > (box.width() - 4.0):
                excess = text_w - (box.width() - 4.0)
                left_expand = min(excess, 70.0, max(0.0, box.left() - 2.0))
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
    """Minimalist floating handle on the left screen edge that expands to an X button on hover."""

    exit_requested = pyqtSignal()

    COLLAPSED_W = 14
    COLLAPSED_H = 68
    EXPANDED_W = 50
    EXPANDED_H = 50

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
        self._anim = QPropertyAnimation(self, b"geometry", self)
        self._anim.setDuration(160)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.setToolTip("עצור תרגום חי (Right Ctrl + Left Arrow)")

    def _target_geometry(self, expanded: bool) -> QRect:
        screen = QGuiApplication.primaryScreen()
        geo = screen.geometry() if screen else QRect(0, 0, 1920, 1080)
        mid_y = geo.y() + geo.height() // 2
        w = self.EXPANDED_W if expanded else self.COLLAPSED_W
        h = self.EXPANDED_H if expanded else self.COLLAPSED_H
        return QRect(geo.x(), mid_y - h // 2, w, h)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._hovered = False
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
        self._anim.stop()
        self._anim.setStartValue(self.geometry())
        self._anim.setEndValue(self._target_geometry(False))
        self._anim.start()
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.exit_requested.emit()
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        rect = QRectF(self.rect()).adjusted(0.5, 1.0, -1.0, -1.0)
        radius = 12.0 if self._hovered else 7.0

        path = QPainterPath()
        path.moveTo(rect.left(), rect.top())
        path.lineTo(rect.right() - radius, rect.top())
        path.quadTo(rect.right(), rect.top(), rect.right(), rect.top() + radius)
        path.lineTo(rect.right(), rect.bottom() - radius)
        path.quadTo(rect.right(), rect.bottom(), rect.right() - radius, rect.bottom())
        path.lineTo(rect.left(), rect.bottom())
        path.closeSubpath()

        if self._hovered:
            painter.fillPath(path, QColor(78, 82, 88, 235))
            painter.setPen(QPen(QColor(152, 156, 164, 220), 1.4))
            painter.drawPath(path)

            cx, cy = rect.center().x(), rect.center().y()
            d = 8.0
            x_pen = QPen(
                QColor(218, 221, 226, 250),
                2.4,
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap,
            )
            painter.setPen(x_pen)
            painter.drawLine(QPoint(int(cx - d), int(cy - d)), QPoint(int(cx + d), int(cy + d)))
            painter.drawLine(QPoint(int(cx + d), int(cy - d)), QPoint(int(cx - d), int(cy + d)))
        else:
            painter.fillPath(path, QColor(15, 23, 42, 200))
            painter.setPen(QPen(QColor(56, 189, 248, 160), 1.0))
            painter.drawPath(path)

            bar_x = rect.center().x() + 1.0
            bar_pen = QPen(
                QColor(0, 245, 212, 210),
                2.5,
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap,
            )
            painter.setPen(bar_pen)
            painter.drawLine(
                QPoint(int(bar_x), int(rect.center().y() - 14)),
                QPoint(int(bar_x), int(rect.center().y() + 14)),
            )
