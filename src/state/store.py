from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Dict, Any, Optional, Union
from PySide6.QtCore import Signal, QObject
from PySide6.QtGui import QColor
from imageqc_gui.adapters.logging_config import setup_logging, logging
from imageqc_gui.adapters.generic_csv_manager import GenericCSVManager

@dataclass
class Store(QObject):
    # Signals
    imagesUpdated = Signal()  # Emitted when available_images or selected_images change
    controlsUpdated = Signal()  # Emitted when thresholds or flags change

    # Fields
    base_path: Optional[Path] = None
    image_paths: List[str] = field(default_factory=list)
    available_images: List[str] = field(default_factory=list)
    selected_images: List[str] = field(default_factory=list)
    inference_results: List[Dict[str, Union[str, bool]]] = field(default_factory=list)
    defect_samples: Dict[str, Dict[str, bool]] = field(default_factory=dict)
    inference_mask_paths: Dict[str, Dict[str, str]] = field(default_factory=dict)
    output_dir: Optional[Path] = None
    csv_manager: Optional[GenericCSVManager] = None

    # Thresholds
    clouds_threshold: float = 0.5
    cloud_shadow_threshold: float = 0.5
    blur_threshold: float = 0.5
    discoloration_threshold: float = 0.5
    burned_out_threshold: float = 0.5
    glares_threshold: float = 0.5

    # Enabled flags
    flags: Dict[str, bool] = field(default_factory=lambda: {
        "cloud": False,
        "cloud_shadow": False,
        "blur": False,
        "discoloration": False,
        "burned_out_areas": False,
        "glares": False
    })
    
    # Map internal keys to table column indices
    KEY_TO_COLUMN: Dict[str, int] = field(default_factory=lambda: {
        "cloud": 0,
        "cloud_shadow": 1,
        "blur": 2,
        "discoloration": 3,
        "burned_out_areas": 4,
        "glares": 5
    })
    
    status_colors: Dict[str, QColor] = field(default_factory=lambda: {
        "W": QColor("#7D7D7D"),  # Gray (No Decision)
        "A": QColor("#3FB460"),  # Green (No Defect)
        "S": QColor("#928D00"),  # Yellow (Acceptable Defect)
        "D": QColor("#DC3D3D"),  # Red (Critical Defect)
    })
    
    color_key_to_status: Dict[str, str] = field(default_factory=lambda: {
        "W": "No Decision",
        "A": "No Defect",
        "S": "Acceptable Defect",
        "D": "Critical Defect"
    })

    def __post_init__(self) -> None:
        """Initialize QObject and logger after dataclass initialization."""
        super().__init__()
        setup_logging(console_level=logging.DEBUG)
        self.logger = logging.getLogger(f"HIT_Image_QC.{self.__class__.__name__}")
        self.logger.debug("Store initialized")