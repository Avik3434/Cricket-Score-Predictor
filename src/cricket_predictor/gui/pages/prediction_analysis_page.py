
from __future__ import annotations

import math
from html import escape

from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import (
    QPainter,
    QPen,
    QColor,
    QFont,
    QPainterPath,
    QLinearGradient,
    QPolygonF,
)
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QFrame,
    QSizePolicy,
    QComboBox,
    QListView,
)

from cricket_predictor.gui.services.data_service import DataService


class ScoreProgressChart(QWidget):
    """Real ODI score progression with wicket and milestone markers."""

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setMinimumHeight(270)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )

        self.overs = []
        self.scores = []
        self.wicket_overs = []

    def set_data(self, progression, wicket_overs=None):
        self.overs = progression["overs"].astype(float).tolist()
        self.scores = progression["score"].astype(float).tolist()
        self.wicket_overs = wicket_overs or []
        self.update()

    def _score_at_over(self, target_over):
        """Interpolate the score at a given over position."""

        if not self.overs:
            return 0.0

        if target_over <= self.overs[0]:
            return self.scores[0]

        for i in range(1, len(self.overs)):
            if self.overs[i] >= target_over:
                previous_over = self.overs[i - 1]
                current_over = self.overs[i]

                previous_score = self.scores[i - 1]
                current_score = self.scores[i]

                distance = current_over - previous_over

                if distance == 0:
                    return current_score

                fraction = (
                    (target_over - previous_over) / distance
                )

                return (
                    previous_score
                    + fraction * (current_score - previous_score)
                )

        return self.scores[-1]

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        painter.fillRect(self.rect(), QColor("#111C2E"))

        if not self.overs or not self.scores:
            painter.setPen(QColor("#94A3B8"))
            painter.drawText(
                self.rect(),
                Qt.AlignmentFlag.AlignCenter,
                "No score progression available",
            )
            painter.end()
            return

        area = self.rect().adjusted(55, 28, -24, -42)

        if area.width() <= 0 or area.height() <= 0:
            painter.end()
            return

        left = area.left()
        right = area.right()
        top = area.top()
        bottom = area.bottom()

        max_over = 50
        final_score = max(self.scores)
        max_score = max(50, math.ceil(final_score / 50) * 50)
        max_score += 50

        def point_for(over, score):
            x = left + (over / max_over) * area.width()
            y = bottom - (score / max_score) * area.height()
            return QPointF(x, y)

        # Powerplay zone.
        painter.fillRect(
            int(left),
            int(top),
            int(area.width() * 10 / 50),
            int(area.height()),
            QColor(59, 130, 246, 25),
        )

        # Middle overs zone.
        painter.fillRect(
            int(left + area.width() * 10 / 50),
            int(top),
            int(area.width() * 30 / 50),
            int(area.height()),
            QColor(34, 211, 166, 12),
        )

        # Death overs zone.
        painter.fillRect(
            int(left + area.width() * 40 / 50),
            int(top),
            int(area.width() * 10 / 50),
            int(area.height()),
            QColor(167, 139, 250, 25),
        )

        # Grid and Y-axis labels.
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QPen(QColor("#344761"), 1))

        score_step = max(10, math.ceil(max_score / 7 / 10) * 10)

        for score in range(0, max_score + 1, score_step):
            y = bottom - (score / max_score) * area.height()

            painter.drawLine(
                int(left), int(y), int(right), int(y)
            )

            painter.setPen(QColor("#A8B7CC"))
            painter.drawText(8, int(y) + 4, str(score))
            painter.setPen(QPen(QColor("#344761"), 1))

        # X-axis labels.
        for over in range(0, 51, 10):
            x = left + (over / 50) * area.width()

            painter.drawLine(
                int(x), int(top), int(x), int(bottom)
            )

            painter.setPen(QColor("#A8B7CC"))
            painter.drawText(
                int(x) - 10,
                int(bottom) + 22,
                str(over),
            )
            painter.setPen(QPen(QColor("#344761"), 1))

        points = [
            point_for(over, score)
            for over, score in zip(self.overs, self.scores)
        ]

        # Smooth score curve.
        curve = QPainterPath()
        curve.moveTo(points[0])

        for i in range(1, len(points)):
            previous = points[i - 1]
            current = points[i]

            midpoint_x = (previous.x() + current.x()) / 2

            curve.cubicTo(
                midpoint_x,
                previous.y(),
                midpoint_x,
                current.y(),
                current.x(),
                current.y(),
            )

        # Gradient fill beneath the curve.
        fill_path = QPainterPath(curve)
        fill_path.lineTo(points[-1].x(), bottom)
        fill_path.lineTo(points[0].x(), bottom)
        fill_path.closeSubpath()

        gradient = QLinearGradient(0, top, 0, bottom)
        gradient.setColorAt(0, QColor(56, 189, 248, 95))
        gradient.setColorAt(1, QColor(56, 189, 248, 5))

        painter.fillPath(fill_path, gradient)

        # Soft glow.
        painter.setPen(
            QPen(
                QColor(56, 189, 248, 65),
                10,
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap,
                Qt.PenJoinStyle.RoundJoin,
            )
        )
        painter.drawPath(curve)

        # Main score line.
        painter.setPen(
            QPen(
                QColor("#38BDF8"),
                3,
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap,
                Qt.PenJoinStyle.RoundJoin,
            )
        )
        painter.drawPath(curve)

        # Score milestones: 50, 100, 150, 200.
        milestones = [50, 100, 150, 200]

        for milestone in milestones:
            if final_score < milestone:
                continue

            milestone_index = next(
                (
                    i for i, score in enumerate(self.scores)
                    if score >= milestone
                ),
                None,
            )

            if milestone_index is None:
                continue

            milestone_point = point_for(
                self.overs[milestone_index],
                self.scores[milestone_index],
            )

            painter.setPen(QPen(QColor("#FBBF24"), 2))
            painter.setBrush(QColor("#FBBF24"))
            painter.drawEllipse(milestone_point, 4, 4)

            painter.setFont(
                QFont("Segoe UI", 8, QFont.Weight.Bold)
            )
            painter.setPen(QColor("#FBBF24"))

            painter.drawText(
                int(milestone_point.x()) - 13,
                int(milestone_point.y()) - 10,
                str(milestone),
            )

        # Wicket markers from actual delivery data.
        for wicket_over in self.wicket_overs:
            if wicket_over < 0 or wicket_over > 50:
                continue

            wicket_score = self._score_at_over(wicket_over)
            wicket_point = point_for(
                wicket_over,
                wicket_score,
            )

            # Red circular marker.
            painter.setPen(QPen(QColor("#FFFFFF"), 1))
            painter.setBrush(QColor("#FB4B64"))
            painter.drawEllipse(wicket_point, 5, 5)

            # White W inside the marker.
            painter.setPen(QColor("#FFFFFF"))
            painter.setFont(
                QFont("Segoe UI", 6, QFont.Weight.Bold)
            )
            painter.drawText(
                int(wicket_point.x()) - 3,
                int(wicket_point.y()) + 2,
                "W",
            )

        # Final score marker.
        final_point = points[-1]

        painter.setPen(QPen(QColor("#22D3A6"), 3))
        painter.setBrush(QColor("#111C2E"))
        painter.drawEllipse(final_point, 6, 6)

        # Final score label.
        painter.setPen(QColor("#22D3A6"))
        painter.setFont(
            QFont("Segoe UI", 9, QFont.Weight.Bold)
        )
        painter.drawText(
            int(final_point.x()) - 18,
            int(final_point.y()) - 13,
            str(int(self.scores[-1])),
        )

        # Axis title.
        painter.setPen(QColor("#A8B7CC"))
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(
            int(left + area.width() / 2 - 22),
            self.height() - 7,
            "OVERS",
        )

        painter.end()


class AnalysisCard(QFrame):

    def __init__(self, title, value, subtitle, accent):
        super().__init__()

        self.setObjectName("AnalysisCard")
        self.setMinimumHeight(112)

        self.setStyleSheet(f"""
            QFrame#AnalysisCard {{
                background-color: #1B2940;
                border: 1px solid #30435F;
                border-top: 3px solid {accent};
                border-radius: 12px;
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(17, 13, 17, 13)
        layout.setSpacing(6)

        self.title_label = QLabel(title)
        self.title_label.setStyleSheet(
            f"color: {accent}; font-size: 9pt; font-weight: 700;"
            "border: none;"
        )

        self.value_label = QLabel(value)
        self.value_label.setStyleSheet(
            "color: #F8FAFC; font-size: 23pt; font-weight: 800;"
            "border: none;"
        )

        self.subtitle_label = QLabel(subtitle)
        self.subtitle_label.setStyleSheet(
            "color: #A8B7CC; font-size: 8pt; border: none;"
        )

        layout.addWidget(self.title_label)
        layout.addWidget(self.value_label)
        layout.addWidget(self.subtitle_label)

    def update_value(self, value, subtitle):
        self.value_label.setText(str(value))
        self.subtitle_label.setText(subtitle)


class PredictionAnalysisPage(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.service = DataService()

        self.setStyleSheet("""
            QWidget {
                color: #F1F5F9;
                font-family: "Segoe UI";
            }

            QFrame#Panel {
                background-color: #1B2940;
                border: 1px solid #30435F;
                border-radius: 13px;
            }

            QComboBox {
                background-color: #111C2E;
                color: #F1F5F9;
                border: 1px solid #405675;
                border-radius: 7px;
                padding: 8px 12px;
                min-width: 130px;
                font-size: 9pt;
            }

            QComboBox:hover {
                border: 1px solid #38BDF8;
            }

            QComboBox::drop-down {
                border: none;
                width: 25px;
            }

            QComboBox QAbstractItemView {
                background-color: #111C2E;
                color: #F1F5F9;
                selection-background-color: #315B99;
                selection-color: white;
                border: 1px solid #405675;
                outline: none;
            }
        """)

        self._build_ui()
        self._load_matches()

    def _build_ui(self):

        root = QVBoxLayout(self)
        root.setContentsMargins(26, 18, 26, 22)
        root.setSpacing(14)

        subtitle = QLabel(
            "Explore real ODI match score progression and statistics."
        )
        subtitle.setStyleSheet(
            "color: #A8B7CC; font-size: 10pt;"
        )

        root.addWidget(subtitle)

        # Match selection panel.
        selection_panel = QFrame()
        selection_panel.setObjectName("Panel")

        selection_layout = QHBoxLayout(selection_panel)
        selection_layout.setContentsMargins(16, 12, 16, 12)
        selection_layout.setSpacing(12)

        match_label = QLabel("SELECT MATCH")
        match_label.setStyleSheet(
            "color: #38BDF8; font-size: 9pt; font-weight: 700;"
        )

        self.match_combo = QComboBox()
        self.match_combo.setView(QListView())
        self.match_combo.setMinimumWidth(180)

        innings_label = QLabel("INNINGS")
        innings_label.setStyleSheet(
            "color: #A78BFA; font-size: 9pt; font-weight: 700;"
        )

        self.innings_combo = QComboBox()
        self.innings_combo.addItem("1st Innings", 1)
        self.innings_combo.addItem("2nd Innings", 2)
        self.innings_combo.setMinimumWidth(140)

        selection_layout.addWidget(match_label)
        selection_layout.addWidget(self.match_combo)
        selection_layout.addSpacing(12)
        selection_layout.addWidget(innings_label)
        selection_layout.addWidget(self.innings_combo)
        selection_layout.addStretch()

        self.status_label = QLabel("Loading match data...")
        self.status_label.setStyleSheet(
            "color: #22D3A6; font-size: 9pt; font-weight: 700;"
        )

        selection_layout.addWidget(self.status_label)

        root.addWidget(selection_panel)

        # Statistic cards.
        stats = QGridLayout()
        stats.setSpacing(14)

        self.score_card = AnalysisCard(
            "FINAL SCORE", "--", "Selected innings", "#38BDF8"
        )

        self.overs_card = AnalysisCard(
            "OVERS COMPLETED", "--", "Legal overs", "#A78BFA"
        )

        self.run_rate_card = AnalysisCard(
            "RUN RATE", "--", "Runs per over", "#22D3A6"
        )

        self.wickets_card = AnalysisCard(
            "WICKETS LOST", "--", "Selected innings", "#FB7185"
        )

        stats.addWidget(self.score_card, 0, 0)
        stats.addWidget(self.overs_card, 0, 1)
        stats.addWidget(self.run_rate_card, 0, 2)
        stats.addWidget(self.wickets_card, 0, 3)

        root.addLayout(stats)

        # Chart panel.
        chart_panel = QFrame()
        chart_panel.setObjectName("Panel")

        chart_layout = QVBoxLayout(chart_panel)
        chart_layout.setContentsMargins(20, 16, 20, 14)
        chart_layout.setSpacing(7)

        chart_heading = QLabel("Score Progression")
        chart_heading.setStyleSheet(
            "color: #F8FAFC; font-size: 14pt; font-weight: 700;"
        )

        self.chart_description = QLabel(
            "Real ball-by-ball score progression."
        )
        self.chart_description.setStyleSheet(
            "color: #A8B7CC; font-size: 9pt;"
        )

        chart_layout.addWidget(chart_heading)
        chart_layout.addWidget(self.chart_description)

        # Chart legend.
        legend = QHBoxLayout()
        legend.setSpacing(14)

        legend_items = [
            ("#38BDF8", "Actual score"),
            ("#FB4B64", "Wicket"),
            ("#FBBF24", "Milestone"),
            ("#3B82F6", "Powerplay"),
            ("#22D3A6", "Middle overs"),
            ("#A78BFA", "Death overs"),
        ]

        for color, text in legend_items:
            item = QHBoxLayout()

            dot = QLabel("●")
            dot.setStyleSheet(
                f"color: {color}; font-size: 11pt;"
            )

            label = QLabel(text)
            label.setStyleSheet(
                "color: #A8B7CC; font-size: 8pt;"
            )

            item.addWidget(dot)
            item.addWidget(label)
            legend.addLayout(item)

        legend.addStretch()
        chart_layout.addLayout(legend)

        self.chart = ScoreProgressChart()
        chart_layout.addWidget(self.chart, 1)

        root.addWidget(chart_panel, 1)

        # Bottom information panels.
        bottom = QHBoxLayout()
        bottom.setSpacing(14)

        comparison = QFrame()
        comparison.setObjectName("Panel")
        comparison.setStyleSheet("""
            QFrame#Panel {
                border-top: 3px solid #38BDF8;
            }
        """)

        comparison_layout = QVBoxLayout(comparison)
        comparison_layout.setContentsMargins(18, 15, 18, 15)

        comparison_title = QLabel("Match Summary")
        comparison_title.setStyleSheet(
            "color: #38BDF8; font-size: 12pt; font-weight: 700;"
        )

        self.comparison_note = QLabel(
            "Select a match to view its statistics."
        )
        self.comparison_note.setStyleSheet(
            "color: #A8B7CC; font-size: 9pt;"
        )
        self.comparison_note.setWordWrap(True)

        comparison_layout.addWidget(comparison_title)
        comparison_layout.addSpacing(8)
        comparison_layout.addWidget(self.comparison_note)
        comparison_layout.addStretch()

        insight = QFrame()
        insight.setObjectName("Panel")
        insight.setStyleSheet("""
            QFrame#Panel {
                border-top: 3px solid #A78BFA;
            }
        """)

        insight_layout = QVBoxLayout(insight)
        insight_layout.setContentsMargins(18, 15, 18, 15)

        insight_title = QLabel("Match Insights")
        insight_title.setStyleSheet(
            "color: #A78BFA; font-size: 12pt; font-weight: 700;"
        )

        insight_text = QLabel(
            "● Powerplay: Overs 1–10\n"
            "● Middle overs: Overs 11–40\n"
            "● Death overs: Overs 41–50\n"
            "● Red markers show wickets\n"
            "● Gold markers show 50-run milestones"
        )
        insight_text.setStyleSheet(
            "color: #A8B7CC; font-size: 9pt;"
        )

        insight_layout.addWidget(insight_title)
        insight_layout.addSpacing(8)
        insight_layout.addWidget(insight_text)
        insight_layout.addStretch()

        bottom.addWidget(comparison, 1)
        bottom.addWidget(insight, 1)

        root.addLayout(bottom)

        # Connect selectors.
        self.match_combo.currentIndexChanged.connect(
            self._load_innings
        )

        self.innings_combo.currentIndexChanged.connect(
            self._update_analysis
        )

    def _load_matches(self):

        try:
            matches = self.service.get_matches()

            self.match_combo.blockSignals(True)
            self.match_combo.clear()

            for match_id in matches:
                self.match_combo.addItem(
                    f"Match {match_id}",
                    match_id,
                )

            self.match_combo.blockSignals(False)

            if matches:
                self._load_innings()

        except Exception as error:
            self.status_label.setText("DATA ERROR")
            self.chart_description.setText(str(error))

    def _load_innings(self):

        match_id = self.match_combo.currentData()

        if match_id is None:
            return

        try:
            match = self.service.get_match_data(match_id)

            available_innings = sorted(
                match["innings"].dropna().unique().tolist()
            )

            self.innings_combo.blockSignals(True)
            self.innings_combo.clear()

            for innings in available_innings:
                innings = int(innings)

                label = (
                    "1st Innings"
                    if innings == 1
                    else "2nd Innings"
                    if innings == 2
                    else f"Innings {innings}"
                )

                self.innings_combo.addItem(label, innings)

            self.innings_combo.blockSignals(False)

            self._update_analysis()

        except Exception as error:
            self.status_label.setText("DATA ERROR")
            self.chart_description.setText(str(error))

    def _update_analysis(self):

        match_id = self.match_combo.currentData()
        innings = self.innings_combo.currentData()

        if match_id is None or innings is None:
            return

        try:
            match = self.service.get_match_data(match_id)

            innings_data = match[
                match["innings"] == innings
            ].copy()

            progression = self.service.get_match_score_progression(
                match_id,
                innings,
            )

            final_score = int(progression["score"].iloc[-1])
            overs = float(progression["overs"].iloc[-1])

            wickets = int(
                innings_data["is_wicket"].astype(bool).sum()
            )

            run_rate = (
                final_score / overs
                if overs > 0 else 0
            )

            # Get actual wicket positions from delivery data.
            wicket_data = innings_data[
                innings_data["is_wicket"].astype(bool)
            ]

            wicket_overs = (
                wicket_data["legal_ball"].astype(float) / 6.0
            ).tolist()

            self.score_card.update_value(
                final_score,
                "Actual innings total",
            )

            self.overs_card.update_value(
                f"{overs:.1f}",
                "Overs completed",
            )

            self.run_rate_card.update_value(
                f"{run_rate:.2f}",
                "Runs per over",
            )

            self.wickets_card.update_value(
                wickets,
                "Wickets lost",
            )

            self.chart.set_data(
                progression,
                wicket_overs,
            )

            self.chart_description.setText(
                f"Match {match_id} · {self.innings_combo.currentText()} · "
                f"{len(innings_data):,} deliveries recorded"
            )

            batting_team = str(
                innings_data["batting_team"].iloc[0]
            )
            bowling_team = str(
                innings_data["bowling_team"].iloc[0]
            )

            self.comparison_note.setText(
                f'<span style="color:#38BDF8; font-weight:700;">'
                f'Batting team:</span> '
                f'<span style="color:#F8FAFC;">{escape(batting_team)}</span><br>'
                f'<span style="color:#FB923C; font-weight:700;">'
                f'Bowling team:</span> '
                f'<span style="color:#F8FAFC;">{escape(bowling_team)}</span><br>'
                f'<span style="color:#22D3A6; font-weight:700;">'
                f'Final score:</span> '
                f'<span style="color:#F8FAFC;">{final_score}/{wickets}</span><br>'
                f'<span style="color:#A78BFA; font-weight:700;">'
                f'Run rate:</span> '
                f'<span style="color:#F8FAFC;">{run_rate:.2f}</span><br>'
                f'<span style="color:#94A3B8;">'
                f'Data source: Cricsheet ODI dataset</span>'
            )

            self.status_label.setText("● REAL DATA ACTIVE")

        except Exception as error:
            self.status_label.setText("DATA ERROR")
            self.chart_description.setText(str(error))
