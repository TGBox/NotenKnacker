import sys

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from src.ui.main_window import MainWindow

ICON_PATH = "assets/NotenKnacker.ico"


def main() -> None:
    app = QApplication(sys.argv)
    app.setOrganizationName("NotenKnacker")
    app.setApplicationName("NotenKnacker")
    app.setWindowIcon(QIcon(ICON_PATH))
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
