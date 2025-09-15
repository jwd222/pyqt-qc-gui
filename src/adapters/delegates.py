# src/quality_gui/adapters/delegates.py
from PySide6.QtWidgets import QStyledItemDelegate
from PySide6.QtGui import QColor, QBrush
from PySide6.QtCore import Qt

class ColorDelegate(QStyledItemDelegate):
    """
    Paints a green/red background based on a boolean stored in Qt.ItemDataRole.UserRole.
    Keep display text via DisplayRole if you want text too.
    """
    def paint(self, painter, option, index):
        value = index.data(Qt.ItemDataRole.UserRole)  # expected: True/False/None
        if value is not None:
            color = QColor("#3FB460") if bool(value) else QColor("#DC3D3D")
            painter.save()
            painter.fillRect(option.rect, QBrush(color))
            painter.restore()
        super().paint(painter, option, index)
