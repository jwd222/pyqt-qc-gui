# quality_gui/controllers/quality_controller.py
from pathlib import Path
from typing import Tuple, Dict, Any, Optional
import threading
from threading import Lock
import numpy as np

from PySide6.QtCore import Qt, QObject, Signal
from PySide6.QtGui import QPixmap, QImage

from imageqc_gui.adapters.logging_config import setup_logging, logging
from imageqc_gui.adapters.commands import load_image_scaled, run_detector_batch_streaming
from imageqc_gui.adapters.exceptions import FileNotFoundCustomError, InvalidInputCustomError, InferenceError, SaveError, CustomError
from imageqc_gui.adapters.task_runner_manager import TaskRunnerManager
from imageqc_gui.adapters.generic_csv_manager import GenericCSVManager

from photogram.imageio.factory import ImageIOFactory

import debugpy

class QualityController(QObject):
    # Signals for view (MainWindow) to connect to
    imageLoaded = Signal(QPixmap)               # Emitted when an image preview is loaded
    imageLoadError = Signal(str)                # Emitted on image load failure
    resultUpdated = Signal(str, str, bool)    # image_path, control_type, value
    
    inferenceStarted = Signal()                 # Emitted when QC starts
    inferenceFinished = Signal()                # Emitted to signal completion of inference
    inferenceError = Signal(str)                # General error signal
    inferenceStopped = Signal()
    
    folderSelected = Signal(str)                # Emitted after folder selection
    appClosing = Signal()                       # Emitted to signal app closure
    
    combinedImageLoaded = Signal(QImage)        # Emitted the combined QImage to the MainWindow
    
    final_qc_result_schema: Dict[str, Any] = {
        "name": str,
        "cloud": bool,
        "cloud_shadow": bool,
        "blur": bool
    }

    def __init__(
        self,
        store: 'Store',
        file_picker: 'FilePicker',
        logger: Optional[logging.Logger] = None
    ) -> None:
        """Initialize controller with dependencies.

        Args:
            store: Store instance for managing application state.
            file_picker: FilePicker instance for file dialogs.
            logger: Optional logger; defaults to setup_logging() if None.
        """
        super().__init__()
        self.store = store
        self.file_picker = file_picker
        self.store_lock = Lock()
        
        # Ensure logging is configured
        if logger is None:
            setup_logging(console_level=logging.DEBUG)  # configures the root "HIT_Image_QC" logger
            logger = logging.getLogger(f"HIT_Image_QC.{self.__class__.__name__}")

        self.logger = logger
        self.task_runner = TaskRunnerManager(max_threads=8)  # Initialize TaskRunnerManager with 8 threads
        self.stop_event = threading.Event()  # Event to signal stopping QC

        self.logger.debug("QualityController initialized.")
        
        # Initialize CSV manager when controller is created
        if self.store.output_dir:
            self.store.csv_manager = GenericCSVManager(output_dir=self.store.output_dir, schema=self.final_qc_result_schema, filename="quality_control_results.csv", logger=self.logger)
            
        # image reader from io factory
        self.image_reader = ImageIOFactory()
        
    def select_folder(self, parent: Optional['QWidget'] = None) -> None:
        """Open folder dialog and update store with selected path.

        Args:
            parent: Optional parent widget for dialog.

        Raises:
            InvalidInputCustomError: If folder selection is cancelled or invalid.
        """
        try:
            self.logger.debug("Opening folder selection dialog")
            folder = self.file_picker.get_existing_directory(parent, "Select Directory")
            if not folder:
                self.logger.debug("No folder selected")
                raise InvalidInputCustomError("Folder selection cancelled")
            self.store.base_path = Path(folder)
            self.logger.debug(f"Selected folder: {folder}")
            self.index_folder_images()
            self.folderSelected.emit(str(self.store.base_path))
        except CustomError as e:
            self.logger.error(f"Folder selection error: {str(e)}")
            self.inferenceError.emit(str(e))

    def index_folder_images(self) -> None:
        """Scan base_path recursively and collect image file paths.

        Updates store.image_paths and clears available_images/selected_images.
        Emits imagesUpdated if affected.

        Raises:
            FileNotFoundCustomError: If base_path does not exist.
        """
        try:
            self.logger.debug(f"Indexing images in folder: {self.store.base_path}")
            if not self.store.base_path:
                raise InvalidInputCustomError("No base path set for indexing images")
            if not self.store.base_path.exists():
                raise FileNotFoundCustomError(f"Base path does not exist: {self.store.base_path}")
            
            exts = {'.png', '.jpg', '.jpeg', '.bmp', '.gif', '.tif', '.tiff', '.iiq'}
            original_count = len(self.store.image_paths)
            self.store.image_paths.clear()
            self.store.available_images.clear()
            self.store.selected_images.clear()
            
            for file in self.store.base_path.rglob("*"):
                if file.suffix.lower() in exts and file.is_file():
                    p = str(file)
                    if p not in self.store.image_paths:
                        self.store.image_paths.append(p)
            
            self.logger.info(f"Indexed {len(self.store.image_paths)} images from {self.store.base_path}")
            if len(self.store.image_paths) != original_count:
                self.store.imagesUpdated.emit()
        except CustomError as e:
            self.logger.error(f"Indexing error: {str(e)}")
            self.inferenceError.emit(str(e))

    def load_image_preview(self, image_path: str, target_size: Tuple[int, int]) -> None:
        """Load image preview asynchronously.

        Args:
            image_path: Path to the image file.
            target_size: Tuple of (width, height) for scaling.
        """
        try:
            self.logger.debug(f"Loading preview for image: {image_path}")
            if not Path(image_path).exists():
                raise FileNotFoundCustomError(f"Image file not found: {image_path}")
            def job():
                return load_image_scaled(image_path, target_size)
            self.task_runner.run(job, on_done=self.imageLoaded.emit, on_error=self.imageLoadError.emit)
        except CustomError as e:
            self.logger.error(f"Image load error: {str(e)}")
            self.imageLoadError.emit(str(e))

    def run_qc(self) -> None:
        """
        Run quality control checks on selected images.
        Uses store's selected images and control config to run checks via task_runner.
        Emits inferenceStarted, resultUpdated, and inferenceFinished signals.
        """
        try:
            self.logger.debug("Starting quality control process")
            self.reset_inference_results()
            self.logger.debug("Emitting inferenceStarted signal")
            # self.inferenceStarted.emit()
            self.logger.debug("inferenceStarted signal emitted")
            with self.store_lock:
                self.store.output_dir = self.store.base_path
                images = self.store.selected_images[:]
                if not images:
                    raise InvalidInputCustomError("No images selected for quality control")
                if self.store.output_dir is None:
                    raise InvalidInputCustomError("Output directory not set")
                if self.store.output_dir:
                    self.store.csv_manager = GenericCSVManager(output_dir=self.store.output_dir, schema=self.final_qc_result_schema, filename="quality_control_results.csv", logger=self.logger)
            control_cfg = self.export_control_config()
            self.logger.debug(f"Running QC on {len(images)} images with config: {control_cfg}")

            def job_function():
                """
                Process images using run_detector_batch_streaming, emitting intermediate results.
                """
                self.logger.debug("=== JOB FUNCTION STARTED ===")
                try:
                    final_results = []
                    current_image_results = {}
                    
                    self.logger.debug("About to start streaming detection...")
                    result_count = 0
                    for img_path, control_type, bool_val, partial_results in run_detector_batch_streaming(images, control_cfg, self.store.output_dir, self.stop_event):
                        result_count += 1
                        self.logger.debug(f"QC result #{result_count}: {img_path}, {control_type}, {bool_val}")
                        self._emit_result(img_path, control_type, bool_val)
                        current_image_results[img_path] = partial_results
                    
                    self.logger.debug(f"Generator completed after {result_count} results")
                    # final_results = [current_image_results.get(img_path, {"image_path": img_path}) for img_path in images]
                    # type: Dict[str, Dict[str, bool]], so we add initial key as image path then the control type as key and its bool_value as value
                    final_results: Dict[str, Dict[str, bool]] = {
                        img_path: {
                            det_name: bool(det_data[det_name])
                            for det_name, det_data in details.items()
                            if det_name != "image_path" 
                            and isinstance(det_data, dict) 
                            and det_name in det_data 
                            and isinstance(det_data[det_name], (bool, np.bool_))
                        }
                        for img_path, details in current_image_results.items()
                    }
                    
                    # debugpy.breakpoint()
                    mask_paths: Dict[str, Dict[str, str]] = {
                        img_path: {
                            det_name: det_data["mask_path"]
                            for det_name, det_data in details.items()
                            if isinstance(det_data, dict) and "mask_path" in det_data
                        }
                        for img_path, details in current_image_results.items()
                    }
                    
                    self.logger.debug(f"QC batch completed with {len(final_results)} results")
                    with self.store_lock:
                        self.store.defect_samples = final_results
                        self.store.inference_mask_paths = mask_paths
                        self.logger.debug("Results saved to store")
                    
                    self.logger.debug("=== JOB FUNCTION COMPLETED SUCCESSFULLY ===")
                except Exception as e:
                    self.logger.error(f"=== JOB FUNCTION FAILED ===: {type(e).__name__}: {str(e)}")
                    self.logger.error(f"Exception details: {e}", exc_info=True)
                    raise InferenceError("Inference batch failed", cause=e)

            def on_done_callback():
                self.logger.debug("=== TASK RUNNER ON_DONE CALLBACK TRIGGERED ===")
                self.inferenceFinished.emit()
                self.logger.debug("inferenceFinished signal emitted")

            def on_error_callback(error_msg: str):
                self.logger.error(f"=== TASK RUNNER ON_ERROR CALLBACK TRIGGERED ===: {error_msg}")
                self.inferenceError.emit(error_msg)

            self.logger.debug("About to submit job to task runner...")
            self.task_runner.run(job_function,
                                on_done=on_done_callback,
                                on_error=on_error_callback)  # Removed manager parameter
            self.logger.debug("Job submitted to task runner")

        except CustomError as e:
            self.logger.error(f"QC error in main thread: {str(e)}")
            self.inferenceError.emit(str(e))
        
    def stop_qc(self) -> None:
        """
        Stop the running quality control process.
        Sets the stop event and cleans up the task runner.
        """
        self.logger.debug("Attempting to stop QC process")
        self.stop_event.set()  # Signal the task to stop
        try:
            # Stop all active tasks in the task runner
            self.task_runner.stop_all_tasks()
            self.logger.debug("All tasks signaled to stop")
            # Clear temporary results
            with self.store_lock:
                if hasattr(self.store, 'defect_samples'):
                    self.store.defect_samples = []
            self.inferenceFinished.emit()
            self.logger.debug("Temporary inference results cleared")
        except Exception as e:
            self.logger.error(f"Error stopping QC process: {str(e)}")
            raise CustomError(f"Failed to stop QC process: {str(e)}")
                      
    def on_processing_complete(self):
        """Call when all processing is finished."""
        if self.store.csv_manager:
            self.store.csv_manager.force_save()
        self.logger.info("Processing complete and results saved")
        
    def save_csv(self, path: str) -> None:
        """Export current results to a specific CSV file path."""
        try:
            if self.store.csv_manager:
                # Force save current batch first
                self.store.csv_manager.force_save()
                
                # Copy the main CSV to the requested path
                main_csv = self.store.output_dir / "quality_control_results.csv"
                if main_csv.exists():
                    import shutil
                    shutil.copy2(main_csv, path)
                    self.logger.info(f"CSV exported to {path}")
                else:
                    self.logger.warning("No results CSV found to export")
            else:
                self.logger.error("CSV manager not initialized")
        except CustomError as e:
            self.logger.error(f"Failed to export CSV: {e}")
            self.inferenceError.emit(f"Failed to export CSV: {e}")
            
    def close_app(self) -> None:
        """Perform cleanup and signal application closure."""
        try:
            self.logger.debug("Initiating application closure")
            if self.store.csv_manager:
                self.store.csv_manager.force_save()
                self.logger.info("Final CSV save completed before shutdown")
            self.appClosing.emit()
            self.logger.info("Application closure signal emitted")
        except CustomError as e:
            self.logger.error(f"Close app error: {str(e)}")
            self.inferenceError.emit(str(e))

    def remove_image(self, image_path: str) -> None:
        """Remove an image from available images.

        Args:
            image_path: Path of the image to remove.

        Raises:
            InvalidInputCustomError: If image not found.
        """
        try:
            self.logger.debug(f"Removing image from available: {image_path}")
            self.store.available_images.remove(image_path)
            self.store.imagesUpdated.emit()
            self.logger.info(f"Removed image from available: {image_path}")
        except ValueError:
            raise InvalidInputCustomError(f"Image not found in available_images: {image_path}")

    def add_to_available(self, folder_path: str) -> None:
        """Add images from a folder to available images.

        Args:
            folder_path: Path to the folder containing images.

        Raises:
            FileNotFoundCustomError: If folder not found.
        """
        try:
            self.logger.debug(f"Adding images from folder: {folder_path}")
            path_obj = Path(folder_path)
            if not path_obj.exists() or not path_obj.is_dir():
                raise FileNotFoundCustomError(f"Folder not found or not a directory: {folder_path}")
            exts = {'.png', '.jpg', '.jpeg', '.bmp', '.gif', '.tif', '.tiff', '.iiq'}
            for file in path_obj.iterdir():
                if file.suffix.lower() in exts and file.is_file():
                    p = str(file)
                    if p in self.store.image_paths and p not in self.store.available_images:
                        self.store.available_images.append(p)
            self.store.imagesUpdated.emit()
            self.logger.info(f"Added images from {folder_path} to available_images")
        except CustomError as e:
            self.logger.error(f"Add to available error: {str(e)}")
            self.inferenceError.emit(str(e))

    def add_all_to_selected(self) -> None:
        """Move all available images to selected images."""
        try:
            self.logger.debug("Moving all available images to selected")
            for img in self.store.available_images[:]:
                if img not in self.store.selected_images:
                    self.store.selected_images.append(img)
            self.store.available_images.clear()
            self.store.imagesUpdated.emit()
            self.logger.info("Moved all available images to selected")
        except CustomError as e:
            self.logger.error(f"Add all to selected error: {str(e)}")
            self.inferenceError.emit(str(e))

    def add_to_selected(self, image_path: str) -> None:
        """Move a single image from available_images to selected_images.

        Args:
            image_path: Path of the image to move.

        Raises:
            InvalidInputCustomError: If image not in available_images.
        """
        try:
            self.logger.debug(f"Moving image to selected: {image_path}")
            if image_path not in self.store.available_images:
                raise InvalidInputCustomError(f"Image not in available_images: {image_path}")
            self.store.available_images.remove(image_path)
            if image_path not in self.store.selected_images:
                self.store.selected_images.append(image_path)
            self.store.imagesUpdated.emit()
            self.logger.info(f"Moved {image_path} to selected images")
        except CustomError as e:
            self.logger.error(f"Add to selected error: {str(e)}")
            self.inferenceError.emit(str(e))

    def remove_from_selected(self, image_path: str) -> None:
        """Move a single image from selected_images back to available_images.

        Args:
            image_path: Path of the image to move.

        Raises:
            InvalidInputCustomError: If image not in selected_images.
        """
        try:
            self.logger.debug(f"Removing image from selected: {image_path}")
            if image_path not in self.store.selected_images:
                raise InvalidInputCustomError(f"Image not in selected_images: {image_path}")
            self.store.selected_images.remove(image_path)
            if image_path not in self.store.available_images and image_path in self.store.image_paths:
                self.store.available_images.append(image_path)
            self.store.imagesUpdated.emit()
            self.logger.info(f"Moved {image_path} back to available images")
        except CustomError as e:
            self.logger.error(f"Remove from selected error: {str(e)}")
            self.inferenceError.emit(str(e))

    def remove_all_from_selected(self) -> None:
        """Move all selected_images back to available_images."""
        try:
            self.logger.debug("Moving all selected images to available images")
            for img in self.store.selected_images[:]:
                if img not in self.store.available_images and img in self.store.image_paths:
                    self.store.available_images.append(img)
            self.store.selected_images.clear()
            self.store.imagesUpdated.emit()
            self.logger.info("Moved all selected images to available images")
        except CustomError as e:
            self.logger.error(f"Remove all from selected error: {str(e)}")
            self.inferenceError.emit(str(e))

    def delete_image_or_folder(self, path: str) -> None:
        """Delete an image or folder from store.

        Args:
            path: Path to the image or folder to delete.

        Raises:
            FileNotFoundCustomError: If path not found.
        """
        try:
            self.logger.debug(f"Deleting path: {path}")
            path_obj = Path(path)
            if not path_obj.exists():
                raise FileNotFoundCustomError(f"Path not found: {path}")
            if path_obj.is_file() and path in self.store.available_images:
                self.remove_image(path)
            elif path_obj.is_dir():
                self.store.image_paths = [p for p in self.store.image_paths if not p.startswith(str(path_obj))]
                self.store.available_images = [p for p in self.store.available_images if not p.startswith(str(path_obj))]
                self.store.selected_images = [p for p in self.store.selected_images if not p.startswith(str(path_obj))]
                self.store.imagesUpdated.emit()
                self.folderSelected.emit(str(self.store.base_path or ""))
            self.logger.info(f"Deleted path: {path}")
        except CustomError as e:
            self.logger.error(f"Delete error: {str(e)}")
            self.inferenceError.emit(str(e))

    def export_control_config(self) -> Dict[str, Any]:
        """Return a snapshot of control settings and selected images.

        Returns:
            Dict with selected images and control settings.
        """
        self.logger.debug("Exporting control configuration")
        config = {
            "images": self.store.selected_images[:],
            "control_settings": {
                "cloud": {"enabled": self.store.flags["cloud"], "threshold": self.store.clouds_threshold},
                "cloud_shadow": {"enabled": self.store.flags["cloud_shadow"], "threshold": self.store.cloud_shadow_threshold},
                "blur": {"enabled": self.store.flags["blur"], "threshold": self.store.blur_threshold},
                "discoloration": {"enabled": self.store.flags["discoloration"], "threshold": self.store.discoloration_threshold},
                "burned_out_areas": {"enabled": self.store.flags["burned_out_areas"], "threshold": self.store.burned_out_threshold},
                "glares": {"enabled": self.store.flags["glares"], "threshold": self.store.glares_threshold},
            },
            "output_dir": self.store.output_dir
        }
        self.logger.debug(f"Exported config: {config}")
        return config

    def enable_all_controls(self) -> None:
        """Enable all control flags and emit controlsUpdated signal."""
        try:
            self.logger.debug("Enabling all control flags")
            for key in self.store.flags:
                self.store.flags[key] = True
            self.store.controlsUpdated.emit()
            self.logger.info("All control flags enabled")
        except CustomError as e:
            self.logger.error(f"Enable all controls error: {str(e)}")
            self.inferenceError.emit(str(e))

    def disable_all_controls(self) -> None:
        """Disable all control flags and emit controlsUpdated signal."""
        try:
            self.logger.debug("Disabling all control flags")
            for key in self.store.flags:
                self.store.flags[key] = False
            self.store.controlsUpdated.emit()
            self.logger.info("All control flags disabled")
        except CustomError as e:
            self.logger.error(f"Disable all controls error: {str(e)}")
            self.inferenceError.emit(str(e))

    def update_control_threshold(self, control_type: str, value: float) -> None:
        """Update a control threshold and emit controlsUpdated signal.

        Args:
            control_type: Control type (e.g., 'clouds').
            value: New threshold value.

        Raises:
            InvalidInputCustomError: If invalid control type.
        """
        try:
            self.logger.debug(f"Updating threshold for {control_type}: {value}")
            if not hasattr(self.store, f"{control_type}_threshold"):
                raise InvalidInputCustomError(f"Invalid control type: {control_type}")
            setattr(self.store, f"{control_type}_threshold", value)
            self.store.controlsUpdated.emit()
            self.logger.info(f"Updated {control_type} threshold to {value}")
        except CustomError as e:
            self.logger.error(f"Update threshold error: {str(e)}")
            self.inferenceError.emit(str(e))

    def update_control_flag(self, control_type: str, checked: bool) -> None:
        """Update a control flag and emit controlsUpdated signal.

        Args:
            control_type: Control type (e.g., 'clouds').
            checked: Flag state.

        Raises:
            InvalidInputCustomError: If invalid control type.
        """
        try:
            self.logger.debug(f"Updating flag for {control_type}: {checked}")
            if control_type not in self.store.flags:
                raise InvalidInputCustomError(f"Invalid control type: {control_type}")
            self.store.flags[control_type] = checked
            self.store.controlsUpdated.emit()
            self.logger.info(f"Updated {control_type} flag to {checked}")
        except CustomError as e:
            self.logger.error(f"Update flag error: {str(e)}")
            self.inferenceError.emit(str(e))

    def reset_control_threshold(self, control_type: str) -> None:
        """Reset a control threshold to default (0.5) and emit controlsUpdated signal.

        Args:
            control_type: Control type (e.g., 'clouds').

        Raises:
            InvalidInputCustomError: If invalid control type.
        """
        try:
            self.logger.debug(f"Resetting threshold for {control_type}")
            if not hasattr(self.store, f"{control_type}_threshold"):
                raise InvalidInputCustomError(f"Invalid control type: {control_type}")
            setattr(self.store, f"{control_type}_threshold", 0.5)
            self.store.controlsUpdated.emit()
            self.logger.info(f"Reset {control_type} threshold to 0.5")
        except CustomError as e:
            self.logger.error(f"Reset threshold error: {str(e)}")
            self.inferenceError.emit(str(e))

    def reset_inference_results(self) -> None:
        """Clear inference results before a new QC run."""
        try:
            self.logger.debug("Resetting inference results")
            self.store.inference_results = []
            self.store.imagesUpdated.emit()
            self.logger.info("Inference results cleared")
        except CustomError as e:
            self.logger.error(f"Reset inference results error: {str(e)}")
            self.inferenceError.emit(str(e))
            
    def _emit_result(self, image_path: str, control_type: str, value: bool) -> None:
            """
            Emit result to UI and cache in CSV manager.
            Validates that value is a boolean before emitting.
            """
            if not isinstance(value, bool):
                self.logger.error(f"Expected boolean value for {control_type} on {image_path}, got {type(value)}: {value}")
                raise InferenceError(f"Invalid result type for {control_type} on {image_path}")
            self.resultUpdated.emit(image_path, control_type, value)
            with self.store_lock:
                if self.store.csv_manager:
                    try:
                        # debugpy.breakpoint()
                        name = Path(image_path).name
                        self.store.csv_manager.add_result(name, control_type, value)
                    except Exception as e:
                        self.logger.error(f"Failed to cache CSV result for {image_path}, {control_type}: {e}")
                        
    def load_defect_mask(self, img_path: str, defect_type: str) -> None:
        """Load defect mask into QImage, emit when ready."""
        self.logger.debug(f"Loading defect mask for {img_path}, defect type: {defect_type}")
        try:
            # # load source image
            # source_image = self.image_reader.io_factory.read(img_path)
            # if source_image is None:
            #     self.logger.error(f"Failed to load source image: {img_path}")
            #     return

            # get mask path and mask image
            mask_path = self._get_mask_path(img_path, defect_type)
            mask_image = None
            if mask_path:
                mask_array = self.image_reader.read(mask_path)
                if mask_array is None:
                    self.logger.warning(f"Mask not found or failed to load: {mask_path}")
                else:
                    mask_image = numpy_to_qimage(mask_array)

            # emit both images (can adapt to your signal)
            self.combinedImageLoaded.emit(mask_image)
            self.logger.debug(f"Mask image emitted for {img_path}")

        except Exception as e:
            self.logger.error(f"Error loading defect mask for {img_path}: {e}")
            error_image = QImage(200, 200, QImage.Format_ARGB32)
            error_image.fill(Qt.red)
            # still emit something so UI doesn’t hang
            self.combinedImageLoaded.emit(error_image)

    def _get_mask_path(self, img_path: str, defect_type: str) -> Optional[str]:
        """
        Return the mask path for a given image and defect type
        from self.store.inference_mask_paths.
        """
        # Normalize defect_type key if needed
        key = defect_type
        # Lookup in the stored mask paths
        mask_dict = getattr(self.store, "inference_mask_paths", {})
        return mask_dict.get(img_path, {}).get(key)
    
def numpy_to_qimage(img: np.ndarray) -> QImage:
    """Convert a NumPy image array to QImage."""
    if img is None:
        return None

    img = np.ascontiguousarray(img)  # ensure memory is C-contiguous

    if img.ndim == 2:  # grayscale
        h, w = img.shape
        qimg = QImage(img.data, w, h, w, QImage.Format_Grayscale8)
    elif img.ndim == 3:
        h, w, c = img.shape
        if c == 3:  # RGB
            qimg = QImage(img.data, w, h, w * 3, QImage.Format_RGB888)
        elif c == 4:  # RGBA
            qimg = QImage(img.data, w, h, w * 4, QImage.Format_RGBA8888)
        else:
            raise ValueError(f"Unsupported channel number: {c}")
    else:
        raise ValueError(f"Unsupported image shape: {img.shape}")

    return qimg.copy()  # deep copy to detach from NumPy memory
