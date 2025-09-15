# src/quality_gui/views/main_window.py
from typing import Optional, Dict
from pathlib import Path
from datetime import datetime

from PySide6.QtWidgets import QMainWindow, QTreeWidgetItem, QMessageBox, QWidget, QTableView, QApplication
from PySide6.QtCore import Qt, QStringListModel, QTimer, QCoreApplication, QEvent
from PySide6.QtGui import QPixmap, QResizeEvent, QCloseEvent, QStandardItemModel, QStandardItem, QShortcut, QKeySequence, QImage, QColor, QBrush

from imageqc_gui.adapters.delegates import ColorDelegate
from imageqc_gui.adapters.logging_config import setup_logging, logging

from imageqc_gui.views.ui_main_window import Ui_MainWindow

class CustomStandardItem(QStandardItem):
    """Custom QStandardItem for sorting Size and inference columns."""
    def __lt__(self, other: 'QStandardItem') -> bool:
        """Override comparison for sorting Size (numeric) and inference columns (boolean)."""
        try:
            # Get column index (default to -1 if not available)
            col = self.column() if hasattr(self, 'column') and callable(self.column) else -1
            
            # Handle Size column (column 1): compare numeric values from Qt.ItemDataRole.UserRole
            if col == 1:
                my_value = self.data(Qt.ItemDataRole.UserRole)
                other_value = other.data(Qt.ItemDataRole.UserRole)
                # If both values are valid numbers, compare numerically
                if my_value is not None and other_value is not None:
                    try:
                        return float(my_value) < float(other_value)
                    except (ValueError, TypeError):
                        self.model().logger.debug(f"Invalid Size values: {my_value} vs {other_value}")
                        return False
                # Handle None or missing values (sort None last)
                return my_value is None and other_value is not None
            
            # Handle inference columns (3-8): compare booleans from Qt.ItemDataRole.UserRole
            if col in (3, 4, 5, 6, 7, 8):
                my_value = self.data(Qt.ItemDataRole.UserRole)
                other_value = other.data(Qt.ItemDataRole.UserRole)
                # If both are booleans, compare (False < True)
                if isinstance(my_value, bool) and isinstance(other_value, bool):
                    return my_value < other_value
                # Sort None last
                return my_value is None and other_value is not None
            
            # Handle Name (0) and Type (2): compare text from Qt.ItemDataRole.DisplayRole
            my_text = self.data(Qt.ItemDataRole.DisplayRole) or ""
            other_text = other.data(Qt.ItemDataRole.DisplayRole) or ""
            return my_text < other_text
        except Exception as e:
            # Log error to prevent crashes
            self.model().logger.debug(f"Error in CustomStandardItem.__lt__: {e}")
            return False
        
            
class MainWindow(QMainWindow):
    def __init__(
        self,
        controller: 'QualityController',
        store: 'Store',
        file_picker: 'FilePicker',
        parent: Optional[QWidget] = None
    ) -> None:
        """Initialize the main window with dependencies and set up UI.

        Args:
            controller: QualityController instance for business logic.
            store: Store instance for application state.
            file_picker: FilePicker instance for file dialogs.
            parent: Optional parent widget.
        """
        super().__init__(parent)
        self.controller = controller
        self.store = store
        self.file_picker = file_picker
        setup_logging(console_level=logging.DEBUG)
        self.logger = logging.getLogger(f"HIT_Image_QC.{self.__class__.__name__}")
                
        # Initialize button states
        self.is_inference_running = False

        # Build the Qt UI
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        self.setup_defects_navigation()
        self.retranslateUi()

        # Presentation-only wiring
        if hasattr(self.ui, "selectedImagesView"):
            for col in (3, 4, 5, 6, 7, 8):
                self.ui.selectedImagesView.setItemDelegateForColumn(col, ColorDelegate())

        # Connect GUI actions to controller
        if hasattr(self.ui, "pushButton"):
            self.ui.pushButton.clicked.connect(lambda: self.controller.select_folder(self))
        if hasattr(self.ui, "addButton"):
            self.ui.addButton.clicked.connect(self._on_add_to_available)
        if hasattr(self.ui, "deleteButton"):
            self.ui.deleteButton.clicked.connect(self._on_delete)
        if hasattr(self.ui, "listWidget"):
            self.ui.listWidget.itemDoubleClicked.connect(self._on_list_item_double_clicked)
        if hasattr(self.ui, "removeImageButton"):
            self.ui.removeImageButton.clicked.connect(self._on_remove_image)
        if hasattr(self.ui, "addToSelectedButton"):
            self.ui.addToSelectedButton.clicked.connect(self._on_add_to_selected)
        if hasattr(self.ui, "addAllToSelectedButton"):
            self.ui.addAllToSelectedButton.clicked.connect(self.controller.add_all_to_selected)
        if hasattr(self.ui, "removeFromSelectedButton"):
            self.ui.removeFromSelectedButton.clicked.connect(self._on_remove_from_selected)
        if hasattr(self.ui, "removeAllFromSelectedButton"):
            self.ui.removeAllFromSelectedButton.clicked.connect(self.controller.remove_all_from_selected)
        if hasattr(self.ui, "selectAllButton"):
            self.ui.selectAllButton.clicked.connect(self.controller.enable_all_controls)
        if hasattr(self.ui, "removeAllButton"):
            self.ui.removeAllButton.clicked.connect(self.controller.disable_all_controls)
        if hasattr(self.ui, "actionSave"):
            self.ui.actionSave.triggered.connect(self._on_save_csv)
        if hasattr(self.ui, "actionExit"):
            self.ui.actionExit.triggered.connect(self.controller.close_app)
        if hasattr(self.ui, "cloudsSpinBox"):
            self.ui.cloudsSpinBox.valueChanged.connect(lambda v: self.controller.update_control_threshold("cloud", v))
        if hasattr(self.ui, "cloudShadowSpinBox"):
            self.ui.cloudShadowSpinBox.valueChanged.connect(lambda v: self.controller.update_control_threshold("cloud_shadow", v))
        if hasattr(self.ui, "blurSpinBox"):
            self.ui.blurSpinBox.valueChanged.connect(lambda v: self.controller.update_control_threshold("blur", v))
        if hasattr(self.ui, "discolorationSpinBox"):
            self.ui.discolorationSpinBox.valueChanged.connect(lambda v: self.controller.update_control_threshold("discoloration", v))
        if hasattr(self.ui, "burnedOutSpinBox"):
            self.ui.burnedOutSpinBox.valueChanged.connect(lambda v: self.controller.update_control_threshold("burned_out_areas", v))
        if hasattr(self.ui, "glaresSpinBox"):
            self.ui.glaresSpinBox.valueChanged.connect(lambda v: self.controller.update_control_threshold("glares", v))
        if hasattr(self.ui, "cloudsButton"):
            self.ui.cloudsButton.toggled.connect(lambda checked: self.controller.update_control_flag("cloud", checked))
        if hasattr(self.ui, "cloudShadowButton"):
            self.ui.cloudShadowButton.toggled.connect(lambda checked: self.controller.update_control_flag("cloud_shadow", checked))
        if hasattr(self.ui, "blurButton"):
            self.ui.blurButton.toggled.connect(lambda checked: self.controller.update_control_flag("blur", checked))
        if hasattr(self.ui, "discolorationButton"):
            self.ui.discolorationButton.toggled.connect(lambda checked: self.controller.update_control_flag("discoloration", checked))
        if hasattr(self.ui, "burnedOutButton"):
            self.ui.burnedOutButton.toggled.connect(lambda checked: self.controller.update_control_flag("burned_out_areas", checked))
        if hasattr(self.ui, "glaresButton"):
            self.ui.glaresButton.toggled.connect(lambda checked: self.controller.update_control_flag("glares", checked))
        if hasattr(self.ui, "cloudsDefaultButton"):
            self.ui.cloudsDefaultButton.clicked.connect(lambda: self.controller.reset_control_threshold("cloud"))
        if hasattr(self.ui, "cloudShadowDefaultButton"):
            self.ui.cloudShadowDefaultButton.clicked.connect(lambda: self.controller.reset_control_threshold("cloud_shadow"))
        if hasattr(self.ui, "blurDefaultButton"):
            self.ui.blurDefaultButton.clicked.connect(lambda: self.controller.reset_control_threshold("blur"))
        if hasattr(self.ui, "discolorationDefaultButton"):
            self.ui.discolorationDefaultButton.clicked.connect(lambda: self.controller.reset_control_threshold("discoloration"))
        if hasattr(self.ui, "burnedOutDefaultButton"):
            self.ui.burnedOutDefaultButton.clicked.connect(lambda: self.controller.reset_control_threshold("burned_out_areas"))
        if hasattr(self.ui, "glaresDefaultButton"):
            self.ui.glaresDefaultButton.clicked.connect(lambda: self.controller.reset_control_threshold("glares"))
        # if hasattr(self.ui, "startControlButton"):
        #     self.ui.startControlButton.clicked.connect(self.controller.run_qc)
        if hasattr(self.ui, "startControlButton"):
            self.ui.startControlButton.clicked.connect(self.toggleInference)

        # Connect verification tab signals
        if hasattr(self.ui, "defect_type_combo"):
            self.ui.defect_type_combo.currentTextChanged.connect(self.filter_defects_tree)
        if hasattr(self.ui, "defects_tree"):
            self.ui.defects_tree.itemSelectionChanged.connect(self.update_defect_view)
        if hasattr(self.ui, "no_decision_button"):
            self.ui.no_decision_button.clicked.connect(lambda: self.set_defect_status('W'))
        if hasattr(self.ui, "no_defect_button"):
            self.ui.no_defect_button.clicked.connect(lambda: self.set_defect_status('A'))
        if hasattr(self.ui, "acceptable_defect_button"):
            self.ui.acceptable_defect_button.clicked.connect(lambda: self.set_defect_status('S'))
        if hasattr(self.ui, "critical_defect_button"):
            self.ui.critical_defect_button.clicked.connect(lambda: self.set_defect_status('D'))
        if hasattr(self.ui, "source_comment_edit"):
            self.ui.source_comment_edit.editingFinished.connect(self.comment_save_and_table_update)

        # Keyboard shortcuts for decision buttons
        self.no_decision_shortcut = QShortcut(QKeySequence('W'), self)
        self.no_decision_shortcut.activated.connect(lambda: self.set_defect_status('W'))
        self.no_defect_shortcut = QShortcut(QKeySequence('A'), self)
        self.no_defect_shortcut.activated.connect(lambda: self.set_defect_status('A'))
        self.acceptable_defect_shortcut = QShortcut(QKeySequence('S'), self)
        self.acceptable_defect_shortcut.activated.connect(lambda: self.set_defect_status('S'))
        self.critical_defect_shortcut = QShortcut(QKeySequence('D'), self)
        self.critical_defect_shortcut.activated.connect(lambda: self.set_defect_status('D'))

        # Controller → View signals
        self.controller.imageLoaded.connect(self.onImageLoaded)
        self.controller.imageLoadError.connect(self.onImageLoadError)
        self.controller.resultUpdated.connect(self.onResultUpdate)
        self.controller.inferenceStarted.connect(self.onInferenceStarted)
        self.controller.inferenceFinished.connect(self.onInferenceFinished)
        self.controller.inferenceError.connect(self.onInferenceError)
        self.controller.inferenceStopped.connect(self.onInferenceStopped)
        self.controller.folderSelected.connect(self.onFolderSelected)
        self.controller.appClosing.connect(self.close)
        self.controller.combinedImageLoaded.connect(self.onCombinedImageLoaded)

        # Store → View signals
        self.store.imagesUpdated.connect(self.refreshImageList)
        self.store.controlsUpdated.connect(self.updateControlSettings)
        
        self.logger.debug("Main window initialized")

    def retranslateUi(self) -> None:
        """Update UI strings for internationalization."""
        _translate = QCoreApplication.translate
        self.ui.tabWidget_2.setTabText(
            self.ui.tabWidget_2.indexOf(self.ui.tab_3), _translate("MainWindow", "List"))
        self.ui.tabWidget_2.setTabText(
            self.ui.tabWidget_2.indexOf(self.ui.tab_4), _translate("MainWindow", "Map preview"))
        self.ui.pushButton.setText(_translate("MainWindow", "Import images"))
        self.ui.tabWidget.setTabText(
            self.ui.tabWidget.indexOf(self.ui.tab), _translate("MainWindow", "Data"))
        self.ui.tabWidget.setTabText(
            self.ui.tabWidget.indexOf(self.ui.tab_2), _translate("MainWindow", "Image control"))
        self.ui.tabWidget.setTabText(
            self.ui.tabWidget.indexOf(self.ui.tab_control_verification), _translate("MainWindow", "Control verification"))
        self.ui.menuImage_QC.setTitle(_translate("MainWindow", "File"))
        self.ui.menuData.setTitle(_translate("MainWindow", "Edit"))
        self.ui.menuView.setTitle(_translate("MainWindow", "View"))
        self.ui.menuHelp.setTitle(_translate("MainWindow", "Help"))
        self.ui.actionNew.setText(_translate("MainWindow", "New"))
        self.ui.actionOpen.setText(_translate("MainWindow", "Open"))
        self.ui.actionSave.setText(_translate("MainWindow", "Save"))
        self.ui.actionExit.setText(_translate("MainWindow", "Exit"))
        self.ui.addButton.setText(_translate("MainWindow", "Add"))
        self.ui.deleteButton.setText(_translate("MainWindow", "Delete"))
        self.ui.removeImageButton.setText(_translate("MainWindow", "Remove Image"))
        self.ui.addToSelectedButton.setText(_translate("MainWindow", "Add to Selected"))
        self.ui.addAllToSelectedButton.setText(_translate("MainWindow", "Add All"))
        self.ui.removeFromSelectedButton.setText(_translate("MainWindow", "Remove"))
        self.ui.removeAllFromSelectedButton.setText(_translate("MainWindow", "Remove All"))
        self.ui.selectAllButton.setText(_translate("MainWindow", "Select All"))
        self.ui.removeAllButton.setText(_translate("MainWindow", "Deselect All"))
        self.ui.startControlButton.setText(_translate("MainWindow", "Start Control"))
        self.ui.availableImagesLabel.setText(_translate("MainWindow", "Available Images"))
        self.ui.selectedImagesLabel.setText(_translate("MainWindow", "Selected Images"))
        self.ui.controlSettingsLabel.setText(_translate("MainWindow", "Control Settings"))
        self.ui.controlTypesLabel.setText(_translate("MainWindow", "Control Types"))
        self.ui.cloudsLabel.setText(_translate("MainWindow", "Cloud"))
        self.ui.cloudShadowLabel.setText(_translate("MainWindow", "Cloud Shadow"))
        self.ui.blurLabel.setText(_translate("MainWindow", "Blur"))
        self.ui.discolorationLabel.setText(_translate("MainWindow", "Discoloration"))
        self.ui.burnedOutLabel.setText(_translate("MainWindow", "Burned Out Areas"))
        self.ui.glaresLabel.setText(_translate("MainWindow", "Glares"))
        self.ui.cloudsButton.setText(_translate("MainWindow", "Cloud"))
        self.ui.cloudShadowButton.setText(_translate("MainWindow", "Cloud Shadow"))
        self.ui.blurButton.setText(_translate("MainWindow", "Blur"))
        self.ui.discolorationButton.setText(_translate("MainWindow", "Discoloration"))
        self.ui.burnedOutButton.setText(_translate("MainWindow", "Burned Out Areas"))
        self.ui.glaresButton.setText(_translate("MainWindow", "Glares"))
        self.ui.cloudsDefaultButton.setText(_translate("MainWindow", "Default"))
        self.ui.cloudShadowDefaultButton.setText(_translate("MainWindow", "Default"))
        self.ui.blurDefaultButton.setText(_translate("MainWindow", "Default"))
        self.ui.discolorationDefaultButton.setText(_translate("MainWindow", "Default"))
        self.ui.burnedOutDefaultButton.setText(_translate("MainWindow", "Default"))
        self.ui.glaresDefaultButton.setText(_translate("MainWindow", "Default"))
        self.ui.startControlButton.setText("Stop Control" if self.is_inference_running else "Start Control")

        self.logger.debug("UI strings retranslated")

    def resizeEvent(self, event: QResizeEvent) -> None:
        """Handle window resize to adjust UI elements like image previews.

        Args:
            event: Resize event.
        """
        if hasattr(self.ui, "imageLabel") and self.ui.imageLabel.pixmap():
            pixmap = self.ui.imageLabel.pixmap()
            self.ui.imageLabel.setPixmap(pixmap.scaled(
                self.ui.imageLabel.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        if hasattr(self.ui, "combined_image_label") and self.ui.combined_image_label.pixmap():
            pixmap = self.ui.combined_image_label.pixmap()
            self.ui.combined_image_label.setPixmap(pixmap.scaled(
                self.ui.combined_image_label.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        super().resizeEvent(event)
        # Rescale image
        self._updateCombinedImagePixmap()

    def closeEvent(self, event: QCloseEvent) -> None:
        """Handle window close event, ensuring cleanup via controller.

        Args:
            event: Close event.
        """
        self.logger.debug("Closing main window")
        self.controller.close_app()
        super().closeEvent(event)

    def onImageLoaded(self, pixmap: QPixmap) -> None:
        """Update image preview when an image is loaded.

        Args:
            pixmap: Loaded image pixmap.
        """
        self.logger.debug("Image loaded, updating preview")
        if hasattr(self.ui, "imageLabel"):
            self.ui.imageLabel.setScaledContents(True)
            self.ui.imageLabel.setPixmap(pixmap)

    def onImageLoadError(self, message: str) -> None:
        """Display error message for failed image load.

        Args:
            message: Error message.
        """
        self.logger.error(f"Image load error: {message}")
        QMessageBox.critical(self, "Image Load Error", message)
        if hasattr(self.ui, "statusbar"):
            self.ui.statusbar.showMessage("Failed to load image.")

    def onResultUpdate(self, image_path: str, control_type: str, value: bool) -> None:
        """Update selectedImagesView with inference result (UI only).
        CSV saving is handled by GenericCSVManager in the controller.
        """
        self.logger.debug(f"UI Result updated: {image_path}, {control_type}, {value}")
        
        if hasattr(self.ui, "selectedImagesView"):
            model = self.ui.selectedImagesView.model()
            if model:
                row = next((i for i, img in enumerate(self.store.selected_images) if img == image_path), -1)
                if row != -1:
                    col_map = {
                        "cloud": 3, "cloud_shadow": 4, "blur": 5,
                        "discoloration": 6, "burned_out_areas": 7, "glares": 8
                    }
                    col = col_map.get(control_type, -1)
                    if col != -1:
                        # Use CustomStandardItem for sorting consistency
                        item = CustomStandardItem("" if value else "")
                        # Store inverted boolean: True -> red (False), False -> green (True)
                        item.setData(not value, Qt.ItemDataRole.UserRole)  # ColorDelegate: True=green, False=red
                        item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)  # Disable editing
                        model.setItem(row, col, item)
                        model.dataChanged.emit(model.index(row, col), model.index(row, col))
                        self.ui.selectedImagesView.viewport().update()
                        self.logger.debug(f"Set Qt.ItemDataRole.UserRole and non-editable for {image_path}, {control_type} (col {col}): {not value}, flags={item.flags()}")
            self.logger.debug(f"Current inference_results: {self.store.inference_results}")
            
    def onInferenceFinished(self) -> None:
        """Refresh UI after inference completes.

        Args:
            results: List of inference result dictionaries.
        """
        self.logger.debug("Inference finished, saving CSV and refreshing UI")
        self.is_inference_running = False
        self.controller.on_processing_complete()
        self.refreshImageList()
        self.populate_defects_tree()
        self.populate_report_table()
        if hasattr(self.ui, "statusbar"):
            self.ui.statusbar.showMessage("Inference completed.")
        self.retranslateUi()
        self.enableButtonsAfterInference()

    def onInferenceError(self, message: str) -> None:
        """Display error message for inference failure.

        Args:
            message: Error message.
        """
        self.is_inference_running = False
        self.retranslateUi()
        self.enableButtonsAfterInference()
        self.logger.error(f"Inference error: {message}")
        QMessageBox.critical(self, "Inference Error", message)
        
    def onInferenceStopped(self) -> None:
        self.logger.debug("Inference stopped")
        self.is_inference_running = False
        self.enableButtonsAfterInference()

    def onFolderSelected(self, path: str) -> None:
        """Handle folder selection by populating tree widget.

        Args:
            path: Selected folder path.
        """
        self.logger.debug(f"Folder selected: {path}")
        self.populateTree(path)

    def onCombinedImageLoaded(self, qimage: QImage) -> None:
        """Update the combined image label with the loaded QImage."""
        self.logger.debug("Combined image loaded, updating view")

        if hasattr(self.ui, "combined_image_label"):
            self._last_pixmap = QPixmap.fromImage(qimage)  # keep original
            self._updateCombinedImagePixmap()

    def _updateCombinedImagePixmap(self):
        if hasattr(self, "_last_pixmap") and not self._last_pixmap.isNull():
            parent_size = self.ui.image_sub_tab.size()
            target_width = int(parent_size.width() * 0.95)
            target_height = int(parent_size.height() * 0.95)

            scaled_pixmap = self._last_pixmap.scaled(
                target_width,
                target_height,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            self.ui.combined_image_label.setPixmap(scaled_pixmap)


    def populateTree(self, path: str, parent_item: Optional[QTreeWidgetItem] = None) -> None:
        """Populate QTreeWidget with folder contents.

        Args:
            path: Folder path to scan.
            parent_item: Parent QTreeWidgetItem (None for root).
        """
        self.logger.debug(f"Populating tree for path: {path}")
        if not hasattr(self.ui, "treeWidget"):
            self.logger.warning("No treeWidget found in UI")
            return
        
        path_obj = Path(path)
        if not path_obj.exists():
            self.logger.error(f"Path does not exist: {path}")
            return

        if not parent_item:
            self.ui.treeWidget.clear()
            root_item = QTreeWidgetItem(self.ui.treeWidget, [path_obj.name])
            root_item.setData(0, Qt.ItemDataRole.UserRole, path)
            parent_item = root_item
        
        for item in path_obj.iterdir():
            item_path = str(item)
            tree_item = QTreeWidgetItem(parent_item, [item.name])
            tree_item.setData(0, Qt.ItemDataRole.UserRole, item_path)
            if item.is_dir():
                self.populateTree(item_path, tree_item)
        
        self.logger.debug(f"Tree populated for {path}")

    def refreshImageList(self) -> None:
        """Update listWidget, imageListView, and selectedImagesView.

        Sorting enabled for Name, Size, and inference columns; all cells non-editable.
        """
        self.logger.debug(f"refreshImageList called at {datetime.now()}")
        self.logger.debug(f"Inference results: {self.store.inference_results}")

        # Update listWidget (Data tab)
        if hasattr(self.ui, "listWidget"):
            self.ui.listWidget.clear()
            for img in self.store.available_images:
                self.ui.listWidget.addItem(Path(img).name)
        
        # Update imageListView (Image control tab, Available Images)
        if hasattr(self.ui, "imageListView"):
            model = QStringListModel()
            model.setStringList([Path(img).name for img in self.store.available_images])
            self.ui.imageListView.setModel(model)
        
        # Update selectedImagesView (Image control tab, Selected Images)
        if hasattr(self.ui, "selectedImagesView"):
            # Disable edit triggers to prevent double-click editing
            self.ui.selectedImagesView.setEditTriggers(QTableView.NoEditTriggers)
            self.logger.debug("Edit triggers disabled for selectedImagesView")

            # # Enable sorting
            # self.ui.selectedImagesView.setSortingEnabled(True)
            # self.logger.debug("Sorting enabled for selectedImagesView")

            # Reapply ColorDelegate
            for col in (3, 4, 5, 6, 7, 8):
                delegate = self.ui.selectedImagesView.itemDelegateForColumn(col)
                if not isinstance(delegate, ColorDelegate):
                    self.ui.selectedImagesView.setItemDelegateForColumn(col, ColorDelegate())
                    self.logger.debug(f"Applied ColorDelegate to column {col}")

            model = self.ui.selectedImagesView.model() or QStandardItemModel()
            model.logger = self.logger
            if model.rowCount() == 0 or model.rowCount() != len(self.store.selected_images):
                self.logger.debug("Creating new model for selectedImagesView")
                model = QStandardItemModel()
                model.logger = self.logger
                headers = ["Name", "Size", "Type", "Cloud", "Cloud Shadow", "Blur", "Discoloration", "Burned Out Areas", "Glares"]
                model.setHorizontalHeaderLabels(headers)
            
            current_images = [model.item(row, 0).text() if model.item(row, 0) else "" for row in range(model.rowCount())]
            for img in self.store.selected_images:
                img_path = Path(img)
                img_name = img_path.name
                row_idx = current_images.index(img_name) if img_name in current_images else -1
                
                if row_idx == -1:
                    # Create non-editable items
                    row = [
                        CustomStandardItem(img_name),
                        CustomStandardItem(f"{img_path.stat().st_size / 1024:.2f} KB"),
                        CustomStandardItem(img_path.suffix[1:].upper()),
                        CustomStandardItem(""), CustomStandardItem(""), CustomStandardItem(""),
                        CustomStandardItem(""), CustomStandardItem(""), CustomStandardItem("")
                    ]
                    # Set Size value in Qt.ItemDataRole.UserRole for sorting
                    row[1].setData(img_path.stat().st_size / 1024, Qt.ItemDataRole.UserRole)
                    # Make all items non-editable
                    for item in row:
                        item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                        self.logger.debug(f"Set non-editable for {img_name}, col {item.column()}: flags={item.flags()}")
                    model.appendRow(row)
                    row_idx = model.rowCount() - 1
                    self.logger.debug(f"Added new row for {img_name} at index {row_idx}")
                else:
                    # Update existing row
                    model.setItem(row_idx, 1, CustomStandardItem(f"{img_path.stat().st_size / 1024:.2f} KB"))
                    model.item(row_idx, 1).setData(img_path.stat().st_size / 1024, Qt.ItemDataRole.UserRole)
                    model.setItem(row_idx, 2, CustomStandardItem(img_path.suffix[1:].upper()))
                    model.item(row_idx, 1).setFlags(model.item(row_idx, 1).flags() & ~Qt.ItemIsEditable)
                    model.item(row_idx, 2).setFlags(model.item(row_idx, 2).flags() & ~Qt.ItemIsEditable)
                    self.logger.debug(f"Updated non-editable for {img_name}, cols 1,2: flags={model.item(row_idx, 1).flags()}")
                
                # Populate inference results
                for result in self.store.inference_results:
                    if result["image_path"] == img:
                        for key, col in [("cloud", 3), ("cloud_shadow", 4), ("blur", 5),
                                        ("discoloration", 6), ("burned_out_areas", 7), ("glares", 8)]:
                            if key in result:
                                if isinstance(result[key], bool):
                                    value = result[key]
                                    model.item(row_idx, col).setText("" if value else "")
                                    model.item(row_idx, col).setData(not value, Qt.ItemDataRole.UserRole)
                                    model.item(row_idx, col).setFlags(model.item(row_idx, col).flags() & ~Qt.ItemIsEditable)
                                    model.dataChanged.emit(model.index(row_idx, col), model.index(row_idx, col))
                                    self.logger.debug(f"Set text, Qt.ItemDataRole.UserRole and non-editable for {img_name}, {key} (col {col}): {not value}")
                                else:
                                    self.logger.error(f"Non-boolean value for {key} in result for {img}: {result[key]}")
                                    model.item(row_idx, col).setText("")
                                    model.item(row_idx, col).setData(None, Qt.ItemDataRole.UserRole)
                                    model.item(row_idx, col).setFlags(model.item(row_idx, col).flags() & ~Qt.ItemIsEditable)
            
            self.ui.selectedImagesView.setModel(model)
            self.logger.debug("Model set for selectedImagesView")
            self.ui.selectedImagesView.viewport().update()
        self.logger.debug("Image lists refreshed")                        
            
    def getFullPathFromItem(self, tree_item: QTreeWidgetItem) -> str:
        """Get full file path from QTreeWidgetItem.

        Args:
            tree_item: Tree widget item.

        Returns:
            Full file path as string.
        """
        self.logger.debug("Getting full path from tree item")
        if not tree_item:
            return ""
        stored = tree_item.data(0, Qt.ItemDataRole.UserRole)
        if stored:
            return str(Path(stored).resolve(strict=False))
        return ""

    def _on_save_csv(self) -> None:
        """Handle save CSV action."""
        self.logger.debug("Opening save CSV dialog")
        path = self.file_picker.get_save_csv(self, "Save CSV", "", "CSV Files (*.csv)")
        if path:
            self.controller.save_csv(path)
            self.logger.info(f"Saved CSV to {path}")

    def onInferenceStarted(self) -> None:
        """Handle inference start by updating UI."""
        self.logger.debug("Inference started, scheduling UI updates")
        
        def update_ui():
            if hasattr(self.ui, "statusbar"):
                self.ui.statusbar.showMessage("Running inference on selected images...")
            if hasattr(self.ui, "tabWidget"):
                self.ui.tabWidget.setCurrentIndex(self.ui.tabWidget.indexOf(self.ui.tab_2))
            self.resetInferenceTable()
            self.disableButtonsDuringInference()
            self.logger.debug("UI updates completed via QTimer")

        # Schedule UI updates for the next event loop iteration
        QTimer.singleShot(0, update_ui)    
        
    def resetInferenceTable(self) -> None:
        """Reset inference result columns in selectedImagesView, preserving inference_results."""
        self.logger.debug("Resetting inference table")
        if hasattr(self.ui, "selectedImagesView"):
            model = self.ui.selectedImagesView.model() or QStandardItemModel()
            model.logger = self.logger  # Attach logger for CustomStandardItem
            for row in range(model.rowCount()):
                img_name = model.item(row, 0).text() if model.item(row, 0) else ""
                img_path = next((img for img in self.store.selected_images if Path(img).name == img_name), None)
                for col in range(3, 9):  # Clouds, Cloud Shadow, Blur, Discoloration, Burned Out Areas, Glares
                    item = CustomStandardItem("")
                    if img_path:
                        for result in self.store.inference_results:
                            if result["image_path"] == img_path:
                                for key, c in [("cloud", 3), ("cloud_shadow", 4), ("blur", 5),
                                            ("discoloration", 6), ("burned_out_areas", 7), ("glares", 8)]:
                                    if key in result and c == col and isinstance(result[key], bool):
                                        value = result[key]
                                        item.setText("" if value else "")
                                        item.setData(not value, Qt.ItemDataRole.UserRole)
                                        self.logger.debug(f"Preserved text, Qt.ItemDataRole.UserRole for {img_name}, {key} (col {col}): {not value}")
                    item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                    self.logger.debug(f"Set non-editable for {img_name}, col {col}: flags={item.flags()}")
                    model.setItem(row, col, item)
                    model.dataChanged.emit(model.index(row, col), model.index(row, col))
            self.ui.selectedImagesView.setModel(model)
            self.ui.selectedImagesView.viewport().update()
            self.logger.debug("Inference table reset")
                    
    def disableButtonsDuringInference(self):
        """Disable buttons and widgets during inference, keeping selectedImagesView enabled."""
        self.logger.debug("Disabling buttons and widgets during inference")
        # Buttons between selected and available images
        buttons = [
            "addAllToSelectedButton",
            "addToSelectedButton",
            "removeFromSelectedButton",
            "removeAllFromSelectedButton",
        ]
        for btn in buttons:
            if hasattr(self.ui, btn):
                getattr(self.ui, btn).setEnabled(False)

        # Disable right container widgets (control tabs and start button)
        self.ui.controlTabWidget.setEnabled(False)
        self.ui.startControlButton.setEnabled(True)  # Keep enabled to allow stopping

        # Ensure selectedImagesView remains enabled
        self.ui.selectedImagesView.setEnabled(True)
        
    def enableButtonsAfterInference(self):
        """Enable buttons and widgets after inference."""
        self.logger.debug("Enabling buttons and widgets after inference")
        # Buttons between selected and available images
        buttons = [
            "addAllToSelectedButton",
            "addToSelectedButton",
            "removeFromSelectedButton",
            "removeAllFromSelectedButton",
        ]
        for btn in buttons:
            if hasattr(self.ui, btn):
                getattr(self.ui, btn).setEnabled(True)

        # Enable right container widgets
        self.ui.controlTabWidget.setEnabled(True)
        self.ui.startControlButton.setEnabled(True)

    def _on_list_item_double_clicked(self, item: 'QListWidgetItem') -> None:
        """Handle listWidget item double-click to load image preview.

        Args:
            item: Clicked list widget item.
        """
        self.logger.debug("List item double-clicked")
        if not item:
            return
        image_path = next((img for img in self.store.available_images if Path(img).name == item.text()), "")
        if image_path and hasattr(self.ui, "imageLabel"):
            self.controller.load_image_preview(image_path, (self.ui.imageLabel.width(), self.ui.imageLabel.height()))

    def _on_remove_image(self) -> None:
        """Handle remove image button click from listWidget."""
        self.logger.debug("Remove image button clicked")
        if hasattr(self.ui, "listWidget") and self.ui.listWidget.currentItem():
            image_path = next((img for img in self.store.available_images if Path(img).name == self.ui.listWidget.currentItem().text()), "")
            if image_path:
                self.controller.remove_image(image_path)

    def _on_add_to_available(self) -> None:
        """Handle add button click to add folder images to available_images."""
        self.logger.debug("Add to available button clicked")
        if hasattr(self.ui, "treeWidget") and self.ui.treeWidget.currentItem():
            path = self.getFullPathFromItem(self.ui.treeWidget.currentItem())
            if Path(path).is_dir():
                self.controller.add_to_available(path)

    def _on_add_to_selected(self) -> None:
        """Handle add to selected images button click."""
        self.logger.debug("Add to selected button clicked")
        if hasattr(self.ui, "imageListView") and self.ui.imageListView.currentIndex().isValid():
            row = self.ui.imageListView.currentIndex().row()
            if row < len(self.store.available_images):
                self.controller.add_to_selected(self.store.available_images[row])

    def _on_remove_from_selected(self) -> None:
        """Handle remove from selected images button click."""
        self.logger.debug("Remove from selected button clicked")
        if hasattr(self.ui, "selectedImagesView") and self.ui.selectedImagesView.currentIndex().isValid():
            row = self.ui.selectedImagesView.currentIndex().row()
            if row < len(self.store.selected_images):
                self.controller.remove_from_selected(self.store.selected_images[row])

    def _on_delete(self) -> None:
        """Handle delete button click for image or folder."""
        self.logger.debug("Delete button clicked")
        if hasattr(self.ui, "treeWidget") and self.ui.treeWidget.currentItem():
            path = self.getFullPathFromItem(self.ui.treeWidget.currentItem())
            if path:
                self.controller.delete_image_or_folder(path)

    def updateControlSettings(self) -> None:
        """Update UI control settings from store."""
        self.logger.debug("Updating control settings UI")
        if hasattr(self.ui, "cloudsSpinBox"):
            self.ui.cloudsSpinBox.setValue(self.store.clouds_threshold)
        if hasattr(self.ui, "cloudShadowSpinBox"):
            self.ui.cloudShadowSpinBox.setValue(self.store.cloud_shadow_threshold)
        if hasattr(self.ui, "blurSpinBox"):
            self.ui.blurSpinBox.setValue(self.store.blur_threshold)
        if hasattr(self.ui, "discolorationSpinBox"):
            self.ui.discolorationSpinBox.setValue(self.store.discoloration_threshold)
        if hasattr(self.ui, "burnedOutSpinBox"):
            self.ui.burnedOutSpinBox.setValue(self.store.burned_out_threshold)
        if hasattr(self.ui, "glaresSpinBox"):
            self.ui.glaresSpinBox.setValue(self.store.glares_threshold)
        if hasattr(self.ui, "cloudsButton"):
            self.ui.cloudsButton.setChecked(self.store.flags["cloud"])
        if hasattr(self.ui, "cloudShadowButton"):
            self.ui.cloudShadowButton.setChecked(self.store.flags["cloud_shadow"])
        if hasattr(self.ui, "blurButton"):
            self.ui.blurButton.setChecked(self.store.flags["blur"])
        if hasattr(self.ui, "discolorationButton"):
            self.ui.discolorationButton.setChecked(self.store.flags["discoloration"])
        if hasattr(self.ui, "burnedOutButton"):
            self.ui.burnedOutButton.setChecked(self.store.flags["burned_out_areas"])
        if hasattr(self.ui, "glaresButton"):
            self.ui.glaresButton.setChecked(self.store.flags["glares"])
            
    def toggleInference(self):
        """Toggle between starting and stopping inference."""
        if not self.is_inference_running:
            self.logger.debug("Starting inference")
            self.is_inference_running = True
            self.retranslateUi()
            self.controller.inferenceStarted.emit()
            self.controller.run_qc()
        else:
            self.logger.debug("Stopping inference")
            self.is_inference_running = False
            self.retranslateUi()
            self.controller.stop_qc()
            self.controller.inferenceStopped.emit()

    def setup_defects_navigation(self):
        """Setup custom navigation for defects tree"""
        if hasattr(self.ui, "defects_tree"):
            self.ui.defects_tree.installEventFilter(self)

    def eventFilter(self, source, event):
        """Event filter to handle defects tree navigation"""
        if (source == self.ui.defects_tree and 
            event.type() == QEvent.KeyPress and
            hasattr(self.ui, "defects_tree") and 
            self.ui.defects_tree.isVisible()):
            
            key = event.key()
            if key in (Qt.Key_Up, Qt.Key_Down, Qt.Key_Left, Qt.Key_Right):
                return self.handle_defects_navigation(key)

        return super().eventFilter(source, event)

    def handle_defects_navigation(self, key):
        """Custom navigation logic for defects tree"""
        selected_items = self.ui.defects_tree.selectedItems()
        
        # If no selection, select first image or its first detector
        if not selected_items:
            if self.ui.defects_tree.topLevelItemCount() > 0:
                first_image = self.ui.defects_tree.topLevelItem(0)
                self.ui.defects_tree.setCurrentItem(first_image)
                self.ui.defects_tree.setFocus()
                if first_image.childCount() > 0:
                    self.ui.defects_tree.setCurrentItem(first_image.child(0))
                self.update_defect_view()
            return True
        
        current_item = selected_items[0]
        current_image = current_item.parent() if current_item.parent() else current_item
        top_level_index = self.ui.defects_tree.indexOfTopLevelItem(current_image)
        
        # Handle Up/Down keys - navigate between images, select first detector if available
        if key in (Qt.Key.Key_Up, Qt.Key.Key_Down):
            next_index = top_level_index - 1 if key == Qt.Key.Key_Up else top_level_index + 1
            if 0 <= next_index < self.ui.defects_tree.topLevelItemCount():
                next_image = self.ui.defects_tree.topLevelItem(next_index)
                self.ui.defects_tree.setCurrentItem(next_image)
                self.ui.defects_tree.setFocus()
                if next_image.childCount() > 0:
                    self.ui.defects_tree.setCurrentItem(next_image.child(0))
                    self.update_defect_view()
                return True
            return True  # At boundary, do nothing but consume event
        
        # Handle Left/Right keys - navigate between detectors within image
        elif key in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            if not current_item.parent():  # On image item
                if key == Qt.Key.Key_Right and current_image.childCount() > 0:
                    self.ui.defects_tree.setCurrentItem(current_image.child(0))
                    self.ui.defects_tree.setFocus()
                    self.update_defect_view()
                return True  # Left on image does nothing
            
            # On detector item
            current_index = current_image.indexOfChild(current_item)
            next_index = current_index - 1 if key == Qt.Key.Key_Left else current_index + 1
            if 0 <= next_index < current_image.childCount():
                next_detector = current_image.child(next_index)
                self.ui.defects_tree.setCurrentItem(next_detector)
                self.ui.defects_tree.setFocus()
                self.update_defect_view()
            return True  # At boundary, do nothing but consume event
        
        return False
       
    def populate_defects_tree(self) -> None:
        """Populate the defects tree based on inference results.
        Hierarchy: Image > Defects (colored by status).
        Images with defects (detector=True) are initially marked as 'Critical Defect'.
        Defect statuses are not initialized here; unset statuses are treated as 'Critical Defect' during computation.
        Statuses are stored as full strings, mapped to colors via color_key_to_status.
        """
        self.logger.debug("Populating defects tree")

        if not hasattr(self.ui, "defects_tree"):
            self.logger.warning("No defects_tree found in UI")
            return

        self.ui.defects_tree.clear()
        defect_type = (
            self.ui.defect_type_combo.currentText()
            if hasattr(self.ui, "defect_type_combo")
            else ""
        )

        # Use the stored inference results
        defect_samples = getattr(self.store, "defect_samples", {})

        for img_path, detectors in defect_samples.items():
            # Skip image if defect_type is selected but not present
            if defect_type and defect_type != "all":
                key = defect_type.lower().replace(" ", "_")
                if not detectors.get(key, False):  # True indicates defect
                    continue

            # Check for any defects (True values in boolean detectors)
            bool_detectors = {k: v for k, v in detectors.items() if isinstance(v, bool)}
            if not any(v for v in bool_detectors.values()):  # No defects (all False)
                continue

            # Add image node
            image_item = QTreeWidgetItem(self.ui.defects_tree, [Path(img_path).name])
            image_item.setData(0, Qt.ItemDataRole.UserRole, img_path)

            # Track defect types marked as critical to skip further samples (if applicable)
            processed_defect_types = set()

            # Add each defect present as child (do not initialize _status here)
            for det_name, present in bool_detectors.items():
                if (
                    present  # True indicates defect
                    and not det_name.endswith(("_status", "_comment"))
                    and det_name not in ["status", "comment"]
                ):
                    # Skip if defect type already marked as critical
                    if det_name in processed_defect_types:
                        continue

                    # Filter by selected defect type
                    if defect_type == "all" or det_name == defect_type.lower().replace(" ", "_"):
                        det_status = detectors.get(det_name + "_status", self.store.color_key_to_status["D"])
                        child = QTreeWidgetItem(image_item, [det_name])
                        self.apply_status_color(child, det_status)

                        # If defect is critical, skip further samples of this type
                        if det_status == self.store.color_key_to_status["D"]:
                            processed_defect_types.add(det_name)

            # Update image status based on child defect statuses (computes initial 'Critical Defect')
            self.update_image_status(image_item, detectors)

    def apply_status_color(self, item: QTreeWidgetItem, status: str) -> None:
        """Apply background color to a single item based on status.
        Status is the full string, mapped to color key for UI.
        """
        color_key = next((k for k, v in self.store.color_key_to_status.items() if v == status), "W")
        color = self.store.status_colors.get(color_key)
        if color:
            item.setBackground(0, QBrush(color))
        else:
            item.setBackground(0, QBrush())  # Reset if no status

    def update_image_status(self, image_item: QTreeWidgetItem, detectors: Dict) -> None:
        """Update the image status based on the statuses of its defect samples.
        Unset defect statuses are treated as 'Critical Defect'.
        'No Decision' (W) is treated as 'Critical Defect' for safety in status computation.
        Uses full status strings, mapped to colors via color_key_to_status.
        """
        img_path = image_item.data(0, Qt.ItemDataRole.UserRole)
        critical_status = self.store.color_key_to_status["D"]
        acceptable_status = self.store.color_key_to_status["S"]
        no_defect_status = self.store.color_key_to_status["A"]
        no_decision_status = self.store.color_key_to_status["W"]

        # Collect adjusted defect statuses (default to 'Critical Defect', treat 'No Decision' as 'Critical Defect')
        adjusted_statuses = []
        for det_name, present in detectors.items():
            if (
                isinstance(present, bool)
                and present  # True indicates defect
                and not det_name.endswith(("_status", "_comment"))
                and det_name not in ["status", "comment"]
            ):
                det_status = detectors.get(det_name + "_status", critical_status)
                if det_status == no_decision_status:
                    det_status = critical_status
                adjusted_statuses.append(det_status)

        # Determine image status based on adjusted statuses
        if not adjusted_statuses:
            return  # No defects, no status update needed

        if critical_status in adjusted_statuses:
            detectors["status"] = critical_status  # At least one critical defect
        elif acceptable_status in adjusted_statuses:
            detectors["status"] = acceptable_status  # At least one acceptable defect, no critical
        elif all(status == no_defect_status for status in adjusted_statuses):
            detectors["status"] = no_defect_status  # All defects are no defect
        else:
            detectors["status"] = no_decision_status  # Fallback (though unlikely with adjustments)

        # Apply the updated status color to the image
        self.apply_status_color(image_item, detectors["status"])

    def filter_defects_tree(self, defect_type: str) -> None:
        """Filter the defects tree based on selected defect type."""
        self.logger.debug(f"Filtering defects tree for type: {defect_type}")
        self.populate_defects_tree()

    def update_defect_view(self) -> None:
        """Update image views and comment when a defect item is selected."""
        self.logger.debug("Updating defect view")
        selected_items = self.ui.defects_tree.selectedItems()
        if not selected_items:
            return

        item = selected_items[0]
        parent = item.parent()
        if not parent:
            return  # Safety: only defect nodes should be selectable

        img_path = parent.data(0, Qt.ItemDataRole.UserRole)
        defect_type = item.text(0)

        if not img_path or not defect_type:
            return

        # Request controller to load combined image and emit signal
        self.controller.load_defect_mask(img_path, defect_type)

        # Load comment if exists in store
        comment = self.store.defect_samples.get(img_path, {}).get("comment", "")
        self.ui.source_comment_edit.setText(comment)

    def set_defect_status(self, status_key: str) -> None:
        """Set the status for the selected defect sample using the color key.
        Stores full status string and updates image status.
        """
        self.logger.debug(f"Setting defect status key: {status_key}")
        selected_items = self.ui.defects_tree.selectedItems()
        if not selected_items:
            return

        item = selected_items[0]
        parent_item = item.parent()
        if not parent_item:
            return  # Safety: ensure defect has a parent (image)

        img_path = parent_item.data(0, Qt.ItemDataRole.UserRole)
        defect_type = item.text(0)

        if not img_path or not defect_type:
            return

        # Map the status key to the full status string
        status = self.store.color_key_to_status.get(status_key, self.store.color_key_to_status["W"])

        # Store full status string in defect_samples
        if img_path in self.store.defect_samples:
            self.store.defect_samples[img_path][defect_type + "_status"] = status

        # Apply color to defect item
        self.apply_status_color(item, status)

        # Update image status based on all defect statuses
        self.update_image_status(parent_item, self.store.defect_samples[img_path])

        # Update counters
        self.update_counters()

    def update_counters(self) -> None:
        """Update detected and verified defects counters based on images.
        Detected count: Fixed number of images with any defects (detector=True, filtered by defect_type if not 'all').
        Verified count: Number of images where all defect statuses have been manually set to a decision other than 'No Decision' (A, S, or D).
        Verified count starts at 0 and increases only when all defects in an image are resolved (set to A, S, or D).
        This allows the user to equalize counters by resolving all defects.
        """
        self.logger.debug("Updating counters")
        
        defect_type = (
            self.ui.defect_type_combo.currentText()
            if hasattr(self.ui, "defect_type_combo")
            else ""
        )
        
        detected = 0
        verified = 0
        
        no_decision_status = self.store.color_key_to_status["W"]
        
        for img_path, detectors in self.store.defect_samples.items():
            bool_detectors = {k: v for k, v in detectors.items() if isinstance(v, bool)}
            
            # Check if the image has any defects (True values)
            has_defects = any(v for v in bool_detectors.values())
            if not has_defects:
                continue
            
            # Apply defect type filter
            if defect_type and defect_type != "all":
                key = defect_type.lower().replace(" ", "_")
                if not bool_detectors.get(key, False):  # False means no defect for this type
                    continue
            
            detected += 1
            
            # Check if all defects are resolved (status set and not 'No Decision')
            all_resolved = all(
                (det_name + "_status" in detectors) and (detectors[det_name + "_status"] != no_decision_status)
                for det_name, present in bool_detectors.items()
                if present
            )
            if all_resolved:
                verified += 1
        
        self.ui.detected_defects_count.setText(str(detected))
        self.ui.verified_defects_count.setText(str(verified))
           
    def comment_save_and_table_update(self) -> None:
        """Save the source image comment and update the report table."""
        self.save_comment()
        self.populate_report_table()

    def save_comment(self) -> None:
        """Save the source image comment."""
        self.logger.debug("Saving comment")
        comment = self.ui.source_comment_edit.text()
        selected_items = self.ui.defects_tree.selectedItems()
        if not selected_items:
            return

        item = selected_items[0]
        parent_item = item.parent()
        img_path = parent_item.data(0, Qt.ItemDataRole.UserRole)
        
        defect_type_data = item.text(0)
        defect_type = defect_type_data[1] if isinstance(defect_type_data, tuple) else defect_type_data
        
        if not img_path or not defect_type:
            return

        # save comment in store
        # Need to add detector level comment
        if img_path in self.store.defect_samples:
            self.store.defect_samples[img_path]["comment"] = comment
               
    def populate_report_table(self) -> None:
        """Populate the report table with all images and control results."""
        self.logger.debug("Populating report table")
        if not hasattr(self.ui, "report_table_view"):
            self.logger.warning("No report_table_view found in UI")
            return

        defect_samples = getattr(self.store, "defect_samples", {})

        # gather all detector names dynamically
        all_detectors = set()
        for detectors in defect_samples.values():
            all_detectors.update(k for k, v in detectors.items() if isinstance(v, bool))
        all_detectors = list(all_detectors)

        # build model
        headers = ["Image"] + all_detectors + ["Status", "Comment"]
        model = QStandardItemModel(0, len(headers))
        model.setHorizontalHeaderLabels(headers)

        for img_path, detectors in defect_samples.items():
            row = [QStandardItem(Path(img_path).name)]
            for det in all_detectors:
                val = detectors.get(det, True)  # default True = defect, True means defect is present
                item = QStandardItem("Defect" if val else "OK")
                item.setData(val, Qt.ItemDataRole.UserRole)
                row.append(item)
            row.append(QStandardItem(detectors.get("status", "")))
            row.append(QStandardItem(detectors.get("comment", "")))
            model.appendRow(row)

        self.ui.report_table_view.setModel(model)
