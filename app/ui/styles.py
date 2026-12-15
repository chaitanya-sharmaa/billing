"""Clean, high-contrast, senior-friendly Windows desktop stylesheet with dynamic font scaling."""


def build_stylesheet(font_size: int = 15) -> str:
    """Return QSS stylesheet scaled cleanly around `font_size` (default 15px for easy reading)."""
    fs = max(12, min(20, int(font_size)))
    fs_sm = max(11, fs - 1)
    fs_title = fs + 1
    fs_grand = fs + 11

    return f"""
QMainWindow, QWidget {{
    background-color: #f4f6f9;
    color: #0f172a;
    font-family: "Segoe UI", "Nirmala UI", "Calibri", sans-serif;
    font-size: {fs}px;
}}

QFrame#topBar {{
    background-color: #ffffff;
    border-bottom: 1px solid #cbd5e1;
}}

QFrame#card, QGroupBox {{
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
}}

QGroupBox {{
    margin-top: 14px;
    padding: 14px 12px 10px 12px;
    font-weight: 700;
    color: #0f172a;
}}

QGroupBox::title {{
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    background-color: #ffffff;
}}

QTabWidget::pane {{
    border: 1px solid #cbd5e1;
    background-color: #f4f6f9;
    border-radius: 6px;
    top: -1px;
}}

QTabBar::tab {{
    background-color: #e6ecf3;
    color: #1e293b;
    padding: 10px 18px;
    margin-right: 4px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    font-weight: 700;
}}

QTabBar::tab:selected {{
    background-color: #ffffff;
    color: #1d4ed8;
    border: 1px solid #cbd5e1;
    border-bottom: 3px solid #2563eb;
}}

QTabBar::tab:hover:!selected {{
    background-color: #dbe4ef;
}}

QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {{
    background-color: #ffffff;
    border: 1.5px solid #cbd5e1;
    border-radius: 6px;
    padding: 6px 9px;
    min-height: 22px;
}}

QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
    border: 2px solid #2563eb;
}}

QLineEdit:read-only, QDoubleSpinBox:disabled, QSpinBox:disabled {{
    background-color: #f1f5f9;
    color: #475569;
}}

QPushButton {{
    background-color: #ffffff;
    border: 1.5px solid #cbd5e1;
    border-radius: 6px;
    padding: 7px 14px;
    font-weight: 700;
    color: #0f172a;
}}

QPushButton:hover {{
    background-color: #f1f5f9;
    border-color: #94a3b8;
}}

QPushButton:pressed {{
    background-color: #e2e8f0;
}}

QPushButton#primaryBtn {{
    background-color: #2563eb;
    border: 1.5px solid #1d4ed8;
    color: #ffffff;
}}

QPushButton#primaryBtn:hover {{
    background-color: #1d4ed8;
}}

QPushButton#successBtn {{
    background-color: #059669;
    border: 1.5px solid #047857;
    color: #ffffff;
}}

QPushButton#successBtn:hover {{
    background-color: #047857;
}}

QPushButton#accentBtn {{
    background-color: #ea580c;
    border: 1.5px solid #c2410c;
    color: #ffffff;
}}

QPushButton#accentBtn:hover {{
    background-color: #c2410c;
}}

QPushButton#dangerBtn {{
    background-color: #ffffff;
    border: 1.5px solid #fca5a5;
    color: #b91c1c;
}}

QPushButton#dangerBtn:hover {{
    background-color: #fef2f2;
}}

QTableWidget {{
    background-color: #ffffff;
    gridline-color: #cbd5e1;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    selection-background-color: #dbeafe;
    selection-color: #0f172a;
    font-size: {fs}px;
}}

QHeaderView::section {{
    background-color: #e9eff6;
    color: #0f172a;
    font-weight: 700;
    padding: 7px;
    border: 1px solid #cbd5e1;
    font-size: {fs_sm}px;
}}

QLabel#kpiLabel {{
    background-color: #ffffff;
    border: 1.5px solid #cbd5e1;
    border-radius: 6px;
    padding: 6px 12px;
    font-weight: 700;
    color: #0f172a;
}}

QLabel#savedBadge {{
    background-color: #ecfdf5;
    border: 1px solid #a7f3d0;
    border-radius: 6px;
    padding: 5px 10px;
    color: #065f46;
    font-weight: 700;
    font-size: {fs_sm}px;
}}

QLabel#grandTotalValue {{
    font-size: {fs_grand}px;
    font-weight: 800;
    color: #1d4ed8;
}}

QLabel#wordsBanner {{
    background-color: #eff6ff;
    border: 1px solid #bfdbfe;
    border-radius: 6px;
    padding: 8px 10px;
    font-weight: 700;
    color: #1e3a8a;
    font-size: {fs_sm}px;
}}

QLabel#syncBadge {{
    background-color: #ecfdf5;
    border: 1px solid #a7f3d0;
    border-radius: 5px;
    padding: 4px 10px;
    color: #065f46;
    font-weight: 600;
    font-size: {fs_sm}px;
}}

QCheckBox {{
    spacing: 7px;
    font-size: {fs_title - 1}px;
}}
"""


APP_STYLESHEET = build_stylesheet(15)
