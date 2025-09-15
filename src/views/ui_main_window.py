# src/imageqc_gui/views/ui_main_window.py
from PySide6 import QtWidgets
from PySide6.QtWidgets import QTableView, QHeaderView, QDoubleSpinBox
from PySide6.QtGui import QAction, QStandardItemModel
from PySide6.QtCore import QStringListModel, Qt


class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        MainWindow.setObjectName("HIT-Image-QC")
        MainWindow.resize(1366, 768)

        # ----- Central widget + outer layout -----
        self.centralwidget = QtWidgets.QWidget(MainWindow)
        self.centralwidget.setObjectName("centralwidget")
        self.horizontalLayout = QtWidgets.QHBoxLayout(self.centralwidget)
        self.horizontalLayout.setObjectName("horizontalLayout")
        self.horizontalLayout.setContentsMargins(10, 10, 10, 10)

        # ----- Main top-level tabs -----
        self.tabWidget = QtWidgets.QTabWidget(self.centralwidget)
        self.tabWidget.setObjectName("tabWidget")

        # =========================
        # Tab: Data
        # =========================
        self.tab = QtWidgets.QWidget()
        self.tab.setObjectName("tab")
        self.mainLayout = QtWidgets.QVBoxLayout(self.tab)
        self.mainLayout.setObjectName("mainLayout")
        self.mainLayout.setContentsMargins(10, 10, 10, 10)
        self.mainLayout.setSpacing(10)

        # Top (import + text areas)
        self.topLayout = QtWidgets.QVBoxLayout()
        self.topLayout.setObjectName("topLayout")
        self.topLayout.setAlignment(Qt.AlignmentFlag.AlignHCenter)

        self.topContainer = QtWidgets.QWidget()
        self.topContainer.setObjectName("topContainer")
        self.topContainerLayout = QtWidgets.QVBoxLayout(self.topContainer)
        self.topContainerLayout.setObjectName("topContainerLayout")
        self.topContainerLayout.setSpacing(8)

        self.pushButton = QtWidgets.QPushButton(self.topContainer)
        self.pushButton.setObjectName("pushButton")
        self.topContainerLayout.addWidget(self.pushButton)

        self.textEdit_2 = QtWidgets.QTextEdit(self.topContainer)
        self.textEdit_2.setObjectName("textEdit_2")
        self.topContainerLayout.addWidget(self.textEdit_2)

        self.textEdit = QtWidgets.QTextEdit(self.topContainer)
        self.textEdit.setObjectName("textEdit")
        self.topContainerLayout.addWidget(self.textEdit)

        self.topLayout.addWidget(self.topContainer)
        self.mainLayout.addLayout(self.topLayout, 1)

        # Bottom: folder tree + right tab (list / map)
        self.bottomLayout = QtWidgets.QHBoxLayout()
        self.bottomLayout.setObjectName("bottomLayout")
        self.bottomLayout.setSpacing(10)

        # Left: tree + add/delete
        self.treeContainer = QtWidgets.QWidget(self.tab)
        self.treeContainer.setObjectName("treeContainer")
        self.treeContainerLayout = QtWidgets.QVBoxLayout(self.treeContainer)
        self.treeContainerLayout.setObjectName("treeContainerLayout")
        self.treeContainerLayout.setContentsMargins(0, 0, 0, 0)
        self.treeContainerLayout.setSpacing(8)

        self.treeWidget = QtWidgets.QTreeWidget(self.treeContainer)
        self.treeWidget.setObjectName("treeWidget")
        self.treeWidget.setColumnCount(1)
        self.treeWidget.setHeaderLabels(["Folders"])
        self.treeContainerLayout.addWidget(self.treeWidget)

        self.buttonLayout = QtWidgets.QHBoxLayout()
        self.buttonLayout.setObjectName("buttonLayout")
        self.addButton = QtWidgets.QPushButton(self.treeContainer)
        self.addButton.setObjectName("addButton")
        self.buttonLayout.addWidget(self.addButton)
        self.deleteButton = QtWidgets.QPushButton(self.treeContainer)
        self.deleteButton.setObjectName("deleteButton")
        self.buttonLayout.addWidget(self.deleteButton)
        self.treeContainerLayout.addLayout(self.buttonLayout)

        self.bottomLayout.addWidget(self.treeContainer, 1)

        # Right: List/Preview tabs
        self.tabWidget_2 = QtWidgets.QTabWidget(self.tab)
        self.tabWidget_2.setObjectName("tabWidget_2")

        # List tab
        self.tab_3 = QtWidgets.QWidget()
        self.tab_3.setObjectName("tab_3")
        self.tab_3_layout = QtWidgets.QVBoxLayout(self.tab_3)
        self.tab_3_layout.setObjectName("tab_3_layout")
        self.tab_3_layout.setContentsMargins(0, 0, 0, 0)
        self.tab_3_layout.setSpacing(8)

        self.listWidget = QtWidgets.QListWidget(self.tab_3)
        self.listWidget.setObjectName("listWidget")
        self.tab_3_layout.addWidget(self.listWidget)

        self.removeImageButton = QtWidgets.QPushButton(self.tab_3)
        self.removeImageButton.setObjectName("removeImageButton")
        self.tab_3_layout.addWidget(self.removeImageButton)

        self.tabWidget_2.addTab(self.tab_3, "List")

        # Map preview tab
        self.tab_4 = QtWidgets.QWidget()
        self.tab_4.setObjectName("tab_4")
        self.tab_4_layout = QtWidgets.QVBoxLayout(self.tab_4)
        self.tab_4_layout.setObjectName("tab_4_layout")
        self.tab_4_layout.setContentsMargins(0, 0, 0, 0)

        self.imageLabel = QtWidgets.QLabel(self.tab_4)
        self.imageLabel.setObjectName("imageLabel")
        self.imageLabel.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.tab_4_layout.addWidget(self.imageLabel)

        self.tabWidget_2.addTab(self.tab_4, "Map preview")

        self.bottomLayout.addWidget(self.tabWidget_2, 1)
        self.mainLayout.addLayout(self.bottomLayout, 3)

        self.tabWidget.addTab(self.tab, "Data")

        # =========================
        # Tab: Image control
        # =========================
        self.tab_2 = QtWidgets.QWidget()
        self.tab_2.setObjectName("tab_2")
        self.tab_2_layout = QtWidgets.QHBoxLayout(self.tab_2)
        self.tab_2_layout.setObjectName("tab_2_layout")
        self.tab_2_layout.setContentsMargins(10, 10, 10, 10)
        self.tab_2_layout.setSpacing(10)

        # Left column: selected images + available list
        self.leftContainer = QtWidgets.QWidget(self.tab_2)
        self.leftContainer.setObjectName("leftContainer")
        self.leftLayout = QtWidgets.QVBoxLayout(self.leftContainer)
        self.leftLayout.setObjectName("leftLayout")
        self.leftLayout.setSpacing(8)

        # Selected images (top, table view)
        self.selectedImagesLabel = QtWidgets.QLabel(self.leftContainer)
        self.selectedImagesLabel.setObjectName("selectedImagesLabel")
        self.selectedImagesLabel.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.leftLayout.addWidget(self.selectedImagesLabel)

        self.selectedImagesView = QTableView(self.leftContainer)
        self.selectedImagesView.setObjectName("selectedImagesView")
        self.selectedImagesModel = QStandardItemModel()
        self.selectedImagesModel.setHorizontalHeaderLabels([
            "Name", "Size", "Type", "Cloud Shadow", "Blur", "Cloud",
            "Discoloration", "Burned Out Areas", "Glares"
        ])
        self.selectedImagesView.setModel(self.selectedImagesModel)
        self.selectedImagesView.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.selectedImagesView.horizontalHeader().setMinimumSectionSize(100)
        self.selectedImagesView.setSortingEnabled(True)
        self.selectedImagesView.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.selectedImagesView.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.leftLayout.addWidget(self.selectedImagesView)

        # Between buttons
        self.buttonContainer = QtWidgets.QWidget(self.leftContainer)
        self.buttonContainer.setObjectName("buttonContainer")
        self.buttonLayout2 = QtWidgets.QHBoxLayout(self.buttonContainer)
        self.buttonLayout2.setObjectName("buttonLayout2")
        self.buttonLayout2.setSpacing(8)
        self.buttonLayout2.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.addAllToSelectedButton = QtWidgets.QPushButton(self.buttonContainer)
        self.addAllToSelectedButton.setObjectName("addAllToSelectedButton")
        self.buttonLayout2.addWidget(self.addAllToSelectedButton)

        self.addToSelectedButton = QtWidgets.QPushButton(self.buttonContainer)
        self.addToSelectedButton.setObjectName("addToSelectedButton")
        self.buttonLayout2.addWidget(self.addToSelectedButton)

        self.removeFromSelectedButton = QtWidgets.QPushButton(self.buttonContainer)
        self.removeFromSelectedButton.setObjectName("removeFromSelectedButton")
        self.buttonLayout2.addWidget(self.removeFromSelectedButton)

        self.removeAllFromSelectedButton = QtWidgets.QPushButton(self.buttonContainer)
        self.removeAllFromSelectedButton.setObjectName("removeAllFromSelectedButton")
        self.buttonLayout2.addWidget(self.removeAllFromSelectedButton)

        self.leftLayout.addWidget(self.buttonContainer)

        # Available images (bottom, list view)
        self.availableImagesLabel = QtWidgets.QLabel(self.leftContainer)
        self.availableImagesLabel.setObjectName("availableImagesLabel")
        self.availableImagesLabel.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.leftLayout.addWidget(self.availableImagesLabel)

        self.imageListView = QtWidgets.QListView(self.leftContainer)
        self.imageListView.setObjectName("imageListView")
        self.imageModel = QStringListModel()
        self.imageListView.setModel(self.imageModel)
        self.leftLayout.addWidget(self.imageListView)

        self.tab_2_layout.addWidget(self.leftContainer, 1)

        # Right column: control tabs + start
        self.rightContainer = QtWidgets.QWidget(self.tab_2)
        self.rightContainer.setObjectName("rightContainer")
        self.rightLayout = QtWidgets.QVBoxLayout(self.rightContainer)
        self.rightLayout.setObjectName("rightLayout")
        self.rightLayout.setSpacing(8)

        self.controlTabWidget = QtWidgets.QTabWidget(self.rightContainer)
        self.controlTabWidget.setObjectName("controlTabWidget")

        # Radiometric tab
        self.radiometricTab = QtWidgets.QWidget()
        self.radiometricTab.setObjectName("radiometricTab")
        self.radiometricLayout = QtWidgets.QVBoxLayout(self.radiometricTab)
        self.radiometricLayout.setObjectName("radiometricLayout")
        self.radiometricLayout.setContentsMargins(10, 10, 10, 10)
        self.radiometricLayout.setSpacing(10)

        # Control settings group (thresholds)
        self.controlSettingsContainer = QtWidgets.QWidget(self.radiometricTab)
        self.controlSettingsContainer.setObjectName("controlSettingsContainer")
        self.controlSettingsLayout = QtWidgets.QVBoxLayout(self.controlSettingsContainer)
        self.controlSettingsLayout.setObjectName("controlSettingsLayout")
        self.controlSettingsLayout.setSpacing(8)

        self.controlSettingsLabel = QtWidgets.QLabel(self.controlSettingsContainer)
        self.controlSettingsLabel.setObjectName("controlSettingsLabel")
        self.controlSettingsLabel.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.controlSettingsLayout.addWidget(self.controlSettingsLabel)

        # Clouds
        self.cloudsRow = QtWidgets.QHBoxLayout()
        self.cloudsLabel = QtWidgets.QLabel(self.controlSettingsContainer)
        self.cloudsRow.addWidget(self.cloudsLabel)
        self.cloudsSpinBox = QDoubleSpinBox(self.controlSettingsContainer)
        self.cloudsSpinBox.setObjectName("cloudsSpinBox")
        self.cloudsSpinBox.setRange(0.0, 1.0)
        self.cloudsSpinBox.setSingleStep(0.1)
        self.cloudsSpinBox.setValue(0.5)
        self.cloudsRow.addWidget(self.cloudsSpinBox)
        self.cloudsDefaultButton = QtWidgets.QPushButton(self.controlSettingsContainer)
        self.cloudsDefaultButton.setObjectName("cloudsDefaultButton")
        self.cloudsRow.addWidget(self.cloudsDefaultButton)
        self.controlSettingsLayout.addLayout(self.cloudsRow)

        # Cloud Shadow
        self.cloudShadowRow = QtWidgets.QHBoxLayout()
        self.cloudShadowLabel = QtWidgets.QLabel(self.controlSettingsContainer)
        self.cloudShadowRow.addWidget(self.cloudShadowLabel)
        self.cloudShadowSpinBox = QDoubleSpinBox(self.controlSettingsContainer)
        self.cloudShadowSpinBox.setObjectName("cloudShadowSpinBox")
        self.cloudShadowSpinBox.setRange(0.0, 1.0)
        self.cloudShadowSpinBox.setSingleStep(0.1)
        self.cloudShadowSpinBox.setValue(0.5)
        self.cloudShadowRow.addWidget(self.cloudShadowSpinBox)
        self.cloudShadowDefaultButton = QtWidgets.QPushButton(self.controlSettingsContainer)
        self.cloudShadowDefaultButton.setObjectName("cloudShadowDefaultButton")
        self.cloudShadowRow.addWidget(self.cloudShadowDefaultButton)
        self.controlSettingsLayout.addLayout(self.cloudShadowRow)

        # Blur
        self.blurRow = QtWidgets.QHBoxLayout()
        self.blurLabel = QtWidgets.QLabel(self.controlSettingsContainer)
        self.blurRow.addWidget(self.blurLabel)
        self.blurSpinBox = QDoubleSpinBox(self.controlSettingsContainer)
        self.blurSpinBox.setObjectName("blurSpinBox")
        self.blurSpinBox.setRange(0.0, 1.0)
        self.blurSpinBox.setSingleStep(0.1)
        self.blurSpinBox.setValue(0.5)
        self.blurRow.addWidget(self.blurSpinBox)
        self.blurDefaultButton = QtWidgets.QPushButton(self.controlSettingsContainer)
        self.blurDefaultButton.setObjectName("blurDefaultButton")
        self.blurRow.addWidget(self.blurDefaultButton)
        self.controlSettingsLayout.addLayout(self.blurRow)

        # Discoloration
        self.discolorationRow = QtWidgets.QHBoxLayout()
        self.discolorationLabel = QtWidgets.QLabel(self.controlSettingsContainer)
        self.discolorationRow.addWidget(self.discolorationLabel)
        self.discolorationSpinBox = QDoubleSpinBox(self.controlSettingsContainer)
        self.discolorationSpinBox.setObjectName("discolorationSpinBox")
        self.discolorationSpinBox.setRange(0.0, 1.0)
        self.discolorationSpinBox.setSingleStep(0.1)
        self.discolorationSpinBox.setValue(0.5)
        self.discolorationRow.addWidget(self.discolorationSpinBox)
        self.discolorationDefaultButton = QtWidgets.QPushButton(self.controlSettingsContainer)
        self.discolorationDefaultButton.setObjectName("discolorationDefaultButton")
        self.discolorationRow.addWidget(self.discolorationDefaultButton)
        self.controlSettingsLayout.addLayout(self.discolorationRow)

        # Burned Out Areas
        self.burnedOutRow = QtWidgets.QHBoxLayout()
        self.burnedOutLabel = QtWidgets.QLabel(self.controlSettingsContainer)
        self.burnedOutRow.addWidget(self.burnedOutLabel)
        self.burnedOutSpinBox = QDoubleSpinBox(self.controlSettingsContainer)
        self.burnedOutSpinBox.setObjectName("burnedOutSpinBox")
        self.burnedOutSpinBox.setRange(0.0, 1.0)
        self.burnedOutSpinBox.setSingleStep(0.1)
        self.burnedOutSpinBox.setValue(0.5)
        self.burnedOutRow.addWidget(self.burnedOutSpinBox)
        self.burnedOutDefaultButton = QtWidgets.QPushButton(self.controlSettingsContainer)
        self.burnedOutDefaultButton.setObjectName("burnedOutDefaultButton")
        self.burnedOutRow.addWidget(self.burnedOutDefaultButton)
        self.controlSettingsLayout.addLayout(self.burnedOutRow)

        # Glares
        self.glaresRow = QtWidgets.QHBoxLayout()
        self.glaresLabel = QtWidgets.QLabel(self.controlSettingsContainer)
        self.glaresRow.addWidget(self.glaresLabel)
        self.glaresSpinBox = QDoubleSpinBox(self.controlSettingsContainer)
        self.glaresSpinBox.setObjectName("glaresSpinBox")
        self.glaresSpinBox.setRange(0.0, 1.0)
        self.glaresSpinBox.setSingleStep(0.1)
        self.glaresSpinBox.setValue(0.5)
        self.glaresRow.addWidget(self.glaresSpinBox)
        self.glaresDefaultButton = QtWidgets.QPushButton(self.controlSettingsContainer)
        self.glaresDefaultButton.setObjectName("glaresDefaultButton")
        self.glaresRow.addWidget(self.glaresDefaultButton)
        self.controlSettingsLayout.addLayout(self.glaresRow)

        self.controlSettingsLayout.addStretch()
        self.radiometricLayout.addWidget(self.controlSettingsContainer)

        # Control types (flags)
        self.controlTypesContainer = QtWidgets.QWidget(self.radiometricTab)
        self.controlTypesContainer.setObjectName("controlTypesContainer")
        self.controlTypesLayout = QtWidgets.QVBoxLayout(self.controlTypesContainer)
        self.controlTypesLayout.setObjectName("controlTypesLayout")
        self.controlTypesLayout.setSpacing(8)

        self.controlTypesLabel = QtWidgets.QLabel(self.controlTypesContainer)
        self.controlTypesLabel.setObjectName("controlTypesLabel")
        self.controlTypesLabel.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.controlTypesLayout.addWidget(self.controlTypesLabel)

        self.flagGridLayout = QtWidgets.QGridLayout()
        self.flagGridLayout.setObjectName("flagGridLayout")
        self.flagGridLayout.setSpacing(8)

        self.cloudsButton = QtWidgets.QPushButton(self.controlTypesContainer)
        self.cloudsButton.setObjectName("cloudsButton")
        self.cloudsButton.setCheckable(True)
        self.flagGridLayout.addWidget(self.cloudsButton, 0, 0)

        self.cloudShadowButton = QtWidgets.QPushButton(self.controlTypesContainer)
        self.cloudShadowButton.setObjectName("cloudShadowButton")
        self.cloudShadowButton.setCheckable(True)
        self.flagGridLayout.addWidget(self.cloudShadowButton, 0, 1)

        self.blurButton = QtWidgets.QPushButton(self.controlTypesContainer)
        self.blurButton.setObjectName("blurButton")
        self.blurButton.setCheckable(True)
        self.flagGridLayout.addWidget(self.blurButton, 1, 0)

        self.discolorationButton = QtWidgets.QPushButton(self.controlTypesContainer)
        self.discolorationButton.setObjectName("discolorationButton")
        self.discolorationButton.setCheckable(True)
        self.flagGridLayout.addWidget(self.discolorationButton, 1, 1)

        self.burnedOutButton = QtWidgets.QPushButton(self.controlTypesContainer)
        self.burnedOutButton.setObjectName("burnedOutButton")
        self.burnedOutButton.setCheckable(True)
        self.flagGridLayout.addWidget(self.burnedOutButton, 2, 0)

        self.glaresButton = QtWidgets.QPushButton(self.controlTypesContainer)
        self.glaresButton.setObjectName("glaresButton")
        self.glaresButton.setCheckable(True)
        self.flagGridLayout.addWidget(self.glaresButton, 2, 1)

        self.controlTypesLayout.addLayout(self.flagGridLayout)

        self.controlButtonsLayout = QtWidgets.QHBoxLayout()
        self.controlButtonsLayout.setObjectName("controlButtonsLayout")
        self.controlButtonsLayout.setSpacing(8)

        self.selectAllButton = QtWidgets.QPushButton(self.controlTypesContainer)
        self.selectAllButton.setObjectName("selectAllButton")
        self.controlButtonsLayout.addWidget(self.selectAllButton)

        self.removeAllButton = QtWidgets.QPushButton(self.controlTypesContainer)
        self.removeAllButton.setObjectName("removeAllButton")
        self.controlButtonsLayout.addWidget(self.removeAllButton)

        self.controlTypesLayout.addLayout(self.controlButtonsLayout)
        self.controlTypesLayout.addStretch()

        self.radiometricLayout.addWidget(self.controlTypesContainer)

        self.controlTabWidget.addTab(self.radiometricTab, "Radiometric control")

        # Geometric tab (placeholder)
        self.geometricTab = QtWidgets.QWidget()
        self.geometricTab.setObjectName("geometricTab")
        self.controlTabWidget.addTab(self.geometricTab, "Geometric control")

        self.rightLayout.addWidget(self.controlTabWidget)

        # Start Control
        self.startControlButton = QtWidgets.QPushButton(self.rightContainer)
        self.startControlButton.setObjectName("startControlButton")
        self.rightLayout.addWidget(self.startControlButton)

        self.tab_2_layout.addWidget(self.rightContainer, 1)

        self.tabWidget.addTab(self.tab_2, "Image control")

        # =========================
        # Tab: Control verification
        # =========================
        self.tab_control_verification = QtWidgets.QWidget()
        self.tab_control_verification.setObjectName("tab_control_verification")
        self.control_verification_layout = QtWidgets.QHBoxLayout(self.tab_control_verification)
        self.control_verification_layout.setObjectName("control_verification_layout")
        self.control_verification_layout.setContentsMargins(10, 10, 10, 10)
        self.control_verification_layout.setSpacing(10)

        # Left section: Defect types combo + defects selection tree (4.1 and 4.4)
        self.left_container = QtWidgets.QWidget(self.tab_control_verification)
        self.left_container.setObjectName("left_container")
        self.left_layout = QtWidgets.QVBoxLayout(self.left_container)
        self.left_layout.setObjectName("left_layout")
        self.left_layout.setContentsMargins(0, 0, 0, 0)
        self.left_layout.setSpacing(8)

        # Defect types selection popup (combo box above tree)
        self.defect_type_combo = QtWidgets.QComboBox(self.left_container)
        self.defect_type_combo.setObjectName("defect_type_combo")
        self.defect_type_combo.addItems([
            "all", "cloud", "cloud_shadow", "blur", "discolor", 
            "boa", "glare"
        ])
        self.left_layout.addWidget(self.defect_type_combo)

        # Defects selection tree
        self.defects_tree = QtWidgets.QTreeWidget(self.left_container)
        self.defects_tree.setObjectName("defects_tree")
        self.defects_tree.setColumnCount(1)
        self.defects_tree.setHeaderLabels(["Name"])
        self.defects_tree.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        self.left_layout.addWidget(self.defects_tree)

        self.control_verification_layout.addWidget(self.left_container, 1)

        # Right section: Counters + sub-tabs + bottom (comment + buttons)
        self.right_container = QtWidgets.QWidget(self.tab_control_verification)
        self.right_container.setObjectName("right_container")
        self.right_layout = QtWidgets.QVBoxLayout(self.right_container)
        self.right_layout.setObjectName("right_layout")
        self.right_layout.setSpacing(8)

        # Defects counters (4.5)
        self.counters_layout = QtWidgets.QHBoxLayout()
        self.counters_layout.setObjectName("counters_layout")
        self.counters_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)

        self.detected_defects_label = QtWidgets.QLabel(self.right_container)
        self.detected_defects_label.setObjectName("detected_defects_label")
        self.detected_defects_label.setText("Detected defects:")
        self.counters_layout.addWidget(self.detected_defects_label)

        self.detected_defects_count = QtWidgets.QLabel(self.right_container)
        self.detected_defects_count.setObjectName("detected_defects_count")
        self.detected_defects_count.setText("0")
        self.counters_layout.addWidget(self.detected_defects_count)

        self.verified_defects_label = QtWidgets.QLabel(self.right_container)
        self.verified_defects_label.setObjectName("verified_defects_label")
        self.verified_defects_label.setText("Verified defects:")
        self.counters_layout.addWidget(self.verified_defects_label)

        self.verified_defects_count = QtWidgets.QLabel(self.right_container)
        self.verified_defects_count.setObjectName("verified_defects_count")
        self.verified_defects_count.setText("0")
        self.counters_layout.addWidget(self.verified_defects_count)

        self.right_layout.addLayout(self.counters_layout)

        # Sub-tabs: Image, Report, Map (4.6)
        self.verification_tab_widget = QtWidgets.QTabWidget(self.right_container)
        self.verification_tab_widget.setObjectName("verification_tab_widget")

        # Image sub-tab (shows combined source and defect mask as single image)
        self.image_sub_tab = QtWidgets.QWidget()
        self.image_sub_tab.setObjectName("image_sub_tab")
        self.image_sub_layout = QtWidgets.QHBoxLayout(self.image_sub_tab)
        self.image_sub_layout.setObjectName("image_sub_layout")
        self.image_sub_layout.setContentsMargins(0, 0, 0, 0)
        self.image_sub_layout.setSpacing(10)

        self.combined_image_label = QtWidgets.QLabel(self.image_sub_tab)
        self.combined_image_label.setObjectName("combined_image_label")
        
        # Expands with layout
        self.combined_image_label.setSizePolicy(
            QtWidgets.QSizePolicy.Policy.Expanding, QtWidgets.QSizePolicy.Policy.Expanding
        )
        self.combined_image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.combined_image_label.setScaledContents(False)
        self.image_sub_layout.addWidget(self.combined_image_label, 1)

        self.verification_tab_widget.addTab(self.image_sub_tab, "Image")

        # Report sub-tab (table with control results)
        self.report_sub_tab = QtWidgets.QWidget()
        self.report_sub_tab.setObjectName("report_sub_tab")
        self.report_sub_layout = QtWidgets.QVBoxLayout(self.report_sub_tab)
        self.report_sub_layout.setObjectName("report_sub_layout")
        self.report_sub_layout.setContentsMargins(0, 0, 0, 0)

        self.report_table_view = QTableView(self.report_sub_tab)
        self.report_table_view.setObjectName("report_table_view")
        self.report_table_view.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.report_table_view.setSortingEnabled(True)
        self.report_sub_layout.addWidget(self.report_table_view)

        self.verification_tab_widget.addTab(self.report_sub_tab, "Report")

        # Map sub-tab (placeholder for map view)
        self.map_sub_tab = QtWidgets.QWidget()
        self.map_sub_tab.setObjectName("map_sub_tab")
        self.map_sub_layout = QtWidgets.QVBoxLayout(self.map_sub_tab)
        self.map_sub_layout.setObjectName("map_sub_layout")
        self.map_sub_layout.setContentsMargins(0, 0, 0, 0)

        self.map_label = QtWidgets.QLabel(self.map_sub_tab)
        self.map_label.setObjectName("map_label")
        self.map_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.map_sub_layout.addWidget(self.map_label)

        self.verification_tab_widget.addTab(self.map_sub_tab, "Map")

        self.right_layout.addWidget(self.verification_tab_widget, 1)

        # Bottom section: Source image comment (4.3) + decision buttons (4.2)
        self.bottom_layout = QtWidgets.QHBoxLayout()
        self.bottom_layout.setObjectName("bottom_layout")
        self.bottom_layout.setSpacing(10)

        # Comment section
        self.comment_container = QtWidgets.QWidget(self.right_container)
        self.comment_container.setObjectName("comment_container")
        self.comment_layout = QtWidgets.QHBoxLayout(self.comment_container)
        self.comment_layout.setObjectName("comment_layout")
        self.comment_layout.setContentsMargins(0, 0, 0, 0)
        self.comment_layout.setSpacing(8)

        self.source_comment_label = QtWidgets.QLabel(self.comment_container)
        self.source_comment_label.setObjectName("source_comment_label")
        self.source_comment_label.setText("Source image comment:")
        self.comment_layout.addWidget(self.source_comment_label)

        self.source_comment_edit = QtWidgets.QLineEdit(self.comment_container)
        self.source_comment_edit.setObjectName("source_comment_edit")
        self.source_comment_edit.setPlaceholderText("Enter comment")
        self.comment_layout.addWidget(self.source_comment_edit)

        self.bottom_layout.addWidget(self.comment_container)
        self.bottom_layout.addStretch(1)

        # Decision buttons
        self.decision_buttons_layout = QtWidgets.QHBoxLayout()
        self.decision_buttons_layout.setObjectName("decision_buttons_layout")
        self.decision_buttons_layout.setSpacing(8)

        self.no_decision_button = QtWidgets.QPushButton(self.right_container)
        self.no_decision_button.setObjectName("no_decision_button")
        self.no_decision_button.setText("W No decision")
        self.decision_buttons_layout.addWidget(self.no_decision_button)

        self.no_defect_button = QtWidgets.QPushButton(self.right_container)
        self.no_defect_button.setObjectName("no_defect_button")
        self.no_defect_button.setText("A No defect")
        self.decision_buttons_layout.addWidget(self.no_defect_button)

        self.acceptable_defect_button = QtWidgets.QPushButton(self.right_container)
        self.acceptable_defect_button.setObjectName("acceptable_defect_button")
        self.acceptable_defect_button.setText("S Acceptable defect")
        self.decision_buttons_layout.addWidget(self.acceptable_defect_button)

        self.critical_defect_button = QtWidgets.QPushButton(self.right_container)
        self.critical_defect_button.setObjectName("critical_defect_button")
        self.critical_defect_button.setText("D Critical defect")
        self.decision_buttons_layout.addWidget(self.critical_defect_button)

        self.bottom_layout.addLayout(self.decision_buttons_layout)

        self.right_layout.addLayout(self.bottom_layout)

        self.control_verification_layout.addWidget(self.right_container, 2)

        self.tabWidget.addTab(self.tab_control_verification, "Control verification")

        self.horizontalLayout.addWidget(self.tabWidget)
        MainWindow.setCentralWidget(self.centralwidget)

        # ----- Menus + StatusBar -----
        self.menubar = QtWidgets.QMenuBar(MainWindow)
        self.menubar.setObjectName("menubar")
        MainWindow.setMenuBar(self.menubar)

        self.menuImage_QC = QtWidgets.QMenu(self.menubar)
        self.menuImage_QC.setObjectName("menuImage_QC")
        self.menuData = QtWidgets.QMenu(self.menubar)
        self.menuData.setObjectName("menuData")
        self.menuView = QtWidgets.QMenu(self.menubar)
        self.menuView.setObjectName("menuView")
        self.menuHelp = QtWidgets.QMenu(self.menubar)
        self.menuHelp.setObjectName("menuHelp")

        self.menubar.addAction(self.menuImage_QC.menuAction())
        self.menubar.addAction(self.menuData.menuAction())
        self.menubar.addAction(self.menuView.menuAction())
        self.menubar.addAction(self.menuHelp.menuAction())

        self.statusbar = QtWidgets.QStatusBar(MainWindow)
        self.statusbar.setObjectName("statusbar")
        MainWindow.setStatusBar(self.statusbar)

        self.actionNew = QAction(MainWindow)
        self.actionNew.setObjectName("actionNew")
        self.actionOpen = QAction(MainWindow)
        self.actionOpen.setObjectName("actionOpen")
        self.actionSave = QAction(MainWindow)
        self.actionSave.setObjectName("actionSave")
        self.actionExit = QAction(MainWindow)
        self.actionExit.setObjectName("actionExit")

        self.menuImage_QC.addAction(self.actionNew)
        self.menuImage_QC.addAction(self.actionOpen)
