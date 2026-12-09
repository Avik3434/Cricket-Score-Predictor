
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QPushButton,
    QFrame,
    QComboBox,
    QSpinBox,
    QListView,
    QCompleter,
    QSizePolicy,
)

from cricket_predictor.gui.services.model_service import ModelService


STYLE = """
QWidget {
    color: #F1F5F9;
    font-family: "Segoe UI";
    font-size: 10pt;
}

QFrame#panel {
    background-color: #1B2940;
    border: 1px solid #2B3B55;
    border-radius: 14px;
}

QLabel#heading {
    color: #F1F5F9;
    font-size: 19pt;
    font-weight: 700;
}

QLabel#muted {
    color: #94A3B8;
}

QLabel#fieldLabel {
    color: #CBD5E1;
    font-weight: 600;
}

QLabel#resultScore {
    color: #4F8CFF;
    font-size: 38pt;
    font-weight: 800;
}

QLabel#status {
    color: #22D3A6;
    font-weight: 700;
}

QComboBox, QSpinBox {
    background-color: #0B1220;
    color: #F1F5F9;
    border: 1px solid #3A4B66;
    border-radius: 9px;
    padding: 9px 12px;
    min-height: 28px;
    selection-background-color: #233B63;
}

QComboBox:hover, QSpinBox:hover {
    border: 1px solid #4F8CFF;
}

QComboBox:focus, QSpinBox:focus {
    border: 1px solid #4F8CFF;
}

QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 34px;
    border-left: 1px solid #2B3B55;
    background-color: #233B63;
    border-top-right-radius: 8px;
    border-bottom-right-radius: 8px;
}

QComboBox::down-arrow {
    width: 9px;
    height: 9px;
}

QComboBox QAbstractItemView {
    background-color: #1B2940;
    color: #F1F5F9;
    border: 1px solid #4F8CFF;
    selection-background-color: #233B63;
    selection-color: #FFFFFF;
    outline: 0;
    padding: 5px;
}

QComboBox QAbstractItemView::item {
    min-height: 32px;
    padding: 7px 10px;
    color: #F1F5F9;
    background-color: #1B2940;
}

QComboBox QAbstractItemView::item:hover {
    background-color: #233B63;
    color: #FFFFFF;
}

QComboBox QAbstractItemView::item:selected {
    background-color: #233B63;
    color: #4F8CFF;
}

QSpinBox::up-button, QSpinBox::down-button {
    background-color: #233B63;
    border: none;
    width: 22px;
}

QPushButton {
    background-color: #233B63;
    color: #FFFFFF;
    border: 1px solid #3A5C91;
    border-radius: 9px;
    padding: 11px 18px;
    font-weight: 700;
}

QPushButton:hover {
    background-color: #31538A;
    border: 1px solid #4F8CFF;
}

QPushButton#primary {
    background-color: #4F8CFF;
    color: #FFFFFF;
    border: none;
}

QPushButton#primary:hover {
    background-color: #3978ED;
}

QPushButton#secondary {
    background-color: #26364F;
    color: #CBD5E1;
}

QPushButton#secondary:hover {
    background-color: #344966;
}

QLabel#statValue {
    color: #F1F5F9;
    font-size: 17pt;
    font-weight: 700;
}

QLabel#statTitle {
    color: #94A3B8;
    font-size: 9pt;
}
"""


class PredictorPage(QWidget):
    def __init__(self):
        super().__init__()

        self.service = ModelService()
        self.setStyleSheet(STYLE)

        self._build_ui()
        self._load_dropdowns()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 24)
        root.setSpacing(18)

        # Page introduction
        intro = QHBoxLayout()

        intro_text = QVBoxLayout()
        heading = QLabel("Match Centre")
        heading.setObjectName("heading")

        subtitle = QLabel(
            "Configure your ODI match and predict the final innings score."
        )
        subtitle.setObjectName("muted")

        intro_text.addWidget(heading)
        intro_text.addWidget(subtitle)

        self.model_status = QLabel("● MODEL CONNECTED")
        self.model_status.setObjectName("status")

        intro.addLayout(intro_text)
        intro.addStretch()
        intro.addWidget(self.model_status)

        root.addLayout(intro)

        # Main content
        content = QHBoxLayout()
        content.setSpacing(18)

        # Match configuration panel
        config_panel = QFrame()
        config_panel.setObjectName("panel")
        config_panel.setMinimumWidth(470)

        config_layout = QVBoxLayout(config_panel)
        config_layout.setContentsMargins(22, 22, 22, 22)
        config_layout.setSpacing(14)

        config_title = QLabel("Match Configuration")
        config_title.setStyleSheet("font-size: 14pt; font-weight: 700;")
        config_layout.addWidget(config_title)

        config_subtitle = QLabel("Enter the current match situation.")
        config_subtitle.setObjectName("muted")
        config_layout.addWidget(config_subtitle)

        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(12)

        self.batting = self._combo("Select or type batting team")
        self.bowling = self._combo("Select or type bowling team")
        self.venue = self._combo("Select or type venue")
        self.toss = self._combo("Select toss result")

        self.toss.addItems(["Yes", "No"])
        self.toss.setCurrentIndex(0)

        self.overs = self._spin(0, 49, 10)
        self.score = self._spin(0, 1000, 120)
        self.wickets = self._spin(0, 10, 3)
        self.recent_runs = self._spin(0, 500, 45)
        self.recent_wickets = self._spin(0, 10, 1)

        fields = [
            ("Batting Team", self.batting),
            ("Bowling Team", self.bowling),
            ("Venue", self.venue),
            ("Won Toss?", self.toss),
            ("Overs Completed", self.overs),
            ("Current Score", self.score),
            ("Wickets Lost", self.wickets),
            ("Runs in Recent 10 Overs", self.recent_runs),
            ("Wickets in Recent 10 Overs", self.recent_wickets),
        ]

        for index, (label_text, widget) in enumerate(fields):
            row = index // 2
            col = (index % 2) * 2

            label = QLabel(label_text)
            label.setObjectName("fieldLabel")

            grid.addWidget(label, row * 2, col, 1, 2)
            grid.addWidget(widget, row * 2 + 1, col, 1, 2)

        config_layout.addLayout(grid)

        self.input_note = QLabel(
            "Recent-over values are automatically locked to current totals "
            "when 10 or fewer overs are completed."
        )
        self.input_note.setObjectName("muted")
        self.input_note.setWordWrap(True)
        config_layout.addWidget(self.input_note)

        button_row = QHBoxLayout()

        self.predict_button = QPushButton("Predict Final Score")
        self.predict_button.setObjectName("primary")
        self.predict_button.clicked.connect(self._predict)

        reset_button = QPushButton("Reset")
        reset_button.setObjectName("secondary")
        reset_button.clicked.connect(self._reset)

        button_row.addWidget(self.predict_button)
        button_row.addWidget(reset_button)

        config_layout.addLayout(button_row)

        # Result panel
        result_panel = QFrame()
        result_panel.setObjectName("panel")

        result_layout = QVBoxLayout(result_panel)
        result_layout.setContentsMargins(24, 24, 24, 24)
        result_layout.setSpacing(16)

        result_title = QLabel("Prediction Result")
        result_title.setStyleSheet("font-size: 14pt; font-weight: 700;")
        result_layout.addWidget(result_title)

        result_description = QLabel(
            "Your predicted final innings score will appear here."
        )
        result_description.setObjectName("muted")
        result_description.setWordWrap(True)
        result_layout.addWidget(result_description)

        self.predicted_score = QLabel("--")
        self.predicted_score.setObjectName("resultScore")
        self.predicted_score.setAlignment(Qt.AlignmentFlag.AlignCenter)
        result_layout.addWidget(self.predicted_score)

        score_caption = QLabel("PREDICTED FINAL SCORE")
        score_caption.setObjectName("muted")
        score_caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
        result_layout.addWidget(score_caption)

        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setStyleSheet("color: #2B3B55;")
        result_layout.addWidget(separator)

        self.crr_value = self._add_stat(result_layout, "Current Run Rate")
        self.projection_value = self._add_stat(
            result_layout, "Simple Run Rate Projection"
        )
        self.required_value = self._add_stat(
            result_layout, "Required Run Rate to 300"
        )

        self.result_message = QLabel(
            "Complete the match details and press Predict."
        )
        self.result_message.setObjectName("muted")
        self.result_message.setWordWrap(True)
        result_layout.addWidget(self.result_message)

        result_layout.addStretch()

        content.addWidget(config_panel, 3)
        content.addWidget(result_panel, 2)

        root.addLayout(content)

        self.overs.valueChanged.connect(self._sync_recent)
        self.score.valueChanged.connect(self._sync_recent)
        self._sync_recent()

    @staticmethod
    def _combo(placeholder):
        box = QComboBox()

        # Use a normal popup list rather than an editable combo popup.
        # This avoids invisible popup/completer conflicts on some Windows setups.
        box.setEditable(False)
        box.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        box.setMaxVisibleItems(10)
        box.setMinimumContentsLength(12)
        box.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )

        # Explicit popup view and styling
        view = QListView()
        view.setUniformItemSizes(True)
        view.setStyleSheet("""
            QListView {
                background-color: #1B2940;
                color: #F1F5F9;
                border: 1px solid #4F8CFF;
                outline: 0;
                padding: 5px;
                selection-background-color: #233B63;
                selection-color: #FFFFFF;
            }

            QListView::item {
                background-color: #1B2940;
                color: #F1F5F9;
                min-height: 32px;
                padding: 7px 10px;
            }

            QListView::item:hover {
                background-color: #233B63;
                color: #FFFFFF;
            }

            QListView::item:selected {
                background-color: #233B63;
                color: #4F8CFF;
            }
        """)
        box.setView(view)

        box.setMinimumHeight(46)
        box.setToolTip(placeholder)

        return box

    @staticmethod
    def _spin(minimum, maximum, value):
        spin = QSpinBox()
        spin.setRange(minimum, maximum)
        spin.setValue(value)
        spin.setMinimumHeight(46)
        return spin

    @staticmethod
    def _add_stat(layout, title):
        title_label = QLabel(title)
        title_label.setObjectName("statTitle")
        value_label = QLabel("--")
        value_label.setObjectName("statValue")

        layout.addWidget(title_label)
        layout.addWidget(value_label)

        return value_label

    def _load_dropdowns(self):
        metadata = self.service.get_metadata()

        teams = metadata.get("teams", [])
        venues = metadata.get("venues", [])

        for box, items in (
            (self.batting, teams),
            (self.bowling, teams),
            (self.venue, venues),
        ):
            box.clear()
            box.addItems(sorted(set(str(item) for item in items)))

            # Start with no selected team/venue.
            box.setCurrentIndex(-1)

            # Make sure the popup can display a useful width.
            box.view().setMinimumWidth(280)

        self.batting.setCurrentIndex(-1)
        self.bowling.setCurrentIndex(-1)
        self.venue.setCurrentIndex(-1)

    def _sync_recent(self):
        if self.overs.value() <= 10:
            self.recent_runs.setValue(self.score.value())
            self.recent_wickets.setValue(self.wickets.value())

            self.recent_runs.setEnabled(False)
            self.recent_wickets.setEnabled(False)
        else:
            self.recent_runs.setEnabled(True)
            self.recent_wickets.setEnabled(True)

    def _predict(self):
        batting = self.batting.currentText().strip()
        bowling = self.bowling.currentText().strip()
        venue = self.venue.currentText().strip()

        if not batting or not bowling or not venue:
            self.result_message.setText(
                "Please select the batting team, bowling team and venue."
            )
            return

        if batting == bowling:
            self.result_message.setText(
                "Batting and bowling teams must be different."
            )
            return

        overs = self.overs.value()
        score = self.score.value()
        wickets = self.wickets.value()

        if overs == 0:
            self.result_message.setText(
                "Complete at least one over before predicting."
            )
            return

        if wickets >= 10:
            self.result_message.setText(
                "The innings is complete because all 10 wickets have fallen."
            )
            return

        if self.recent_runs.value() > score:
            self.result_message.setText(
                "Recent runs cannot be greater than the current score."
            )
            return

        if self.recent_wickets.value() > wickets:
            self.result_message.setText(
                "Recent wickets cannot be greater than wickets lost."
            )
            return

        features = {
            "overs_completed": overs,
            "score": score,
            "wickets_lost": wickets,
            "run_rate": score / overs,
            "runs_recent": self.recent_runs.value(),
            "wickets_recent": self.recent_wickets.value(),
            "won_toss": int(self.toss.currentText() == "Yes"),
            "phase": (
                "Powerplay" if overs <= 10
                else "Middle" if overs <= 40
                else "Death"
            ),
            "batting_team": batting,
            "bowling_team": bowling,
            "venue": venue,
        }

        try:
            prediction = self.service.predict(features)
            prediction = float(prediction)

            self.predicted_score.setText(str(round(prediction)))

            crr = score / overs
            projection = score + crr * (50 - overs)
            required_rate = max(0, (300 - score) / (50 - overs)) if overs < 50 else 0

            self.crr_value.setText(f"{crr:.2f}")
            self.projection_value.setText(f"{projection:.1f}")
            self.required_value.setText(f"{required_rate:.2f}")

            self.result_message.setText(
                f"Prediction generated for {batting} against {bowling}."
            )

        except Exception as error:
            self.result_message.setText(
                f"Prediction failed: {error}"
            )

    def _reset(self):
        self.batting.setCurrentIndex(-1)
        self.bowling.setCurrentIndex(-1)
        self.venue.setCurrentIndex(-1)

        self.toss.setCurrentIndex(0)

        self.overs.setValue(10)
        self.score.setValue(120)
        self.wickets.setValue(3)
        self.recent_runs.setValue(45)
        self.recent_wickets.setValue(1)

        self.predicted_score.setText("--")
        self.crr_value.setText("--")
        self.projection_value.setText("--")
        self.required_value.setText("--")

        self.result_message.setText(
            "Complete the match details and press Predict."
        )
