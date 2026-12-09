
"""Midnight Sports Analytics theme."""

COLORS = {
    "bg": "#101827",
    "sidebar": "#0B1220",
    "card": "#1B2940",
    "border": "#2B3B55",
    "text": "#F1F5F9",
    "muted": "#94A3B8",
    "accent": "#4F8CFF",
    "accent_soft": "#233B63",
    "violet": "#A78BFA",
    "mint": "#22D3A6",
    "danger": "#FB7185",
}

FONT_FAMILY = "Segoe UI"


def build_stylesheet() -> str:
    c = COLORS

    return f"""
    * {{
        font-family: "{FONT_FAMILY}";
        color: {c['text']};
    }}

    QMainWindow, QWidget#Root, QStackedWidget {{
        background-color: {c['bg']};
    }}

    QLabel {{
        background: transparent;
    }}

    /* Sidebar */
    QFrame#Sidebar {{
        background-color: {c['sidebar']};
        border-right: 1px solid {c['border']};
    }}

    QLabel#BrandTitle {{
        color: {c['accent']};
        font-size: 24px;
        font-weight: 900;
        letter-spacing: 3px;
    }}

    QLabel#BrandSubtitle {{
        color: {c['muted']};
        font-size: 10px;
        letter-spacing: 3px;
    }}

    QLabel#SidebarFooter {{
        color: {c['muted']};
        font-size: 11px;
    }}

    QPushButton#NavButton {{
        background-color: transparent;
        color: {c['muted']};
        text-align: left;
        padding: 12px 14px;
        border: none;
        border-radius: 9px;
        font-size: 13px;
        font-weight: 600;
    }}

    QPushButton#NavButton:hover {{
        background-color: {c['accent_soft']};
        color: white;
    }}

    QPushButton#NavButton:checked {{
        background-color: {c['accent_soft']};
        color: {c['accent']};
        border-left: 3px solid {c['accent']};
    }}

    /* Page headings */
    QLabel#PageTitle {{
        font-size: 28px;
        font-weight: 700;
    }}

    QLabel#PageSubtitle {{
        color: {c['muted']};
        font-size: 13px;
    }}

    /* Cards */
    QFrame#Card {{
        background-color: {c['card']};
        border: 1px solid {c['border']};
        border-radius: 14px;
    }}

    QLabel#CardTitle {{
        color: {c['accent']};
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 1px;
    }}

    QLabel#CardBody {{
        color: {c['muted']};
        font-size: 13px;
    }}

    /* Inputs */
    QComboBox, QSpinBox, QDoubleSpinBox {{
        background-color: {c['sidebar']};
        border: 1px solid {c['border']};
        border-radius: 7px;
        padding: 9px;
        color: {c['text']};
    }}

    QPushButton {{
        background-color: {c['accent']};
        color: white;
        border: none;
        border-radius: 8px;
        padding: 11px 16px;
        font-weight: bold;
    }}

    QPushButton:hover {{
        background-color: #6BA0FF;
    }}
    """
