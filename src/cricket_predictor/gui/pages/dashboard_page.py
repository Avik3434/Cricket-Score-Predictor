
"""Professional cricket analytics dashboard."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QFrame, QGridLayout
)
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import (
    QPainter, QPen, QColor, QFont
)


class RingChart(QWidget):

    def __init__(self, value, center_text, color, parent=None):
        super().__init__(parent)

        self.value = max(0.0, min(1.0, value))
        self.center_text = center_text
        self.color = QColor(color)

        self.setFixedSize(135, 135)

    def paintEvent(self, event):

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(13, 13, 109, 109)

        background_pen = QPen(QColor("#2B3B55"), 10)
        background_pen.setCapStyle(Qt.PenCapStyle.RoundCap)

        painter.setPen(background_pen)
        painter.drawArc(rect, 0, 360 * 16)

        progress_pen = QPen(self.color, 10)
        progress_pen.setCapStyle(Qt.PenCapStyle.RoundCap)

        painter.setPen(progress_pen)
        painter.drawArc(
            rect,
            90 * 16,
            -int(self.value * 360 * 16)
        )

        painter.setPen(QColor("#F1F5F9"))

        font = QFont("Segoe UI", 17)
        font.setBold(True)
        painter.setFont(font)

        painter.drawText(
            self.rect(),
            Qt.AlignmentFlag.AlignCenter,
            self.center_text
        )

        painter.end()


class DashboardPage(QWidget):

    def __init__(self):
        super().__init__()
        self.setup_ui()

    def setup_ui(self):

        self.setStyleSheet("""
            QWidget {
                color: #F1F5F9;
                font-family: Segoe UI;
            }

            QFrame#MetricCard, QFrame#ChartCard,
            QFrame#ModelCard {
                background-color: #1B2940;
                border: 1px solid #2B3B55;
                border-radius: 14px;
            }
        """)

        main = QVBoxLayout(self)
        main.setContentsMargins(30, 25, 30, 25)
        main.setSpacing(17)

        # Subtitle and model status
        header = QHBoxLayout()

        subtitle = QLabel(
            "Your cricket prediction system at a glance."
        )
        subtitle.setStyleSheet(
            "font-size: 12px; color: #94A3B8;"
        )

        status = QLabel("●  ODI MODEL ACTIVE")
        status.setStyleSheet("""
            background-color: #173C3A;
            color: #22D3A6;
            border-radius: 9px;
            padding: 10px 13px;
            font-size: 10px;
            font-weight: bold;
        """)

        header.addWidget(subtitle)
        header.addStretch()
        header.addWidget(status)

        main.addLayout(header)

        # Statistics cards
        stats_grid = QGridLayout()
        stats_grid.setSpacing(13)

        stats = [
            ("TOTAL MATCHES", "2,637", "Men's ODI matches", "#4F8CFF"),
            ("DATA RECORDS", "121,117", "Processed snapshots", "#A78BFA"),
            ("BALL RECORDS", "1.39M", "Delivery records", "#22D3A6"),
            ("TEST MAE", "34.43", "Average error in runs", "#FBBF24"),
        ]

        for index, (name, value, description, accent) in enumerate(stats):

            card = QFrame()
            card.setObjectName("MetricCard")

            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(16, 14, 16, 14)
            card_layout.setSpacing(7)

            name_label = QLabel(name)
            name_label.setStyleSheet(
                f"color: {accent}; font-size: 10px; "
                "font-weight: bold; letter-spacing: 1px;"
            )

            value_label = QLabel(value)
            value_label.setStyleSheet(
                "font-size: 25px; font-weight: bold;"
            )

            desc_label = QLabel(description)
            desc_label.setStyleSheet(
                "font-size: 10px; color: #94A3B8;"
            )

            card_layout.addWidget(name_label)
            card_layout.addWidget(value_label)
            card_layout.addWidget(desc_label)

            stats_grid.addWidget(card, 0, index)

        main.addLayout(stats_grid)

        # Circular charts
        chart_heading = QLabel("MODEL PERFORMANCE")
        chart_heading.setStyleSheet("""
            font-size: 13px;
            font-weight: bold;
            letter-spacing: 1px;
            color: #CBD5E1;
        """)

        main.addWidget(chart_heading)

        chart_grid = QGridLayout()
        chart_grid.setSpacing(13)

        charts = [
            (
                0.559, "0.559", "#4F8CFF",
                "R² SCORE",
                "Test-set model score"
            ),
            (
                0.307, "30.7%", "#A78BFA",
                "MAE REDUCTION",
                "Improvement over baseline"
            ),
            (
                0.763, "76.3%", "#22D3A6",
                "INTERVAL COVERAGE",
                "Test prediction intervals"
            ),
        ]

        for index, (value, text, color, name, description) in enumerate(charts):

            card = QFrame()
            card.setObjectName("ChartCard")

            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(12, 12, 12, 12)
            card_layout.setSpacing(5)

            ring = RingChart(value, text, color)

            name_label = QLabel(name)
            name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            name_label.setStyleSheet("""
                font-size: 11px;
                font-weight: bold;
                color: #CBD5E1;
            """)

            description_label = QLabel(description)
            description_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            description_label.setStyleSheet("""
                font-size: 10px;
                color: #94A3B8;
            """)

            card_layout.addWidget(
                ring, 0, Qt.AlignmentFlag.AlignCenter
            )
            card_layout.addWidget(name_label)
            card_layout.addWidget(description_label)

            chart_grid.addWidget(card, 0, index)

        main.addLayout(chart_grid)

        # Model information
        model_card = QFrame()
        model_card.setObjectName("ModelCard")

        model_layout = QHBoxLayout(model_card)
        model_layout.setContentsMargins(20, 15, 20, 15)

        model_info = QVBoxLayout()
        model_info.setSpacing(5)

        model_title = QLabel("CURRENT PREDICTION ENGINE")
        model_title.setStyleSheet("""
            font-size: 10px;
            font-weight: bold;
            color: #4F8CFF;
            letter-spacing: 1px;
        """)

        model_name = QLabel("Random Forest Regressor")
        model_name.setStyleSheet(
            "font-size: 18px; font-weight: bold;"
        )

        model_description = QLabel(
            "Men's ODI  |  1,845 training matches  |  "
            "396 validation matches  |  396 test matches"
        )
        model_description.setStyleSheet(
            "font-size: 10px; color: #94A3B8;"
        )

        model_info.addWidget(model_title)
        model_info.addWidget(model_name)
        model_info.addWidget(model_description)

        model_layout.addLayout(model_info)
        model_layout.addStretch()

        model_badge = QLabel("●  TRAINED")
        model_badge.setStyleSheet("""
            color: #22D3A6;
            background-color: #173C3A;
            border-radius: 8px;
            padding: 9px 12px;
            font-size: 10px;
            font-weight: bold;
        """)

        model_layout.addWidget(model_badge)

        main.addWidget(model_card)
        main.addStretch()
