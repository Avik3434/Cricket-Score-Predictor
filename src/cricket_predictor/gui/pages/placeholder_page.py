"""Temporary page shown until the real page is built. Replaced one page at a time."""
from __future__ import annotations

from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget


class PlaceholderPage(QWidget):
    def __init__(self, title: str, subtitle: str, planned: str, parent=None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 36, 40, 36)
        layout.setSpacing(6)

        heading = QLabel(title)
        heading.setObjectName("PageTitle")
        sub = QLabel(subtitle)
        sub.setObjectName("PageSubtitle")
        layout.addWidget(heading)
        layout.addWidget(sub)
        layout.addSpacing(20)

        card = QFrame()
        card.setObjectName("Card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(24, 20, 24, 20)
        card_title = QLabel("COMING SOON")
        card_title.setObjectName("CardTitle")
        body = QLabel(planned)
        body.setObjectName("CardBody")
        body.setWordWrap(True)
        card_layout.addWidget(card_title)
        card_layout.addWidget(body)
        layout.addWidget(card)

        layout.addStretch(1)