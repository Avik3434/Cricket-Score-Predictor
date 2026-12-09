
"""Main application window with sidebar and professional top header."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QMainWindow,
    QStackedWidget,
    QWidget,
    QVBoxLayout,
    QFrame,
    QLabel,
    QPushButton,
)

from cricket_predictor.gui.pages.dashboard_page import DashboardPage
from cricket_predictor.gui.pages.placeholder_page import PlaceholderPage
from cricket_predictor.gui.pages.predictor_page import PredictorPage
from cricket_predictor.gui.pages.prediction_analysis_page import (
    PredictionAnalysisPage,
)
from cricket_predictor.gui.pages.model_performance_page import (
    ModelPerformancePage,
)
from cricket_predictor.gui.pages.dataset_explorer_page import (
    DatasetExplorerPage,
)
from cricket_predictor.gui.widgets.sidebar import Sidebar


PAGES = [
    (
        "Dashboard",
        "Overview of the ODI dataset",
        "Match, team and delivery counts, average first-innings score and dataset info.",
    ),
    (
        "Score Predictor",
        "Predict the final first-innings score",
        "Enter the match situation and get a prediction from the trained model.",
    ),
    (
        "Prediction Analysis",
        "Understand a prediction",
        "Predicted score, comparison with run-rate projection, and prediction range.",
    ),
    (
        "Model Performance",
        "How good is the model?",
        "MAE / RMSE, model comparison and actual vs predicted scores.",
    ),
    (
        "Dataset Explorer",
        "Browse the data",
        "Match records, team statistics and search / filter.",
    ),
]


class MainWindow(QMainWindow):

    def __init__(self) -> None:
        super().__init__()

        self.setWindowTitle("Cricket Score Predictor")
        self.setMinimumSize(1100, 700)
        self.resize(1360, 820)

        root = QWidget()
        root.setObjectName("Root")
        self.setCentralWidget(root)

        main_layout = QHBoxLayout(root)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Sidebar
        self.sidebar = Sidebar([title for title, _, _ in PAGES])

        # Right content area
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        # Top header
        self.header = QFrame()
        self.header.setFixedHeight(76)
        self.header.setStyleSheet("""
            QFrame {
                background-color: #0B1220;
                border-bottom: 1px solid #2B3B55;
            }
        """)

        header_layout = QHBoxLayout(self.header)
        header_layout.setContentsMargins(28, 10, 28, 10)

        self.page_title = QLabel("Dashboard")
        self.page_title.setStyleSheet("""
            color: #F1F5F9;
            font-size: 20px;
            font-weight: 700;
        """)

        header_layout.addWidget(self.page_title)
        header_layout.addStretch()

        # ODI format indicator
        odi_badge = QLabel("ODI FORMAT")
        odi_badge.setStyleSheet("""
            background-color: #233B63;
            color: #4F8CFF;
            border-radius: 7px;
            padding: 7px 12px;
            font-size: 10px;
            font-weight: bold;
            letter-spacing: 1px;
        """)

        header_layout.addWidget(odi_badge)
        header_layout.addSpacing(14)

        # Model status
        model_status = QLabel("●  MODEL ACTIVE")
        model_status.setStyleSheet("""
            color: #22D3A6;
            font-size: 11px;
            font-weight: bold;
        """)

        header_layout.addWidget(model_status)
        header_layout.addSpacing(18)

        # Settings button
        settings_button = QPushButton("⚙")
        settings_button.setFixedSize(38, 38)
        settings_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        settings_button.setStyleSheet("""
            QPushButton {
                background-color: #1B2940;
                color: #94A3B8;
                border: 1px solid #2B3B55;
                border-radius: 9px;
                font-size: 18px;
            }

            QPushButton:hover {
                background-color: #233B63;
                color: #FFFFFF;
            }
        """)

        header_layout.addWidget(settings_button)

        # Page stack
        self.stack = QStackedWidget()

        for title, subtitle, planned in PAGES:

            if title == "Dashboard":
                page = DashboardPage()

            elif title == "Score Predictor":
                page = PredictorPage()

            elif title == "Prediction Analysis":
                page = PredictionAnalysisPage()

            elif title == "Model Performance":
                page = ModelPerformancePage()

            elif title == "Dataset Explorer":
                page = DatasetExplorerPage()

            else:
                page = PlaceholderPage(
                    title,
                    subtitle,
                    planned,
                )

            self.stack.addWidget(page)

        # Add header and pages
        content_layout.addWidget(self.header)
        content_layout.addWidget(self.stack, 1)

        # Main layout
        main_layout.addWidget(self.sidebar)
        main_layout.addWidget(content, 1)

        # Navigation
        self.sidebar.page_requested.connect(
            self.change_page
        )

        self.sidebar.select(0)
        self.stack.setCurrentIndex(0)

    def change_page(self, index: int) -> None:
        """Change page and update the top header title."""

        if 0 <= index < len(PAGES):
            self.stack.setCurrentIndex(index)
            self.page_title.setText(PAGES[index][0])
