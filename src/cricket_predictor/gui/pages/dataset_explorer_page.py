
"""Dataset Explorer page for browsing the processed ODI dataset."""

from __future__ import annotations

import pandas as pd

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFrame,
    QLabel,
    QLineEdit,
    QComboBox,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
)

from cricket_predictor.config import PROCESSED_DIR


class DatasetExplorerPage(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.data = pd.DataFrame()
        self.filtered_data = pd.DataFrame()
        self.data_path = PROCESSED_DIR / "odi_features.parquet"

        self._build_ui()
        self._load_data()

    def _build_ui(self):

        self.setStyleSheet("""
            QWidget {
                background-color: #0B1220;
                color: #E2E8F0;
                font-family: 'Segoe UI';
            }

            QFrame#MetricCard {
                background-color: #111C2E;
                border: 1px solid #263750;
                border-radius: 12px;
            }

            QLabel#MetricTitle {
                color: #94A3B8;
                font-size: 11px;
                font-weight: 600;
            }

            QLabel#MetricValue {
                color: #F8FAFC;
                font-size: 23px;
                font-weight: 700;
            }

            QLineEdit, QComboBox {
                background-color: #111C2E;
                border: 1px solid #2B3B55;
                border-radius: 8px;
                padding: 10px;
                color: #E2E8F0;
                min-height: 20px;
            }

            QComboBox QAbstractItemView {
                background-color: #111C2E;
                color: #E2E8F0;
                selection-background-color: #25436B;
                selection-color: white;
                border: 1px solid #2B3B55;
            }

            QTableWidget {
                background-color: #111C2E;
                alternate-background-color: #152238;
                border: 1px solid #263750;
                border-radius: 10px;
                gridline-color: #263750;
                color: #E2E8F0;
                selection-background-color: #25436B;
                selection-color: white;
            }

            QHeaderView::section {
                background-color: #1A2940;
                color: #94A3B8;
                padding: 11px 6px;
                border: none;
                border-bottom: 1px solid #344761;
                font-weight: 700;
            }

            QTableWidget::item {
                padding: 7px;
            }
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(18)

        description = QLabel(
            "Explore, search and filter the processed ODI match dataset."
        )
        description.setStyleSheet(
            "color: #94A3B8; font-size: 12px;"
        )
        root.addWidget(description)

        # Metric cards
        metrics_layout = QHBoxLayout()
        metrics_layout.setSpacing(14)

        self.matches_value = self._create_metric(
            metrics_layout, "TOTAL MATCHES"
        )
        self.records_value = self._create_metric(
            metrics_layout, "DATA RECORDS"
        )
        self.teams_value = self._create_metric(
            metrics_layout, "TEAMS"
        )
        self.venues_value = self._create_metric(
            metrics_layout, "VENUES"
        )

        root.addLayout(metrics_layout)

        # Filters
        filter_layout = QHBoxLayout()
        filter_layout.setSpacing(12)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "Search match ID, team, venue or date..."
        )
        self.search_input.textChanged.connect(
            self._apply_filters
        )

        self.team_combo = QComboBox()
        self.team_combo.addItem("All Teams")
        self.team_combo.currentTextChanged.connect(
            self._apply_filters
        )

        self.venue_combo = QComboBox()
        self.venue_combo.addItem("All Venues")
        self.venue_combo.currentTextChanged.connect(
            self._apply_filters
        )

        filter_layout.addWidget(self.search_input, 3)
        filter_layout.addWidget(self.team_combo, 1)
        filter_layout.addWidget(self.venue_combo, 1)

        root.addLayout(filter_layout)

        # Table heading
        table_heading = QHBoxLayout()

        title = QLabel("MATCH RECORDS")
        title.setStyleSheet("""
            color: #F1F5F9;
            font-size: 13px;
            font-weight: 700;
            letter-spacing: 1px;
        """)

        self.result_label = QLabel("Loading records...")
        self.result_label.setStyleSheet(
            "color: #64748B; font-size: 11px;"
        )

        table_heading.addWidget(title)
        table_heading.addStretch()
        table_heading.addWidget(self.result_label)

        root.addLayout(table_heading)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(10)
        self.table.setHorizontalHeaderLabels([
            "Match ID",
            "Date",
            "Batting Team",
            "Bowling Team",
            "Venue",
            "Overs",
            "Score",
            "Wickets",
            "Run Rate",
            "Final Score",
        ])

        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.table.verticalHeader().setVisible(False)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        header.setStretchLastSection(True)

        root.addWidget(self.table, 1)

        self.status_label = QLabel("")
        self.status_label.setStyleSheet(
            "color: #64748B; font-size: 11px;"
        )
        root.addWidget(self.status_label)

    def _create_metric(self, layout, title):

        card = QFrame()
        card.setObjectName("MetricCard")

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 13, 16, 13)
        card_layout.setSpacing(7)

        title_label = QLabel(title)
        title_label.setObjectName("MetricTitle")

        value_label = QLabel("--")
        value_label.setObjectName("MetricValue")

        card_layout.addWidget(title_label)
        card_layout.addWidget(value_label)

        layout.addWidget(card)

        return value_label

    def _load_data(self):

        try:
            if not self.data_path.exists():
                raise FileNotFoundError(
                    f"Dataset not found: {self.data_path}"
                )

            self.data = pd.read_parquet(self.data_path)

            required_columns = [
                "match_id",
                "date",
                "batting_team",
                "bowling_team",
                "venue",
                "overs_completed",
                "score",
                "wickets_lost",
                "run_rate",
                "final_score",
            ]

            missing = [
                column for column in required_columns
                if column not in self.data.columns
            ]

            if missing:
                raise ValueError(
                    f"Missing dataset columns: {', '.join(missing)}"
                )

            self.matches_value.setText(
                f"{self.data['match_id'].nunique():,}"
            )
            self.records_value.setText(
                f"{len(self.data):,}"
            )

            all_teams = pd.concat([
                self.data["batting_team"],
                self.data["bowling_team"],
            ]).dropna().unique()

            self.teams_value.setText(
                f"{len(all_teams):,}"
            )

            self.venues_value.setText(
                f"{self.data['venue'].nunique():,}"
            )

            teams = sorted(all_teams.tolist())
            venues = sorted(
                self.data["venue"].dropna().unique().tolist()
            )

            self.team_combo.addItems(teams)
            self.venue_combo.addItems(venues)

            self._apply_filters()

        except Exception as error:
            self.status_label.setText(
                f"Could not load dataset: {error}"
            )
            self.result_label.setText("Dataset unavailable")

    def _apply_filters(self):

        if self.data.empty:
            return

        filtered = self.data

        team = self.team_combo.currentText()
        venue = self.venue_combo.currentText()
        search = self.search_input.text().strip().lower()

        if team != "All Teams":
            filtered = filtered[
                (filtered["batting_team"] == team)
                | (filtered["bowling_team"] == team)
            ]

        if venue != "All Venues":
            filtered = filtered[
                filtered["venue"] == venue
            ]

        if search:
            searchable_columns = [
                "match_id",
                "date",
                "batting_team",
                "bowling_team",
                "venue",
            ]

            mask = filtered[searchable_columns].astype(
                str
            ).apply(
                lambda column: column.str.lower().str.contains(
                    search, regex=False, na=False
                )
            ).any(axis=1)

            filtered = filtered[mask]

        self.filtered_data = filtered
        self._populate_table()

    def _populate_table(self):

        display_data = self.filtered_data.head(300)
        self.table.setRowCount(len(display_data))

        columns = [
            "match_id",
            "date",
            "batting_team",
            "bowling_team",
            "venue",
            "overs_completed",
            "score",
            "wickets_lost",
            "run_rate",
            "final_score",
        ]

        for row_index, (_, row) in enumerate(
            display_data.iterrows()
        ):

            for column_index, column in enumerate(columns):

                value = row[column]

                if pd.isna(value):
                    text = "-"
                elif column == "overs_completed":
                    text = f"{float(value):.1f}"
                elif column == "run_rate":
                    text = f"{float(value):.2f}"
                elif column in (
                    "score",
                    "wickets_lost",
                    "final_score",
                ):
                    text = str(int(value))
                else:
                    text = str(value)

                item = QTableWidgetItem(text)
                item.setTextAlignment(
                    Qt.AlignmentFlag.AlignCenter
                )

                self.table.setItem(
                    row_index,
                    column_index,
                    item,
                )

        total_records = len(self.filtered_data)
        total_matches = self.filtered_data["match_id"].nunique()

        self.result_label.setText(
            f"{total_records:,} records | {total_matches:,} matches"
        )

        if total_records > 300:
            self.status_label.setText(
                f"Showing first 300 of {total_records:,} matching records."
            )
        else:
            self.status_label.setText(
                f"Showing all {total_records:,} matching records."
            )
