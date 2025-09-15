"""
Professional Blur Detection System
==================================

A comprehensive blur detection library for quality inspection reports.
Implements multiple blur detection algorithms with configurable thresholds
and batch processing capabilities.

Author: 
Version: 1.0.0
"""
import rawpy
import cv2
import numpy as np
from typing import Union, List, Tuple, Dict, Optional
from pathlib import Path
import logging
from dataclasses import dataclass
from enum import Enum
import json
import time
import pandas as pd
import os
from tqdm import tqdm

from .utils import build_model, extract_features

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BlurMethod(Enum):
    """Available blur detection methods."""
    LAPLACIAN_VARIANCE = "laplacian_variance"
    FFT_ANALYSIS = "fft_analysis"
    GRADIENT_MAGNITUDE = "gradient_magnitude"
    SOBEL_VARIANCE = "sobel_variance"
    TENENGRAD = "tenengrad",
    NN_BLUR = "nn_blur"


@dataclass
class BlurResult:
    """Result container for blur detection."""
    is_blurred: bool
    blur_score: float
    method: BlurMethod
    threshold: float
    confidence: float
    image_shape: Tuple[int, int, int]
    processing_time: float


@dataclass
class BlurConfig:
    """Configuration for blur detection parameters."""
    laplacian_threshold: float = 100.0
    fft_threshold: float = 10.0
    gradient_threshold: float = 50.0
    sobel_threshold: float = 100.0
    tenengrad_threshold: float = 500.0
    nn_threshold: float = 0.5
    resize_width: int = None
    patch_size: Tuple[int, int] = (256, 256)
    gaussian_blur_ksize: Tuple[int, int] = (5, 5)
    confidence_multiplier: float = 1.0




class LaplacianVarianceDetector():
    """Laplacian variance based blur detection."""
    
    def detect_blur(self, image: np.ndarray = None) -> float:
        """Calculate Laplacian variance."""
        gray = image
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        return laplacian.var()
    
    def get_threshold(self, config: BlurConfig) -> float:
        return config.laplacian_threshold
    
    def get_method(self) -> BlurMethod:
        return BlurMethod.LAPLACIAN_VARIANCE


class FFTAnalysisDetector():
    """FFT-based blur detection using frequency domain analysis."""
    
    def detect_blur(self, image: np.ndarray = None) -> float:
        """Analyze high frequency components using FFT."""
        gray = image
        
        # Apply FFT
        f_transform = np.fft.fft2(gray)
        f_shift = np.fft.fftshift(f_transform)
        magnitude_spectrum = np.log(np.abs(f_shift) + 1)
        
        # Calculate high frequency energy
        h, w = magnitude_spectrum.shape
        center_h, center_w = h // 2, w // 2
        
        # Create mask for high frequency regions
        mask = np.ones((h, w), dtype=np.uint8)
        cv2.circle(mask, (center_w, center_h), min(center_h, center_w) // 3, 0, -1)
        
        high_freq_energy = np.mean(magnitude_spectrum[mask == 1])
        return high_freq_energy
    
    def get_threshold(self, config: BlurConfig) -> float:
        return config.fft_threshold
    
    def get_method(self) -> BlurMethod:
        return BlurMethod.FFT_ANALYSIS


class GradientMagnitudeDetector():
    """Gradient magnitude based blur detection."""
    
    def detect_blur(self, image: np.ndarray = None) -> float:
        """Calculate gradient magnitude variance."""
        gray = image
        
        grad_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
        grad_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
        
        magnitude = np.sqrt(grad_x**2 + grad_y**2)
        return magnitude.var()
    
    def get_threshold(self, config: BlurConfig) -> float:
        return config.gradient_threshold
    
    def get_method(self) -> BlurMethod:
        return BlurMethod.GRADIENT_MAGNITUDE


class SobelVarianceDetector():
    """Sobel operator variance based blur detection."""
    
    def detect_blur(self, image: np.ndarray = None) -> float:
        """Calculate Sobel variance."""
        gray = image
        
        sobel_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
        sobel_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
        sobel_combined = sobel_x + sobel_y
        
        return sobel_combined.var()
    
    def get_threshold(self, config: BlurConfig) -> float:
        return config.sobel_threshold
    
    def get_method(self) -> BlurMethod:
        return BlurMethod.SOBEL_VARIANCE


class TenengradDetector():
    """Tenengrad gradient based blur detection."""
    
    def detect_blur(self, image: np.ndarray = None) -> float:
        """Calculate Tenengrad value."""
        gray = image
        
        grad_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
        grad_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
        
        tenengrad = np.sum(grad_x**2 + grad_y**2)
        return tenengrad
    
    def get_threshold(self, config: BlurConfig) -> float:
        return config.tenengrad_threshold
    
    def get_method(self) -> BlurMethod:
        return BlurMethod.TENENGRAD
    
class nnBlurDetector():
    def __init__(self, model_path: str = '../weights/blurModel.h5'):
        self.model = build_model(weights_path=model_path)

    def detect_blur(self, image: np.ndarray = None) -> float:
        # Read and validate image        
        image_gray = image
        
        # Extract features
        features = extract_features(image_gray)
        
        # Predict blur class and probability
        pred = self.model.predict(np.array([features]), verbose=0)
        y_pred = np.argmax(pred, axis=1)[0]
        confidence = pred[0][y_pred]
        is_blur = 1 if y_pred != 0 else 0 
        
        return is_blur
    
    def get_threshold(self, config: BlurConfig) -> float:
        return config.nn_threshold
    
    def get_method(self) -> BlurMethod:
        return BlurMethod.NN_BLUR


class BlurDetectionSystem:
    """
    Main blur detection system for inspection reports.
    
    Features:
    - Multiple blur detection algorithms
    - Configurable thresholds
    - Batch processing
    - Performance monitoring
    - JSON export capabilities
    """
    
    def __init__(self, threshold: float = 60.0,  output_dir: Optional[Path] = None):
        """
        Initialize blur detection system.
        
        Args:
            config: Configuration object with thresholds and parameters
        """
        self.threshold = threshold
        config = BlurConfig(laplacian_threshold=60.0, #100.0
                    fft_threshold=10.0,       #10.0
                    sobel_threshold=100.0,    #100.0
                    nn_threshold=0.5,
                    patch_size=(256, 256))    #(256, 256)
        self.config = config or BlurConfig()
        self.output_dir = output_dir
        self.detectors = {
            BlurMethod.LAPLACIAN_VARIANCE: LaplacianVarianceDetector(),
            BlurMethod.FFT_ANALYSIS: FFTAnalysisDetector(),
            BlurMethod.GRADIENT_MAGNITUDE: GradientMagnitudeDetector(),
            BlurMethod.SOBEL_VARIANCE: SobelVarianceDetector(),
            BlurMethod.TENENGRAD: TenengradDetector(),
            BlurMethod.NN_BLUR: nnBlurDetector()
        }
        
        logger.info("BlurDetectionSystem initialized with methods: %s", 
                   list(self.detectors.keys()))
        self.img_path = None
        self.img = None
        self.img_gray = None
        self.img_patches = None
        self.img_patches_gray = None
    
    def process_iiq_to_rgb(self, file_path: str) -> np.ndarray:
        """
        Processes an IIQ file into a 16-bit RGB NumPy array.
        :param file_path: Path to .iiq file.
        :return: 3D numpy array of RGB values (16-bit uint).
        """
        with rawpy.imread(file_path) as raw:
            # postprocess() already does the demosaicing for you
            rgb = raw.postprocess(
                use_camera_wb=True,
                demosaic_algorithm=rawpy.DemosaicAlgorithm.AHD,
                # no_auto_bright=False, # Set to False or remove for a brighter image
                output_bps=8  # keep 16-bit precision
            )
            print("Processed RGB Shape:", rgb.shape)
            print("Processed RGB dtype:", rgb.dtype)
            return rgb
    
    def load_image(self, image: Union[np.ndarray, str, Path]):
        if isinstance(image, (str, Path)):
            image_path = Path(image)
            self.img_path = image_path
            if not image_path.exists():
                raise FileNotFoundError(f"Image file not found: {image_path}")
            # check extension
            if image_path.suffix.lower() == '.iiq':
                self.img = self.process_iiq_to_rgb(str(image_path))
            else:
                self.img = cv2.imread(str(image_path))
            self.img_gray = cv2.cvtColor(self.img, cv2.COLOR_BGR2GRAY) if len(self.img.shape) == 3 else self.img
            if self.img is None:
                raise ValueError(f"Could not load image: {image_path}")
        else:
            self.img = image
            self.img_gray = cv2.cvtColor(self.img, cv2.COLOR_BGR2GRAY) if len(self.img.shape) == 3 else self.img
        
        # Resize image for consistent processing
        if self.config.resize_width is None:
            return
        if self.img.shape[1] > self.config.resize_width:
            height = int(self.img.shape[0] * self.config.resize_width / self.img.shape[1])
            self.img = cv2.resize(self.img, (self.config.resize_width, height))
            self.img_gray = cv2.resize(self.img_gray, (self.config.resize_width, height))
        logger.info("Image loaded: %s", self.img.shape)
    
    def preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """
        Preprocess image for blur detection.
        
        Args:
            image: Input image
            
        Returns:
            np.ndarray: Preprocessed image
        """
        
        return image
    
    def generate_patches(self, gray = True):
        """
        Generate image patches for analysis.
        
        Args:
            gray: Whether to use grayscale image or not
            
        Returns:
            np.ndarray: Array of image patches
        """
        patch_size = self.config.patch_size
        if gray:
            patches_gray = []
            for i in range(0, self.img_gray.shape[0], patch_size[0]):
                for j in range(0, self.img_gray.shape[1], patch_size[1]):
                    patch = self.img_gray[i:i+patch_size[0], j:j+patch_size[1]]
                    if patch.shape == patch_size:
                        patches_gray.append(patch)
            self.img_patches_gray = np.array(patches_gray)
        else:
            patches = []
            patches_gray = []
            for i in range(0, self.img_gray.shape[0], patch_size[0]):
                for j in range(0, self.img_gray.shape[1], patch_size[1]):
                    patch = self.img[i:i+patch_size[0], j:j+patch_size[1]]
                    if patch.shape == patch_size:
                        patches.append(patch)
                    patch_gray = self.img_gray[i:i+patch_size[0], j:j+patch_size[1]]
                    if patch_gray.shape == patch_size:
                        patches_gray.append(patch_gray)
            self.img_patches = np.array(patches)
            self.img_patches_gray = np.array(patches_gray)
    
    def calculate_confidence(self, blur_score: float, threshold: float, method: BlurMethod) -> float:
        """
        Calculate confidence score for blur detection result.
        
        Args:
            blur_score: Raw blur score
            threshold: Threshold for the method
            method: Detection method used
            
        Returns:
            float: Confidence score between 0 and 1
        """
        if method == BlurMethod.FFT_ANALYSIS:
            # For FFT, higher score means less blur
            ratio = blur_score / threshold
        else:
            # For most other methods, higher score means less blur
            ratio = blur_score / threshold
        
        # Convert to confidence (0-1 range)
        confidence = min(1.0, ratio * self.config.confidence_multiplier)
        return max(0.0, confidence)
    
    def detect_blur_by_patch(self, image: Union[np.ndarray, str, Path]= None, gray = True, method: BlurMethod = BlurMethod.LAPLACIAN_VARIANCE, mask: bool=True) -> Union[BlurResult, Tuple[BlurResult, np.ndarray]]:
        """
        Detect blur in a single image by patching them
        
        Args:
            image: Input image (numpy array, file path, or Path object)
            gray: Whether to use grayscale patches
            method: Blur detection method to use
            mask: Whether to generate a blur score mask
            
        Returns:
            BlurResult or Tuple[BlurResult, np.ndarray]: Detection result(s) and optionally blur mask
        """
        if gray:  
            if image is None:
                pass
            else:
                self.load_image(image)
                self.generate_patches(True)
            patches = self.img_patches_gray
        
        results = []
        blur_scores = []
        
        for patch in patches:        
            start_time = time.time()
            
            original_shape = patch.shape
            
            # Preprocess image
            processed_image = self.preprocess_image(patch)
            
            # Get detector and threshold
            detector = self.detectors[method]
            threshold = detector.get_threshold(self.config)
            
            # Calculate blur score
            blur_score = detector.detect_blur(processed_image)
            blur_scores.append(blur_score)
            
            # Determine if image is blurred
            is_blurred = blur_score < threshold
            
            # Calculate confidence
            confidence = self.calculate_confidence(blur_score, threshold, method)
            
            processing_time = time.time() - start_time
            
            result = BlurResult(
                is_blurred=is_blurred,
                blur_score=blur_score,
                method=method,
                threshold=threshold,
                confidence=confidence,
                image_shape=original_shape,
                processing_time=processing_time
            )
            results.append(result)
        
        if mask and hasattr(self, 'img') and self.img is not None:
            blur_mask = self.create_blur_mask(blur_scores)
            self.save_blur_mask(blur_mask, f"{self.output_dir}/{self.img_path.stem}_{method.name.split('_')[0]}_p{str(self.config.patch_size[0])}_mask_.tif")
            return results, blur_mask
        
        return results

    def detect_blur_by_patch_LP_FFT_Sobel_nn(self, image: Union[np.ndarray, str, Path]= None, gray = True,  mask: bool=True) -> Union[BlurResult, Tuple[BlurResult, np.ndarray]]:
        """
        Detect blur in a single image by patching them
        
        Args:
            image: Input image (numpy array, file path, or Path object)
            gray: Whether to use grayscale patches
            method: Blur detection method to use
            mask: Whether to generate a blur score mask
            
        Returns:
            BlurResult or Tuple[BlurResult, np.ndarray]: Detection result(s) and optionally blur mask
        """
        if gray:  
            if image is None:
                pass
            else:
                self.load_image(image)
                self.generate_patches(True)
            patches = self.img_patches_gray
        
        methods = [BlurMethod.LAPLACIAN_VARIANCE,
                   BlurMethod.FFT_ANALYSIS,
                   BlurMethod.SOBEL_VARIANCE,
                   BlurMethod.NN_BLUR]
        
        # results = {BlurMethod.LAPLACIAN_VARIANCE.name: [],
        #            BlurMethod.FFT_ANALYSIS.name: [],
        #            BlurMethod.SOBEL_VARIANCE.name: []}
        results_array = []
        blur_scores = {BlurMethod.LAPLACIAN_VARIANCE.name: [],
                   BlurMethod.FFT_ANALYSIS.name: [],
                   BlurMethod.SOBEL_VARIANCE.name: [],
                   BlurMethod.NN_BLUR.name: []}
        
        for patch in tqdm(patches, desc="Detecting blur on patches", total=len(patches)):        
            start_time = time.time()
            
            original_shape = patch.shape
            
            # Preprocess image
            processed_image = self.preprocess_image(patch)
            for method in methods:
                # Get detector and threshold
                detector = self.detectors[method]
                threshold = detector.get_threshold(self.config)
                
                # Calculate blur score
                blur_score = detector.detect_blur(processed_image)
                blur_scores[method.name].append(blur_score)
                
                # Determine if image is blurred
                is_blurred = blur_score < threshold
                
                # Calculate confidence
                confidence = self.calculate_confidence(blur_score, threshold, method)
                
                processing_time = time.time() - start_time
                data = {
                    'is_blurred': is_blurred,
                    'blur_score': blur_score,
                    'method': method.name,
                    'threshold': threshold,
                    'confidence': confidence,
                    'image_shape': original_shape,
                    'processing_time': processing_time
                }
                results_array.append(data)
                
                # result = BlurResult(
                #     is_blurred=is_blurred,
                #     blur_score=blur_score,
                #     method=method,
                #     threshold=threshold,
                #     confidence=confidence,
                #     image_shape=original_shape,
                #     processing_time=processing_time
                # )
                # results[method.name].append(result)
        
        if mask and hasattr(self, 'img') and self.img is not None:
            blur_masks = {BlurMethod.LAPLACIAN_VARIANCE.name: [],
                   BlurMethod.FFT_ANALYSIS.name: [],
                   BlurMethod.SOBEL_VARIANCE.name: [],
                   BlurMethod.NN_BLUR.name: []}
            for method in blur_scores:
                blur_masks[method] = self.create_blur_mask(blur_scores[method])
                # self.save_blur_mask(blur_masks[method], f"{self.output_dir}/{self.img_path.stem}_{method.split('_')[0]}_p{str(self.config.patch_size[0])}_mask_.tif")
            return results_array, blur_masks
        
        return results_array

    def create_blur_mask(self, blur_scores: List[float]) -> np.ndarray:
        """
        Create a mask where each pixel value corresponds to the blur score of its patch
        
        Args:
            blur_scores: List of blur scores for each patch
            
        Returns:
            np.ndarray: Blur score mask with same dimensions as original image
        """
        # Get original image dimensions
        if len(self.img.shape) == 3:  # Color image
            h, w, _ = self.img.shape
        else:  # Grayscale image
            h, w = self.img.shape
        
        # Initialize mask
        blur_mask = np.zeros((h, w), dtype=np.float32)
        
        # Assuming patches are arranged in a grid pattern
        # You'll need to adapt this based on how your generate_patches method works
        
        # Get patch dimensions (assuming uniform patches)
        if hasattr(self, 'patch_size'):
            patch_h, patch_w = self.patch_size, self.patch_size
        elif hasattr(self, 'img_patches_gray') and len(self.img_patches_gray) > 0:
            patch_h, patch_w = self.img_patches_gray[0].shape[:2]
        else:
            # Fallback: estimate patch size
            total_patches = len(blur_scores)
            patch_h = patch_w = int(np.sqrt(h * w / total_patches))
        
        # Calculate grid dimensions
        patches_per_row = w // patch_w
        patches_per_col = h // patch_h
        
        # Fill the mask
        for i, blur_score in enumerate(blur_scores):
            # Calculate patch position in grid
            row = i // patches_per_row
            col = i % patches_per_row
            
            # Calculate pixel coordinates
            start_y = row * patch_h
            end_y = min(start_y + patch_h, h)
            start_x = col * patch_w
            end_x = min(start_x + patch_w, w)
            
            # Assign blur score to all pixels in this patch
            blur_mask[start_y:end_y, start_x:end_x] = blur_score
        
        return blur_mask

    # Alternative version if you store patch coordinates
    def create_blur_mask_with_coordinates(self, blur_scores: List[float], patch_coordinates: List[Tuple[int, int, int, int]]) -> np.ndarray:
        """
        Create a blur mask using stored patch coordinates
        
        Args:
            blur_scores: List of blur scores for each patch
            patch_coordinates: List of (start_y, end_y, start_x, end_x) for each patch
            
        Returns:
            np.ndarray: Blur score mask
        """
        # Get original image dimensions
        if len(self.img.shape) == 3:  # Color image
            h, w, _ = self.img.shape
        else:  # Grayscale image
            h, w = self.img.shape
        
        # Initialize mask
        blur_mask = np.zeros((h, w), dtype=np.float32)
        
        # Fill mask using coordinates
        for blur_score, (start_y, end_y, start_x, end_x) in zip(blur_scores, patch_coordinates):
            blur_mask[start_y:end_y, start_x:end_x] = blur_score
        
        return blur_mask

    def save_blur_mask(self, blur_mask: np.ndarray, output_path: Union[str, Path], 
                    mask_type: str = 'original', colormap: str = 'viridis',
                    threshold: float = None) -> None:
        """
        Save blur mask as PNG or JPEG image
        
        Args:
            blur_mask: The blur score mask array
            output_path: Output file path (with .png or .jpg/.jpeg extension)
            mask_type: Type of mask to save ('heatmap', 'binary', 'normalized', 'raw', 'original')
            colormap: Colormap for heatmap visualization ('viridis', 'jet', 'hot', 'cool', etc.)
            threshold: Threshold for binary mask (if None, uses detector threshold)
        """
        import cv2
        import matplotlib.pyplot as plt
        from matplotlib import cm
        
        output_path = Path(output_path)
        
        if mask_type == 'heatmap':
            # Create heatmap visualization
            # Normalize blur scores to 0-1 range
            normalized_mask = (blur_mask - blur_mask.min()) / (blur_mask.max() - blur_mask.min())
            
            # Apply colormap
            cmap = plt.get_cmap(colormap)
            colored_mask = cmap(normalized_mask)
            
            # Convert to 8-bit RGB (remove alpha channel if present)
            if colored_mask.shape[-1] == 4:  # RGBA
                colored_mask = colored_mask[:, :, :3]  # Remove alpha
            colored_mask = (colored_mask * 255).astype(np.uint8)
            
            # Convert RGB to BGR for OpenCV
            colored_mask = cv2.cvtColor(colored_mask, cv2.COLOR_RGB2BGR)
            
        elif mask_type == 'binary':
            # Create binary mask (single channel)
            if threshold is None:
                # Use average blur score as threshold if not provided
                threshold = np.mean(blur_mask)
            
            binary_mask = (blur_mask < threshold).astype(np.uint8) * 255
            colored_mask = binary_mask  # Keep as single channel
            
        elif mask_type == 'normalized':
            # Normalize to 0-255 grayscale (single channel)
            normalized_mask = ((blur_mask - blur_mask.min()) / 
                            (blur_mask.max() - blur_mask.min()) * 255).astype(np.uint8)
            colored_mask = normalized_mask  # Keep as single channel
            
        elif mask_type == 'raw':
            # Save raw values scaled to 0-255 (single channel)
            # Clip extreme values for better visualization
            clipped_mask = np.clip(blur_mask, np.percentile(blur_mask, 1), 
                                np.percentile(blur_mask, 99))
            raw_mask = ((clipped_mask - clipped_mask.min()) / 
                    (clipped_mask.max() - clipped_mask.min()) * 255).astype(np.uint8)
            colored_mask = raw_mask  # Keep as single channel
            
        elif mask_type == 'original':
            # Save original blur scores without any clipping or normalization (single channel)
            # Convert to float32 and save as-is
            colored_mask = blur_mask.astype(np.float32)
        
        else:
            raise ValueError(f"Unknown mask_type: {mask_type}. Use 'heatmap', 'binary', 'normalized', 'raw', or 'original'")
        
        # Save the image
        if mask_type == 'original':
            # For original values, save as numpy array or use TIFF format which supports float32
            if str(output_path).lower().endswith('.npy'):
                np.save(str(output_path), colored_mask)
                print(f"Original blur mask saved as numpy array to: {output_path}")
            else:
                # Save as TIFF (supports float32) or convert to 16-bit for better precision
                if str(output_path).lower().endswith(('.tif', '.tiff')):
                    # Save as float32 TIFF
                    import tifffile
                    tifffile.imwrite(str(output_path), colored_mask, 
                                   compression='lzw',  # LZW compression (lossless)
                                   predictor=True)
                    
                    
                    # (str(output_path), colored_mask, 
                    #                    compression='zlib',    # ZIP/Deflate compression
                    #                    compressionlevel=9,    # Maximum compression
                    #                    predictor=True,
                    #                    metadata={
                    #                        'compression': 'zlib_maximum',
                    #                        'note': 'Lossless compression with maximum level'
                    #                    })
                    # (str(output_path), colored_mask, 
                    #                compression='lzw',  # LZW compression (lossless)
                    #                predictor=True)
                    print(f"Original blur mask saved as TIFF to: {output_path}")
                else:
                    # Convert to 16-bit for PNG/JPEG (more precision than 8-bit)
                    # Scale to use full 16-bit range
                    mask_16bit = ((colored_mask - colored_mask.min()) / 
                                (colored_mask.max() - colored_mask.min()) * 65535).astype(np.uint16)
                    success = cv2.imwrite(str(output_path), mask_16bit)
                    if success:
                        print(f"Original blur mask saved as 16-bit image to: {output_path}")
                    else:
                        print(f"Failed to save blur mask to: {output_path}")
        else:
            success = cv2.imwrite(str(output_path), colored_mask)
            if success:
                print(f"Blur mask saved to: {output_path}")
            else:
                print(f"Failed to save blur mask to: {output_path}")
 
    def detect_blur_by_patch_all_methods(self, image: Union[np.ndarray, str, Path]= None, gray = True):
        """
        Detect blur in a single image by patching them
        
        Args:
            image: Input image (numpy array, file path, or Path object)
            method: Blur detection method to use
            
        Returns:
            BlurResult: Detection result with scores and metadata
        """
        if gray:  
            if image is None:
                pass
            else:
                self.load_image(image)
                self.generate_patches(True)
            patches = self.img_patches_gray
        results = []
        for patch in patches:
            results.append([self.detect_blur(patch, method = BlurMethod.LAPLACIAN_VARIANCE),
                            self.detect_blur(patch, method = BlurMethod.FFT_ANALYSIS),
                            self.detect_blur(patch, method = BlurMethod.GRADIENT_MAGNITUDE),
                            self.detect_blur(patch, method = BlurMethod.SOBEL_VARIANCE),
                            self.detect_blur(patch, method = BlurMethod.TENENGRAD)])
        return results
    
    def detect_blur(self, 
                   image: Union[np.ndarray, str, Path] = None,
                   method: BlurMethod = BlurMethod.LAPLACIAN_VARIANCE) -> BlurResult:
        """
        Detect blur in a single image.
        
        Args:
            image: Input image (numpy array, file path, or Path object)
            method: Blur detection method to use
            
        Returns:
            BlurResult: Detection result with scores and metadata
        """
        if image is None:
            image = self.img_gray
        else:
            pass
        
        start_time = time.time()
        
        original_shape = image.shape
        
        # Preprocess image
        processed_image = self.preprocess_image(image)
        
        # Get detector and threshold
        detector = self.detectors[method]
        threshold = detector.get_threshold(self.config)
        
        # Calculate blur score
        blur_score = detector.detect_blur(processed_image)
        
        # Determine if image is blurred
        is_blurred = blur_score < threshold
        
        # Calculate confidence
        confidence = self.calculate_confidence(blur_score, threshold, method)
        
        processing_time = time.time() - start_time
        
        result = BlurResult(
            is_blurred=is_blurred,
            blur_score=blur_score,
            method=method,
            threshold=threshold,
            confidence=confidence,
            image_shape=original_shape,
            processing_time=processing_time
        )
        
        logger.debug("Blur detection completed: %s (score: %.2f, threshold: %.2f)", 
                    "BLURRED" if is_blurred else "SHARP", blur_score, threshold)
        
        return result
    
    def detect_blur_multi_method(self, 
                                image: Union[np.ndarray, str, Path],
                                methods: Optional[List[BlurMethod]] = None) -> Dict[BlurMethod, BlurResult]:
        """
        Detect blur using multiple methods for comprehensive analysis.
        
        Args:
            image: Input image
            methods: List of methods to use (default: all methods)
            
        Returns:
            Dict[BlurMethod, BlurResult]: Results for each method
        """
        if methods is None:
            methods = list(BlurMethod)
        
        results = {}
        for method in methods:
            try:
                results[method] = self.detect_blur(image, method)
            except Exception as e:
                logger.error("Error detecting blur with method %s: %s", method, e)
                continue
        
        return results
    
    def batch_detect_blur(self, 
                         image_paths: List[Union[str, Path]],
                         method: BlurMethod = BlurMethod.LAPLACIAN_VARIANCE) -> Dict[str, BlurResult]:
        """
        Process multiple images for blur detection.
        
        Args:
            image_paths: List of image file paths
            method: Blur detection method to use
            
        Returns:
            Dict[str, BlurResult]: Results keyed by image path
        """
        results = {}
        
        logger.info("Starting batch blur detection for %d images", len(image_paths))
        
        for i, image_path in enumerate(image_paths):
            try:
                result = self.detect_blur(image_path, method)
                results[str(image_path)] = result
                
                if (i + 1) % 10 == 0:
                    logger.info("Processed %d/%d images", i + 1, len(image_paths))
                    
            except Exception as e:
                logger.error("Error processing image %s: %s", image_path, e)
                continue
        
        logger.info("Batch processing completed. %d/%d images processed successfully", 
                   len(results), len(image_paths))
        
        return results
    
    def generate_report(self, results: Dict[str, BlurResult]) -> Dict:
        """
        Generate summary report from batch detection results.
        
        Args:
            results: Batch detection results
            
        Returns:
            Dict: Summary report
        """
        if not results:
            return {"error": "No results to summarize"}
        
        total_images = len(results)
        blurred_images = sum(1 for r in results.values() if r.is_blurred)
        sharp_images = total_images - blurred_images
        
        scores = [r.blur_score for r in results.values()]
        avg_score = np.mean(scores)
        min_score = np.min(scores)
        max_score = np.max(scores)
        
        avg_processing_time = np.mean([r.processing_time for r in results.values()])
        
        # Get method and threshold from first result
        first_result = next(iter(results.values()))
        
        report = {
            "summary": {
                "total_images": total_images,
                "blurred_images": blurred_images,
                "sharp_images": sharp_images,
                "blur_percentage": (blurred_images / total_images) * 100,
                "method_used": first_result.method.value,
                "threshold": first_result.threshold
            },
            "statistics": {
                "average_blur_score": avg_score,
                "min_blur_score": min_score,
                "max_blur_score": max_score,
                "average_processing_time": avg_processing_time
            },
            "blurred_images": [
                {
                    "path": path,
                    "blur_score": result.blur_score,
                    "confidence": result.confidence
                }
                for path, result in results.items() if result.is_blurred
            ]
        }
        
        return report
    
    def export_results(self, results: Dict[str, BlurResult], output_path: Union[str, Path]):
        """
        Export results to JSON file.
        
        Args:
            results: Detection results to export
            output_path: Output file path
        """
        def serialize_result(result: BlurResult) -> Dict:
            return {
                "is_blurred": result.is_blurred,
                "blur_score": result.blur_score,
                "method": result.method.value,
                "threshold": result.threshold,
                "confidence": result.confidence,
                "image_shape": result.image_shape,
                "processing_time": result.processing_time
            }
        
        export_data = {
            "results": {path: serialize_result(result) for path, result in results.items()},
            "report": self.generate_report(results)
        }
        
        with open(output_path, 'w') as f:
            json.dump(export_data, f, indent=2)
        
        logger.info("Results exported to %s", output_path)
    
    def update_config(self, **kwargs):
        """
        Update configuration parameters.
        
        Args:
            **kwargs: Configuration parameters to update
        """
        for key, value in kwargs.items():
            if hasattr(self.config, key):
                setattr(self.config, key, value)
                logger.info("Updated config: %s = %s", key, value)
            else:
                logger.warning("Unknown config parameter: %s", key)
    
    def run(self):
        """
        Run the blur detection system.
        """
        self.generate_patches(gray=True)
        # Single image detection by patch
        result, _ = self.detect_blur_by_patch_LP_FFT_Sobel_nn(mask=True)
        result_df = pd.DataFrame(result)
        methods = result_df['method'].unique()
        img_name = os.path.basename(self.img_path)
        output = {
            "image_name": img_name
        }
        for method in methods:
            df = result_df[result_df['method'] == method]
            blurred = df[df['is_blurred'] == True]
            if blurred.empty:
                output[f"{method}_area"] = 0
                output[f"{method}_mean"] = 0
                output[f"{method}_min"] = 0
                continue
            blurred_score_mean = blurred['blur_score'].mean()
            blurred_count = len(blurred)
            blurred_score_min = blurred['blur_score'].min()
            output[f"{method}_area"] = blurred_count
            output[f"{method}_mean"] = blurred_score_mean
            output[f"{method}_min"] = blurred_score_min
        print(" ")
        return output
        # Threshold check and calculation on Normalized