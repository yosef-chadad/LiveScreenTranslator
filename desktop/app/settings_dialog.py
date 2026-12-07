"""Sleek centered, opaque, rounded Hebrew settings dialog with smooth animated toggle switches."""

import webbrowser
from PyQt6.QtCore import (
    QEasingCurve,
    QPoint,
    QPropertyAnimation,
    QRectF,
    Qt,
    pyqtProperty,
    pyqtSignal,
)
from PyQt6.QtGui import QColor, QCursor, QFont, QGuiApplication, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app_settings import WEBSITE_URL
from hotkey_listener import HOTKEY_LABELS
from overlay_ui import _exclude_from_capture

SOLID_PALETTE = [
    ("#00F5D4", "טורקיז"),
    ("#38BDF8", "תכלת"),
    ("#3B82F6", "כחול"),
    ("#A855F7", "סגול"),
    ("#22C55E", "ירוק"),
    ("#F43F5E", "אדום"),
]


class ToggleSwitch(QWidget):
    """Animated rounded iOS-style toggle switch (on/off pill, no checkbox X)."""

    toggled = pyqtSignal(bool)

    def __init__(self, checked: bool = False, parent=None):
        super().__init__(parent)
        self.setFixedSize(46, 25)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self._checked = bool(checked)
        self._knob_pos = 1.0 if self._checked else 0.0
        self._anim = QPropertyAnimation(self, b"knobPos", self)
        self._anim.setDuration(150)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def isChecked(self) -> bool:
        return self._checked

    def setChecked(self, val: bool) -> None:
        val = bool(val)
        if val != self._checked:
            self._checked = val
            self._anim.stop()
            self._anim.setStartValue(self._knob_pos)
            self._anim.setEndValue(1.0 if val else 0.0)
            self._anim.start()

    @pyqtProperty(float)
    def knobPos(self) -> float:
        return self._knob_pos

    @knobPos.setter
    def knobPos(self, val: float) -> None:
        self._knob_pos = float(val)
        self.update()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.setChecked(not self._checked)
            self.toggled.emit(self._checked)
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setPen(Qt.PenStyle.NoPen)

        t = self._knob_pos
        bg = QColor(
            int(46 + (20 - 46) * t),
            int(54 + (184 - 54) * t),
            int(70 + (166 - 70) * t),
        )
        p.setBrush(bg)
        p.drawRoundedRect(QRectF(0.0, 0.5, 46.0, 24.0), 12.0, 12.0)

        # RTL intuitive: right side = off? Or left-to-right standard: right = ON, left = OFF
        kx = 3.0 + t * (46.0 - 24.0)
        p.setBrush(QColor(248, 250, 252))
        p.drawEllipse(QRectF(kx, 3.0, 19.0, 19.0))


class SettingsDialog(QWidget):
    """Centered opaque rounded settings panel for YosTranslate."""

    settings_changed = pyqtSignal(dict)
    clear_cache_requested = pyqtSignal()

    def __init__(self, settings: dict, has_google: bool, parent=None):
        super().__init__(parent)
        self._settings = dict(settings)
        self._has_google = bool(has_google)
        self._drag_pos: QPoint | None = None

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setFixedSize(500, 620)

        self._build_ui()
        self._refresh_styles()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._btn_cache.setText("נקה זיכרון מטמון")
        _exclude_from_capture(self)
        screen = QGuiApplication.primaryScreen()
        if screen is not None:
            geo = screen.availableGeometry()
            self.move(
                geo.x() + (geo.width() - self.width()) // 2,
                geo.y() + (geo.height() - self.height()) // 2,
            )
        self.activateWindow()
        self.raise_()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(1.0, 1.0, self.width() - 2.0, self.height() - 2.0)
        path = QPainterPath()
        path.addRoundedRect(rect, 20.0, 20.0)
        # Solid opaque matte dark slate (NOT transparent)
        p.fillPath(path, QColor("#161A23"))
        p.setPen(QPen(QColor("#2E3748"), 1.5))
        p.drawPath(path)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and event.position().y() <= 54:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._drag_pos is not None and (event.buttons() & Qt.MouseButton.LeftButton):
            self.move(event.globalPosition().toPoint() - self._drag_pos)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        self._drag_pos = None
        super().mouseReleaseEvent(event)

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 18)
        root.setSpacing(12)

        # Header
        hdr = QHBoxLayout()
        title = QLabel("הגדרות YosTranslate")
        title.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        title.setStyleSheet("color: #F8FAFC;")
        btn_close_x = QPushButton("✕")
        btn_close_x.setFixedSize(30, 30)
        btn_close_x.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_close_x.setStyleSheet(
            "QPushButton { background: #232A38; color: #CBD5E1; border: none; border-radius: 15px; font-weight: bold; }"
            "QPushButton:hover { background: #E11D48; color: #FFFFFF; }"
        )
        btn_close_x.clicked.connect(self.close)
        hdr.addWidget(title)
        hdr.addStretch()
        hdr.addWidget(btn_close_x)
        root.addLayout(hdr)

        root.addWidget(self._divider())

        # Section 1: Border Glow & Color
        root.addWidget(self._section_label("אור ומסגרת סביב התרגום"))
        b_row = QHBoxLayout()
        b_row.setSpacing(6)
        self._border_btns: dict[str, QPushButton] = {}
        for mode_id, lbl in [("rainbow", "צבעוני (ברירת מחדל)"), ("solid", "צבע אחיד"), ("none", "ללא אור")]:
            b = QPushButton(lbl)
            b.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
            b.clicked.connect(lambda _c=False, m=mode_id: self._set_border_mode(m))
            self._border_btns[mode_id] = b
            b_row.addWidget(b)
        root.addLayout(b_row)

        c_row = QHBoxLayout()
        c_row.setSpacing(8)
        c_lbl = QLabel("בחירת צבע אחיד:")
        c_lbl.setStyleSheet("color: #94A3B8; font-size: 12px;")
        c_row.addWidget(c_lbl)
        self._color_btns: dict[str, QPushButton] = {}
        for hex_c, name in SOLID_PALETTE:
            cb = QPushButton()
            cb.setFixedSize(24, 24)
            cb.setToolTip(name)
            cb.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
            cb.clicked.connect(lambda _c=False, hx=hex_c: self._set_solid_color(hx))
            self._color_btns[hex_c] = cb
            c_row.addWidget(cb)
        c_row.addStretch()
        root.addLayout(c_row)

        root.addWidget(self._divider())

        # Section 2: Translation Engine
        eng_hdr = QHBoxLayout()
        eng_hdr.addWidget(self._section_label("מנוע תרגום"))
        eng_hdr.addStretch()
        if self._has_google:
            btn_rst = QPushButton("איפוס לברירת מחדל")
            btn_rst.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
            btn_rst.setStyleSheet(
                "QPushButton { background: transparent; color: #2DD4BF; border: none; font-size: 11px; text-decoration: underline; }"
                "QPushButton:hover { color: #5EEAD4; }"
            )
            btn_rst.clicked.connect(lambda: self._set_engine("auto"))
            eng_hdr.addWidget(btn_rst)
        root.addLayout(eng_hdr)

        self._engine_btns: dict[str, QPushButton] = {}
        if self._has_google:
            e_row = QHBoxLayout()
            e_row.setSpacing(6)
            for eid, lbl in [
                ("auto", "אונליין + גיבוי"),
                ("online_only", "אונליין בלבד"),
                ("offline_only", "תמיד אופליין"),
            ]:
                eb = QPushButton(lbl)
                eb.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
                eb.clicked.connect(lambda _c=False, m=eid: self._set_engine(m))
                self._engine_btns[eid] = eb
                e_row.addWidget(eb)
            root.addLayout(e_row)
        else:
            locked_box = QFrame()
            locked_box.setMinimumHeight(64)
            locked_box.setStyleSheet(
                "QFrame { background: #1E2431; border: 1px solid #2D3648; border-radius: 12px; }"
            )
            lb_lay = QVBoxLayout(locked_box)
            lb_lay.setContentsMargins(14, 10, 14, 10)
            lb_lay.setSpacing(5)
            l1 = QLabel("מנוע פעיל: מודל מקומי אופליין בלבד (NLLB-200)")
            l1.setStyleSheet("color: #CBD5E1; font-size: 12px; font-weight: bold; border: none;")
            l2 = QLabel(
                f'אין לך את הגרסה המתאימה — להורדת גרסת אונליין: '
                f'<a href="{WEBSITE_URL}" style="color:#2DD4BF; font-weight:bold;">כאן</a>'
            )
            l2.setWordWrap(True)
            l2.setOpenExternalLinks(False)
            l2.linkActivated.connect(lambda url: webbrowser.open(url))
            l2.setStyleSheet("color: #94A3B8; font-size: 11.5px; border: none;")
            lb_lay.addWidget(l1)
            lb_lay.addWidget(l2)
            root.addWidget(locked_box)

        root.addWidget(self._divider())

        # Section 3: Hotkey Selector
        root.addWidget(self._section_label("צמד מקשים להפעלה / כיבוי"))
        hk_row = QHBoxLayout()
        hk_row.setSpacing(6)
        self._hotkey_btns: dict[str, QPushButton] = {}
        for hid, hlabel in HOTKEY_LABELS.items():
            hb = QPushButton(hlabel)
            hb.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
            hb.clicked.connect(lambda _c=False, k=hid: self._set_hotkey(k))
            self._hotkey_btns[hid] = hb
            hk_row.addWidget(hb)
        root.addLayout(hk_row)

        root.addWidget(self._divider())

        # Section 4: Animated Toggle Switches
        root.addWidget(self._section_label("העדפות מהירות והפעלה"))
        self._toggles: dict[str, ToggleSwitch] = {}
        toggle_defs = [
            ("region_mode", "בקש סימון ריבוע מותאם אישית בכל הפעלה"),
            ("match_bold", "הדגשת כותרות (Bold) תואמת למקור"),
            ("high_fps_scroll", "גלילה סופר-חלקה 60FPS בזמן אמת"),
            ("auto_startup", "הפעלה אוטומטית עם הדלקת Windows"),
        ]
        for key, label_txt in toggle_defs:
            row = QHBoxLayout()
            lbl = QLabel(label_txt)
            lbl.setStyleSheet("color: #E2E8F0; font-size: 12.5px;")
            sw = ToggleSwitch(bool(self._settings.get(key, False)))
            sw.toggled.connect(lambda val, k=key: self._set_toggle(k, val))
            self._toggles[key] = sw
            row.addWidget(lbl)
            row.addStretch()
            row.addWidget(sw)
            root.addLayout(row)

        root.addStretch()

        # Footer Actions
        foot = QHBoxLayout()
        self._btn_cache = QPushButton("נקה זיכרון מטמון")
        self._btn_cache.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self._btn_cache.setStyleSheet(
            "QPushButton { background: #222938; color: #CBD5E1; border: 1px solid #334155; border-radius: 10px; padding: 8px 14px; font-size: 12px; }"
            "QPushButton:hover { background: #2E374B; }"
        )
        self._btn_cache.clicked.connect(self._on_clear_cache)

        btn_done = QPushButton("שמור וסגור")
        btn_done.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_done.setStyleSheet(
            "QPushButton { background: #14B8A6; color: #09111A; border: none; border-radius: 10px; padding: 8px 22px; font-size: 13px; font-weight: bold; }"
            "QPushButton:hover { background: #2DD4BF; }"
        )
        btn_done.clicked.connect(self.close)

        foot.addWidget(self._btn_cache)
        foot.addStretch()
        foot.addWidget(btn_done)
        root.addLayout(foot)

    @staticmethod
    def _section_label(text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        lbl.setStyleSheet("color: #E2E8F0;")
        return lbl

    @staticmethod
    def _divider() -> QFrame:
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("background-color: #262E3D; max-height: 1px; border: none;")
        return line

    def _pill_style(self, active: bool) -> str:
        if active:
            return (
                "QPushButton { background: #14B8A6; color: #09111A; border: 1px solid #2DD4BF; "
                "border-radius: 10px; padding: 6px 8px; font-size: 12px; font-weight: bold; }"
            )
        return (
            "QPushButton { background: #1E2431; color: #CBD5E1; border: 1px solid #334155; "
            "border-radius: 10px; padding: 6px 8px; font-size: 12px; }"
            "QPushButton:hover { background: #293142; }"
        )

    def _refresh_styles(self) -> None:
        bmode = self._settings.get("border_mode", "rainbow")
        for mid, btn in self._border_btns.items():
            btn.setStyleSheet(self._pill_style(mid == bmode))

        cur_color = str(self._settings.get("border_color", "#00F5D4")).upper()
        for hx, btn in self._color_btns.items():
            selected = (bmode == "solid" and hx.upper() == cur_color)
            ring = "2.5px solid #FFFFFF" if selected else "1px solid #334155"
            btn.setStyleSheet(
                f"QPushButton {{ background: {hx}; border: {ring}; border-radius: 12px; }}"
            )

        emode = self._settings.get("engine_mode", "auto")
        for eid, btn in self._engine_btns.items():
            btn.setStyleSheet(self._pill_style(eid == emode))

        hk = self._settings.get("hotkey", "rctrl+left")
        for hid, btn in self._hotkey_btns.items():
            btn.setStyleSheet(self._pill_style(hid == hk))

        for k, sw in self._toggles.items():
            sw.setChecked(bool(self._settings.get(k, False)))

    def sync_settings(self, settings: dict) -> None:
        self._settings = dict(settings)
        self._refresh_styles()

    def _emit_update(self) -> None:
        self._refresh_styles()
        self.settings_changed.emit(dict(self._settings))

    def _set_border_mode(self, mode: str) -> None:
        self._settings["border_mode"] = mode
        self._emit_update()

    def _set_solid_color(self, hex_c: str) -> None:
        self._settings["border_mode"] = "solid"
        self._settings["border_color"] = hex_c
        self._emit_update()

    def _set_engine(self, mode: str) -> None:
        self._settings["engine_mode"] = mode
        self._emit_update()

    def _set_hotkey(self, hid: str) -> None:
        self._settings["hotkey"] = hid
        self._emit_update()

    def _set_toggle(self, key: str, val: bool) -> None:
        self._settings[key] = bool(val)
        self._emit_update()

    def _on_clear_cache(self) -> None:
        self.clear_cache_requested.emit()
        self._btn_cache.setText("נוקה בהצלחה ✓")
