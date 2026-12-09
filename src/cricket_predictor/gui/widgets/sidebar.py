
"""Premium sidebar for Cricket Score Predictor."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QLabel,
    QPushButton,
    QVBoxLayout,
)


class Sidebar(QFrame):
    page_requested = Signal(int)

    def __init__(self, titles: list[str], parent=None) -> None:
        super().__init__(parent)

        self.setObjectName("Sidebar")
        self.setFixedWidth(250)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 28, 18, 18)
        layout.setSpacing(8)

        # Brand
        brand = QLabel("CRICKET")
        brand.setStyleSheet("""
            color: #4F8CFF;
            font-size: 25px;
            font-weight: 900;
            letter-spacing: 3px;
        """)

        tagline = QLabel("SCORE PREDICTOR")
        tagline.setStyleSheet("""
            color: #94A3B8;
            font-size: 10px;
            letter-spacing: 3px;
        """)

        layout.addWidget(brand)
        layout.addWidget(tagline)
        layout.addSpacing(35)

        # Navigation heading
        section = QLabel("MAIN MENU")
        section.setStyleSheet("""
            color: #64748B;
            font-size: 10px;
            font-weight: bold;
            letter-spacing: 2px;
            padding-left: 10px;
        """)

        layout.addWidget(section)
        layout.addSpacing(10)

        icons = {
            "Dashboard": "◉",
            "Score Predictor": "◎",
            "Prediction Analysis": "◈",
            "Model Performance": "▥",
            "Dataset Explorer": "▤",
        }

        self._group = QButtonGroup(self)
        self._group.setExclusive(True)

        for index, title in enumerate(titles):
            icon = icons.get(title, "●")

            button = QPushButton(f"   {icon}     {title}")
            button.setObjectName("NavButton")
            button.setCheckable(True)
            button.setMinimumHeight(48)
            button.setCursor(Qt.CursorShape.PointingHandCursor)

            button.setStyleSheet("""
                QPushButton {
                    background-color: transparent;
                    color: #94A3B8;
                    text-align: left;
                    padding: 12px 14px;
                    border: none;
                    border-radius: 9px;
                    font-size: 13px;
                    font-weight: 600;
                }

                QPushButton:hover {
                    background-color: #233B63;
                    color: #FFFFFF;
                }

                QPushButton:checked {
                    background-color: #233B63;
                    color: #4F8CFF;
                    border-left: 3px solid #4F8CFF;
                }
            """)

            self._group.addButton(button, index)
            layout.addWidget(button)

        self._group.idClicked.connect(self.page_requested)

        layout.addStretch(1)

        # Footer separator
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setStyleSheet("""
            color: #2B3B55;
            background-color: #2B3B55;
            max-height: 1px;
        """)

        layout.addWidget(separator)
        layout.addSpacing(12)

        # Model information
        model_label = QLabel("ACTIVE MODEL")
        model_label.setStyleSheet("""
            color: #64748B;
            font-size: 10px;
            font-weight: bold;
            letter-spacing: 2px;
        """)

        model_name = QLabel("●  Random Forest · ODI")
        model_name.setStyleSheet("""
            color: #22D3A6;
            font-size: 11px;
            font-weight: bold;
        """)

        footer = QLabel("CRICKET SCORE PREDICTOR  ·  v0.1")
        footer.setStyleSheet("""
            color: #64748B;
            font-size: 9px;
        """)

        layout.addWidget(model_label)
        layout.addWidget(model_name)
        layout.addSpacing(12)
        layout.addWidget(footer)

    def select(self, index: int) -> None:
        """Highlight the selected navigation button."""

        button = self._group.button(index)

        if button is not None:
            button.setChecked(True)
