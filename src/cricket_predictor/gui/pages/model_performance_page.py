
from __future__ import annotations

import json

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QFrame,
    QProgressBar,
    QSizePolicy,
    QScrollArea,
)

from cricket_predictor.config import MODELS_DIR


class MetricCard(QFrame):
    def __init__(self, title, value, subtitle):
        super().__init__()

        self.setObjectName("MetricCard")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 15, 18, 15)
        layout.setSpacing(7)

        title_label = QLabel(title)
        title_label.setStyleSheet(
            "color: #94A3B8; font-size: 9pt; font-weight: 600;"
        )

        self.value_label = QLabel(value)
        self.value_label.setStyleSheet(
            "color: #F1F5F9; font-size: 23pt; font-weight: 800;"
        )

        subtitle_label = QLabel(subtitle)
        subtitle_label.setStyleSheet(
            "color: #22D3A6; font-size: 9pt;"
        )

        layout.addWidget(title_label)
        layout.addWidget(self.value_label)
        layout.addWidget(subtitle_label)


class ComparisonRow(QWidget):
    """A horizontal bar comparing model and baseline metrics."""

    def __init__(self, title, model_value, baseline_value, unit=""):
        super().__init__()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 5, 0, 8)
        layout.setSpacing(5)

        heading = QHBoxLayout()

        name = QLabel(title)
        name.setStyleSheet(
            "color: #CBD5E1; font-size: 9pt; font-weight: 600;"
        )

        model_text = QLabel(
            f"Model: {model_value:.2f}{unit}"
        )
        model_text.setStyleSheet(
            "color: #4F8CFF; font-size: 9pt;"
        )

        baseline_text = QLabel(
            f"Baseline: {baseline_value:.2f}{unit}"
        )
        baseline_text.setStyleSheet(
            "color: #94A3B8; font-size: 9pt;"
        )

        heading.addWidget(name)
        heading.addStretch()
        heading.addWidget(model_text)
        heading.addSpacing(12)
        heading.addWidget(baseline_text)

        layout.addLayout(heading)

        bar = QProgressBar()
        bar.setRange(0, 100)
        bar.setValue(
            max(0, min(100, round(model_value / baseline_value * 100)))
            if baseline_value > 0 else 0
        )
        bar.setTextVisible(False)
        bar.setFixedHeight(9)
        bar.setStyleSheet("""
            QProgressBar {
                background-color: #26364F;
                border: none;
                border-radius: 4px;
            }
            QProgressBar::chunk {
                background-color: #4F8CFF;
                border-radius: 4px;
            }
        """)

        layout.addWidget(bar)


class ModelPerformancePage(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.metrics_path = MODELS_DIR / "odi" / "metrics.json"

        self.setStyleSheet("""
            QWidget {
                color: #F1F5F9;
                font-family: "Segoe UI";
            }

            QFrame#MetricCard,
            QFrame#Panel {
                background-color: #1B2940;
                border: 1px solid #2B3B55;
                border-radius: 13px;
            }

            QScrollArea {
                border: none;
                background: transparent;
            }

            QScrollBar:vertical {
                background: #111C2E;
                width: 8px;
                margin: 0;
                border-radius: 4px;
            }

            QScrollBar::handle:vertical {
                background: #405675;
                border-radius: 4px;
                min-height: 25px;
            }

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0;
            }
        """)

        self._build_ui()
        self._load_metrics()

    def _build_ui(self):

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)

        content = QWidget()
        root = QVBoxLayout(content)
        root.setContentsMargins(26, 18, 26, 24)
        root.setSpacing(15)

        subtitle = QLabel(
            "Evaluate model accuracy, baseline improvement and prediction performance."
        )
        subtitle.setStyleSheet(
            "color: #94A3B8; font-size: 10pt;"
        )
        root.addWidget(subtitle)

        # Model identity panel.
        identity = QFrame()
        identity.setObjectName("Panel")

        identity_layout = QHBoxLayout(identity)
        identity_layout.setContentsMargins(20, 16, 20, 16)

        identity_info = QVBoxLayout()

        model_heading = QLabel("ACTIVE PREDICTION MODEL")
        model_heading.setStyleSheet(
            "color: #94A3B8; font-size: 9pt; font-weight: 600;"
        )

        self.model_name = QLabel("Random Forest Regressor")
        self.model_name.setStyleSheet(
            "font-size: 17pt; font-weight: 800; color: #F1F5F9;"
        )

        self.model_description = QLabel(
            "One-day international cricket · Male dataset"
        )
        self.model_description.setStyleSheet(
            "color: #94A3B8; font-size: 9pt;"
        )

        identity_info.addWidget(model_heading)
        identity_info.addWidget(self.model_name)
        identity_info.addWidget(self.model_description)

        self.status = QLabel("MODEL EVALUATED")
        self.status.setStyleSheet("""
            color: #22D3A6;
            background-color: rgba(34, 211, 166, 25);
            border: 1px solid #286B61;
            border-radius: 8px;
            padding: 8px 12px;
            font-size: 8pt;
            font-weight: 700;
        """)

        identity_layout.addLayout(identity_info)
        identity_layout.addStretch()
        identity_layout.addWidget(self.status)

        root.addWidget(identity)

        # Main metrics.
        metrics_grid = QGridLayout()
        metrics_grid.setSpacing(14)

        self.mae_card = MetricCard(
            "TEST MAE", "--", "Mean absolute error"
        )

        self.rmse_card = MetricCard(
            "TEST RMSE", "--", "Root mean squared error"
        )

        self.r2_card = MetricCard(
            "TEST R² SCORE", "--", "Coefficient of determination"
        )

        self.coverage_card = MetricCard(
            "INTERVAL COVERAGE", "--", "Prediction interval coverage"
        )

        metrics_grid.addWidget(self.mae_card, 0, 0)
        metrics_grid.addWidget(self.rmse_card, 0, 1)
        metrics_grid.addWidget(self.r2_card, 0, 2)
        metrics_grid.addWidget(self.coverage_card, 0, 3)

        root.addLayout(metrics_grid)

        # Comparison panel.
        comparison = QFrame()
        comparison.setObjectName("Panel")

        comparison_layout = QVBoxLayout(comparison)
        comparison_layout.setContentsMargins(20, 17, 20, 17)
        comparison_layout.setSpacing(9)

        comparison_title = QLabel("Model vs Baseline")
        comparison_title.setStyleSheet(
            "font-size: 14pt; font-weight: 700;"
        )

        comparison_description = QLabel(
            "Lower MAE and RMSE indicate smaller prediction errors."
        )
        comparison_description.setStyleSheet(
            "color: #94A3B8; font-size: 9pt;"
        )

        comparison_layout.addWidget(comparison_title)
        comparison_layout.addWidget(comparison_description)

        self.mae_comparison = ComparisonRow(
            "Mean Absolute Error", 0, 1, " runs"
        )

        self.rmse_comparison = ComparisonRow(
            "Root Mean Squared Error", 0, 1, " runs"
        )

        comparison_layout.addWidget(self.mae_comparison)
        comparison_layout.addWidget(self.rmse_comparison)

        self.improvement_label = QLabel(
            "MAE improvement: --"
        )
        self.improvement_label.setStyleSheet(
            "color: #22D3A6; font-size: 11pt; font-weight: 700;"
        )

        comparison_layout.addWidget(self.improvement_label)

        root.addWidget(comparison)

        # Training split panel.
        split_panel = QFrame()
        split_panel.setObjectName("Panel")

        split_layout = QVBoxLayout(split_panel)
        split_layout.setContentsMargins(20, 17, 20, 17)

        split_title = QLabel("Dataset Split")
        split_title.setStyleSheet(
            "font-size: 14pt; font-weight: 700;"
        )

        self.split_details = QLabel(
            "Loading training, validation and test information..."
        )
        self.split_details.setStyleSheet(
            "color: #94A3B8; font-size: 10pt;"
        )

        split_layout.addWidget(split_title)
        split_layout.addSpacing(8)
        split_layout.addWidget(self.split_details)

        root.addWidget(split_panel)

        # Performance by overs.
        over_panel = QFrame()
        over_panel.setObjectName("Panel")

        over_layout = QVBoxLayout(over_panel)
        over_layout.setContentsMargins(20, 17, 20, 17)
        over_layout.setSpacing(9)

        over_title = QLabel("Performance Across Match Overs")
        over_title.setStyleSheet(
            "font-size: 14pt; font-weight: 700;"
        )

        over_description = QLabel(
            "Model and baseline MAE at different stages of an ODI innings."
        )
        over_description.setStyleSheet(
            "color: #94A3B8; font-size: 9pt;"
        )

        over_layout.addWidget(over_title)
        over_layout.addWidget(over_description)

        self.over_rows_layout = QVBoxLayout()
        self.over_rows_layout.setSpacing(5)

        over_layout.addLayout(self.over_rows_layout)

        root.addWidget(over_panel)

        # Footer.
        self.footer = QLabel(
            "Metrics loaded from models/odi/metrics.json"
        )
        self.footer.setStyleSheet(
            "color: #64748B; font-size: 8pt;"
        )
        root.addWidget(self.footer)

        root.addStretch()

        scroll.setWidget(content)
        outer.addWidget(scroll)

    def _load_metrics(self):

        try:
            if not self.metrics_path.exists():
                raise FileNotFoundError(
                    f"Metrics file not found: {self.metrics_path}"
                )

            with open(self.metrics_path, "r", encoding="utf-8") as file:
                data = json.load(file)

            model_key = data["selected_model"]
            test = data["test"]
            model = test["model"]
            baseline = test["baseline"]
            validation = data["validation"]
            splits = data["split_matches"]

            self.model_name.setText(
                model_key.replace("_", " ").title() + " Regressor"
            )

            self.mae_card.value_label.setText(
                f"{model['mae']:.2f}"
            )

            self.rmse_card.value_label.setText(
                f"{model['rmse']:.2f}"
            )

            self.r2_card.value_label.setText(
                f"{model['r2']:.3f}"
            )

            self.coverage_card.value_label.setText(
                f"{test['interval_coverage'] * 100:.1f}%"
            )

            # Baseline comparison.
            self.mae_comparison.setParent(None)
            self.rmse_comparison.setParent(None)

            comparison_layout = self.mae_comparison.parent()

            # Rebuild comparison rows with actual metric values.
            self.mae_comparison = ComparisonRow(
                "Mean Absolute Error",
                model["mae"],
                baseline["mae"],
                " runs",
            )

            self.rmse_comparison = ComparisonRow(
                "Root Mean Squared Error",
                model["rmse"],
                baseline["rmse"],
                " runs",
            )

            # Locate the comparison panel layout.
            comparison_panel = self.improvement_label.parent()
            layout = comparison_panel.layout()

            layout.insertWidget(2, self.mae_comparison)
            layout.insertWidget(3, self.rmse_comparison)

            improvement = (
                (baseline["mae"] - model["mae"])
                / baseline["mae"]
                * 100
            )

            self.improvement_label.setText(
                f"MAE reduced by {improvement:.1f}% compared with baseline"
            )

            self.split_details.setText(
                f"Training matches: {splits['train']:,}\n"
                f"Validation matches: {splits['val']:,}\n"
                f"Test matches: {splits['test']:,}\n"
                f"Validation Random Forest MAE: "
                f"{validation[model_key]['mae']:.2f} runs"
            )

            # Remove previous over rows.
            while self.over_rows_layout.count():
                item = self.over_rows_layout.takeAt(0)
                widget = item.widget()
                if widget is not None:
                    widget.deleteLater()

            for item in test["by_over"]:
                row = ComparisonRow(
                    f"Overs {item['bucket']} · {item['n']:,} records",
                    item["model_mae"],
                    item["baseline_mae"],
                    " runs",
                )
                self.over_rows_layout.addWidget(row)

            self.status.setText("MODEL EVALUATED")
            self.footer.setText(
                "All displayed metrics are read from the trained ODI model's evaluation results."
            )

        except Exception as error:
            self.status.setText("METRICS ERROR")
            self.footer.setText(str(error))
