"""Renders crisp, realistic high-DPI English and Hebrew app screenshots for the 3D Blender guide GIF."""

from __future__ import annotations

from pathlib import Path
import sys

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QImage, QLinearGradient, QPainter, QPen
from PyQt6.QtWidgets import QApplication

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


def render_app_screen(translated: bool, out_path: Path) -> None:
    w, h = 1280, 760
    img = QImage(w, h, QImage.Format.Format_RGBA8888)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

    # Clean real-world light-gray/white SaaS web app look (so English -> Hebrew in-place boxes pop naturally)
    p.fillRect(0, 0, w, h, QColor("#F3F6FA"))

    # Left Sidebar
    p.setBrush(QColor("#FFFFFF"))
    p.setPen(QPen(QColor("#DCE3EC"), 1.5))
    p.drawRect(0, 0, 260, h)

    # Brand in sidebar
    p.setBrush(QColor("#0F172A"))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(QRectF(24, 24, 34, 34), 9, 9)
    p.setPen(QColor("#14D8C4"))
    p.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
    p.drawText(QRectF(24, 24, 34, 34), Qt.AlignmentFlag.AlignCenter, "C")

    p.setPen(QColor("#0F172A"))
    p.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
    p.drawText(QRectF(70, 24, 170, 34), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, "CloudDesk Studio")

    nav_items = [
        ("Overview", "סקירה כללית", True),
        ("Deployments", "פריסות מערכת", False),
        ("Analytics", "נתוני שימוש", False),
        ("Environment", "משתני סביבה", False),
        ("Team Access", "הרשאות צוות", False),
        ("Billing", "חיובים וחשבוניות", False),
        ("Settings", "הגדרות חשבון", False),
    ]
    for idx, (en, he, active) in enumerate(nav_items):
        ry = 86 + idx * 48
        r = QRectF(16, ry, 228, 38)
        if active:
            p.setBrush(QColor("#E8F6F8"))
            p.setPen(QPen(QColor("#14B8A6"), 1.2))
            p.drawRoundedRect(r, 9, 9)
        elif translated:
            p.setBrush(QColor(20, 216, 196, 18))
            p.setPen(QPen(QColor(20, 184, 166, 70), 1))
            p.drawRoundedRect(r, 9, 9)

        p.setPen(QColor("#0F766E") if active else QColor("#334155"))
        p.setFont(QFont("Segoe UI", 11, QFont.Weight.DemiBold if active else QFont.Weight.Medium))
        txt = he if translated else en
        align = Qt.AlignmentFlag.AlignVCenter | (Qt.AlignmentFlag.AlignRight if translated else Qt.AlignmentFlag.AlignLeft)
        p.drawText(r.adjusted(14, 0, -14, 0), align, txt)

    # Top Header Bar
    p.setBrush(QColor("#FFFFFF"))
    p.setPen(QPen(QColor("#DCE3EC"), 1.5))
    p.drawRect(260, 0, w - 260, 74)

    # Search input
    search_r = QRectF(292, 18, 440, 38)
    p.setBrush(QColor("#F1F5F9"))
    p.setPen(QPen(QColor("#CBD5E1"), 1.2))
    p.drawRoundedRect(search_r, 10, 10)
    p.setPen(QColor("#64748B"))
    p.setFont(QFont("Segoe UI", 11))
    s_txt = "חיפוש פריסות, יומני מערכת או דומיינים..." if translated else "Search deployments, logs, or domains..."
    p.drawText(search_r.adjusted(14, 0, -14, 0), Qt.AlignmentFlag.AlignVCenter | (Qt.AlignmentFlag.AlignRight if translated else Qt.AlignmentFlag.AlignLeft), s_txt)

    # Primary Action Button in top bar
    btn_r = QRectF(w - 208, 18, 176, 38)
    p.setBrush(QColor("#0F172A"))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(btn_r, 10, 10)
    p.setPen(QColor("#FFFFFF"))
    p.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
    p.drawText(btn_r, Qt.AlignmentFlag.AlignCenter, "פרוס גרסה חדשה" if translated else "New Deployment")

    # Main Title
    title_r = QRectF(292, 98, 956, 44)
    p.setPen(QColor("#0F172A"))
    p.setFont(QFont("Segoe UI", 22, QFont.Weight.Bold))
    p.drawText(
        title_r,
        Qt.AlignmentFlag.AlignVCenter | (Qt.AlignmentFlag.AlignRight if translated else Qt.AlignmentFlag.AlignLeft),
        "סקירת סביבת ייצור ומצב השרתים" if translated else "Production Workspace & Service Health",
    )

    # 3 Metric Cards
    metrics = [
        ("Daily Requests", "בקשות יומיות", "142,810", "+14% vs last week", "+14% מהשבוע שעבר"),
        ("Median Latency", "זמן תגובה ממוצע", "19 ms", "Edge nodes active", "צמתי קצה פעילים"),
        ("Build Success", "אחוז הצלחת בנייה", "99.4%", "Zero critical alerts", "אפס התראות קריטיות"),
    ]
    card_w = 304
    for idx, (m_en, m_he, val, sub_en, sub_he) in enumerate(metrics):
        cx = 292 + idx * (card_w + 22)
        cr = QRectF(cx, 160, card_w, 134)
        p.setBrush(QColor("#FFFFFF"))
        p.setPen(QPen(QColor("#DCE3EC"), 1.5))
        p.drawRoundedRect(cr, 14, 14)

        lbl_r = QRectF(cx + 18, 178, card_w - 36, 24)
        if translated:
            p.setBrush(QColor(20, 216, 196, 26))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRoundedRect(lbl_r, 6, 6)
        p.setPen(QColor("#475569"))
        p.setFont(QFont("Segoe UI", 11, QFont.Weight.DemiBold))
        p.drawText(lbl_r.adjusted(6, 0, -6, 0), Qt.AlignmentFlag.AlignVCenter | (Qt.AlignmentFlag.AlignRight if translated else Qt.AlignmentFlag.AlignLeft), m_he if translated else m_en)

        p.setPen(QColor("#0F172A"))
        p.setFont(QFont("Segoe UI", 26, QFont.Weight.Bold))
        p.drawText(QRectF(cx + 20, 208, card_w - 40, 42), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, val)

        sub_r = QRectF(cx + 18, 256, card_w - 36, 24)
        p.setPen(QColor("#0D9488"))
        p.setFont(QFont("Segoe UI", 10, QFont.Weight.DemiBold))
        p.drawText(sub_r.adjusted(6, 0, -6, 0), Qt.AlignmentFlag.AlignVCenter | (Qt.AlignmentFlag.AlignRight if translated else Qt.AlignmentFlag.AlignLeft), sub_he if translated else sub_en)

    # Deployments Table Panel
    tbl = QRectF(292, 318, 956, 412)
    p.setBrush(QColor("#FFFFFF"))
    p.setPen(QPen(QColor("#DCE3EC"), 1.5))
    p.drawRoundedRect(tbl, 16, 16)

    p.setPen(QColor("#0F172A"))
    p.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
    p.drawText(
        QRectF(316, 336, 908, 32),
        Qt.AlignmentFlag.AlignVCenter | (Qt.AlignmentFlag.AlignRight if translated else Qt.AlignmentFlag.AlignLeft),
        "היסטוריית פריסות אחרונות" if translated else "Recent Production Deployments",
    )

    rows = [
        ("Update offline neural OCR model path", "עדכון נתיב מודל זיהוי הטקסט האופליין", "Ready", "מוכן", "2m ago", "לפני 2 דק׳"),
        ("Improve scrolling frame rate stability", "שיפור יציבות קצב הפריימים בגלילה", "Ready", "מוכן", "18m ago", "לפני 18 דק׳"),
        ("Add Windows startup shortcut option", "הוספת אפשרות הפעלה אוטומטית בווינדוס", "Verified", "מאומת", "1h ago", "לפני שעה"),
        ("Compress installer payload & assets", "דחיסת חבילת ההתקנה והקבצים הפנימיים", "Ready", "מוכן", "3h ago", "לפני 3 שע׳"),
        ("Configure custom edge cache rules", "הגדרת חוקי שמירת מטמון בשרת הקצה", "Active", "פעיל", "Yesterday", "אתמול"),
    ]
    for r_idx, (en_msg, he_msg, st_en, st_he, tm_en, tm_he) in enumerate(rows):
        ry = 386 + r_idx * 64
        rr = QRectF(314, ry, 912, 52)
        p.setBrush(QColor("#F8FAFC"))
        p.setPen(QPen(QColor("#E2E8F0"), 1))
        p.drawRoundedRect(rr, 10, 10)

        msg_r = QRectF(330, ry + 8, 560, 36)
        if translated:
            p.setBrush(QColor(20, 216, 196, 34))
            p.setPen(QPen(QColor(20, 184, 166, 95), 1))
            p.drawRoundedRect(msg_r, 8, 8)
        p.setPen(QColor("#0F172A"))
        p.setFont(QFont("Segoe UI", 12, QFont.Weight.DemiBold))
        p.drawText(msg_r.adjusted(12, 0, -12, 0), Qt.AlignmentFlag.AlignVCenter | (Qt.AlignmentFlag.AlignRight if translated else Qt.AlignmentFlag.AlignLeft), he_msg if translated else en_msg)

        badge_r = QRectF(920, ry + 11, 110, 30)
        p.setBrush(QColor("#E6FFFA"))
        p.setPen(QPen(QColor("#14B8A6"), 1.2))
        p.drawRoundedRect(badge_r, 15, 15)
        p.setPen(QColor("#0F766E"))
        p.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        p.drawText(badge_r, Qt.AlignmentFlag.AlignCenter, st_he if translated else st_en)

        time_r = QRectF(1050, ry + 11, 156, 30)
        p.setPen(QColor("#64748B"))
        p.setFont(QFont("Segoe UI", 10))
        p.drawText(time_r, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, tm_he if translated else tm_en)

    p.end()
    img.save(str(out_path))


def main() -> int:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    app = QApplication(sys.argv)
    render_app_screen(False, ASSETS_DIR / "screen_en.png")
    render_app_screen(True, ASSETS_DIR / "screen_he.png")
    print("Rendered screen_en.png & screen_he.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
