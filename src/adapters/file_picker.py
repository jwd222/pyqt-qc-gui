# quality_gui/adapters/file_picker.py
from PySide6.QtWidgets import QFileDialog

class FilePicker:
    def get_existing_directory(self, parent, title):
        return QFileDialog.getExistingDirectory(parent, title)

    def get_save_csv(self, parent):
        path, _ = QFileDialog.getSaveFileName(parent, "Save CSV File", "", "CSV Files (*.csv)")
        return path
