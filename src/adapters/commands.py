from pathlib import Path
from typing import Tuple, List, Iterator, Any, Dict
from PySide6.QtGui import QPixmap, QImageReader
from PySide6.QtCore import Qt, QSize
from imageqc_gui.adapters.logging_config import logging
from imageqc_gui.adapters.exceptions import FileNotFoundCustomError, InferenceError
import numpy as np
import threading

import debugpy
debugpy.listen(5678)

from photogram.services.detector_factory import DetectorFactory
from photogram.services.detectors.blur_detector import BlurDetectionSystem  # This triggers registration
from photogram.services.detectors.cloud_detector import CloudDetectionSystem  # This triggers registration
from photogram.services.detectors.cloud_shadow_detector import CloudShadowDetectionSystem  # This triggers registration

def load_image_scaled(path: str, size: Tuple[int, int]) -> QPixmap:
    """Load an image from a file path and scale it to the specified size.

    Args:
        path: File path to the image (e.g., PNG, JPEG).
        size: Tuple of (width, height) for scaling the image.

    Returns:
        QPixmap: Scaled image as a QPixmap object.

    Raises:
        FileNotFoundCustomError: If the image file does not exist.
        InferenceError: If the image format is invalid or cannot be loaded.
    """
    logger = logging.getLogger(__name__)
    logger.debug(f"Loading image from {path} with target size {size}")
    
    # Validate path
    path_obj = Path(path)
    if not path_obj.exists():
        logger.error(f"Image file not found: {path}")
        raise FileNotFoundCustomError(f"Image file not found: {path}")
    
    # Load image
    reader = QImageReader(str(path_obj))
    reader.setAutoTransform(True)

    # Scale directly to target size (no double scaling)
    reader.setScaledSize(QSize(*size))
    image = reader.read()

    if image.isNull():
        logger.error(f"Failed to load image: {path}")
        raise InferenceError(f"Invalid or unsupported image format: {path}")

    pixmap = QPixmap.fromImage(image)
    logger.debug(f"Loaded and scaled image {path} to {size}")
    return pixmap

def run_detector_batch_streaming(
    images: List[str],
    control_config: Dict[str, Dict[str, Any]],
    output_dir: Path,
    stop_event: threading.Event
) -> Iterator[Tuple[str, str, bool, Dict[str, Any]]]:
    """
    Run quality control checks on a batch of images, yielding incremental results with full image data.
    
    Args:
        images: List of image file paths.
        control_config: Configuration dictionary for control types.
        output_dir: Path to output directory.
        stop_event: Threading event to signal stopping the process.

    Yields:
        Tuple[str, str, bool, Dict[str, Any]]: Incremental result 
        (image_path, control_type, boolean_result, complete_image_results_so_far).

    Raises:
        FileNotFoundCustomError: If an image file is missing.
        InferenceError: If detector initialization or processing fails.
    """
    logger = logging.getLogger(__name__)
    logger.debug(f"Starting QC batch streaming on {len(images)} images with config: {control_config}")
    
    # Initialize detectors once for enabled control types using factory
    detectors_dict = {}
    enabled_controls = []
    
    # debugpy.breakpoint()
    
    for control_type, config in control_config["control_settings"].items():
        if not config.get("enabled", False):
            logger.debug(f"Skipping disabled control: {control_type}")
            continue
        enabled_controls.append(control_type)
        try:
            # Extract threshold and any additional parameters
            threshold = config.get("threshold")
            if threshold is None:
                raise ValueError(f"Missing required 'threshold' parameter for {control_type}")
            
            # Create detector using factory - works for blur, cloud, shadow, etc.
            detectors_dict[control_type] = DetectorFactory.create(
                detector_type=control_type,
                threshold=threshold,
                output_dir=output_dir,
            )
            logger.debug(f"Initialized {control_type} detector with threshold: {threshold}")
        except ValueError as e:
            available_types = DetectorFactory.get_available_types()
            logger.error(f"Unknown detector type: {control_type}. Available: {available_types}")
            raise InferenceError(f"Unknown detector type: {control_type}", cause=e)
        except Exception as e:
            logger.error(f"Failed to initialize {control_type} detector: {e}")
            raise InferenceError(f"Failed to initialize {control_type} detector", cause=e)
    
    logger.info(f"Initialized {len(detectors_dict)} detectors for controls: {list(detectors_dict.keys())}")
    
    for image_path in images:
        # Check stop event before processing each image
        if stop_event.is_set():
            logger.debug("Stop event set, exiting run_detector_batch_streaming")
            return
        
        # Validate image path
        path_obj = Path(image_path)
        if not path_obj.exists():
            logger.error(f"Image file not found: {image_path}")
            raise FileNotFoundCustomError(f"Image file not found: {image_path}")
        
        logger.debug(f"Processing image: {image_path}")
        image_results = {"image_path": image_path}
        
        # debugpy.breakpoint()
        for control_type in enabled_controls:
            # Check stop event before each control type
            if stop_event.is_set():
                logger.debug("Stop event set, exiting run_detector_batch_streaming")
                return
                
            if control_type not in detectors_dict:
                continue
            try:
                # Load image into detector and run
                detector = detectors_dict[control_type]
                logger.debug(f"Running {control_type} detector on {image_path}")
                detector.load_image(image_path)
                result = detector.run()
                bool_value = result.get(control_type)
                
                # debugpy.breakpoint()
                if not isinstance(bool_value, (bool, np.bool_)):
                    logger.error(f"Expected boolean bool_value from {control_type} on {image_path}, got {type(bool_value)}")
                    raise InferenceError(f"Invalid bool_value type from {control_type} on {image_path}")
                
                # Store result in image_results before yielding
                image_results[control_type] = result
                
                # # For cloud/shadow detectors, if we want additional metrics
                # if hasattr(detector, 'get_detailed_results'):
                #     detailed_results = detector.get_detailed_results()
                #     logger.debug(f"Detailed results for {control_type} on {image_path}: {detailed_results}")
                #     image_results[f"{control_type}_detailed"] = {
                #         'has_detection': detailed_results.has_cloud if control_type == 'cloud' else detailed_results.has_shadow,
                #         'area_sqm': detailed_results.cloud_area_sqm if control_type == 'cloud' else detailed_results.shadow_area_sqm,
                #         'processing_time': detailed_results.processing_time
                #     }
                
                # Yield incremental result with current complete image results
                yield (image_path, control_type, bool_value, image_results.copy())
                
            except Exception as e:
                logger.error(f"Detection failed for {control_type} on {image_path}: {e}")
                raise InferenceError(f"Detection failed for {control_type} on {image_path}", cause=e)
    
    logger.info(f"Completed QC batch streaming for {len(images)} images")