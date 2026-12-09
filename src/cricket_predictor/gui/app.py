"""Create the QApplication, apply the theme and show the main window."""
from __future__ import annotations

import sys

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from cricket_predictor.gui.main_window import MainWindow
from cricket_predictor.gui.theme import FONT_FAMILY, build_stylesheet


def run() -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    app.setFont(QFont(FONT_FAMILY, 10))
    app.setStyleSheet(build_stylesheet())
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(run())