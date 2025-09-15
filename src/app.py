# src/quality_gui/app.py
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFont

from imageqc_gui.views.main_window import MainWindow
from imageqc_gui.controllers.quality_controller import QualityController
from imageqc_gui.adapters.task_runner import TaskRunner
from imageqc_gui.adapters.file_picker import FilePicker
from imageqc_gui.state.store import Store
from pathlib import Path

def create_app():
    qt_app = QApplication([])
        
    # Load global QSS file
    qss_file = Path(__file__).parent / "style.qss"
    if qss_file.exists():
        with open(qss_file, "r") as f:
            qt_app.setStyleSheet(f.read())

    store = Store()
    # task_runner = TaskRunner()
    file_picker = FilePicker()
    controller = QualityController(store, file_picker)

    main_win = MainWindow(controller, store, file_picker)
    return qt_app, main_win
