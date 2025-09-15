# src/imageqc_gui/adapters/csv_manager.py
import csv
import threading
import time
from pathlib import Path
from collections import defaultdict
from typing import Dict, Any, Optional
from imageqc_gui.adapters.logging_config import setup_logging, logging

class CSVResultsManager:
    """Handles efficient batch writing of quality control results to CSV."""
    
    def __init__(self, output_dir: Path, logger: Optional[logging.Logger] = None, batch_size: int = 50, save_interval: int = 30):
        self.output_dir = output_dir
        self.batch_size = batch_size
        self.save_interval = save_interval
        
        # In-memory storage for results
        self._results_cache: Dict[str, Dict[str, Any]] = defaultdict(dict)
        self._csv_lock = threading.Lock()
        self._batch_counter = 0
        self._last_save_time = time.time()
        
        # Ensure logging is configured
        if logger is None:
            setup_logging(console_level=logging.DEBUG)  # configures the root "HIT_Image_QC" logger
            logger = logging.getLogger(f"HIT_Image_QC.{self.__class__.__name__}")

        self.logger = logger
        
        # Ensure output directory exists
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
    def add_result(self, image_path: str, control_type: str, value: bool) -> None:
        """Add a quality control result to the cache.
        
        Args:
            image_path: Path of the processed image.
            control_type: Type of quality control check.
            value: Boolean result of the quality control check.
        """
        image_name = Path(image_path).name
        
        with self._csv_lock:
            # Initialize image data if not exists
            if image_name not in self._results_cache:
                img = Path(image_path)
                self._results_cache[image_name] = {
                    'Name': image_name,
                    'Size': f"{img.stat().st_size / 1024:.2f} KB" if img.exists() else "",
                    'Type': img.suffix[1:].upper() if img.suffix else "",
                    'Cloud': '',
                    'Cloud Shadow': '',
                    'Blur': '',
                    'Discoloration': '',
                    'Burned Out Areas': '',
                    'Glares': '',
                    '_image_path': image_path  # Keep for reference
                }
            
            # Update specific control type
            control_to_csv_map = {
                'cloud': 'Cloud',
                'cloud_shadow': 'Cloud Shadow', 
                'blur': 'Blur',
                'discoloration': 'Discoloration',
                'burned_out_areas': 'Burned Out Areas',
                'glares': 'Glares'
            }
            
            csv_column = control_to_csv_map.get(control_type)
            if csv_column:
                self._results_cache[image_name][csv_column] = str(value)
            
            self._batch_counter += 1
        
        # Check if we should save
        self._check_and_save()
        
    def _check_and_save(self) -> None:
        """Check if conditions are met for saving and save if needed."""
        current_time = time.time()
        should_save = (
            self._batch_counter >= self.batch_size or 
            (current_time - self._last_save_time) >= self.save_interval
        )
        
        if should_save:
            self.save_batch()
            
    def save_batch(self) -> None:
        """Save cached results to CSV file efficiently."""
        try:
            csv_path = self.output_dir / "quality_control_results.csv"
            
            with self._csv_lock:
                if not self._results_cache:
                    return
                
                # Create a snapshot of current data
                data_to_save = {k: dict(v) for k, v in self._results_cache.items()}
                self._batch_counter = 0
                self._last_save_time = time.time()
            
            # Write to temporary file first (atomic write pattern)
            temp_csv_path = csv_path.with_suffix('.tmp')
            headers = ['Name', 'Size', 'Type', 'Cloud', 'Cloud Shadow', 'Blur', 
                      'Discoloration', 'Burned Out Areas', 'Glares']
            
            with open(temp_csv_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=headers)
                writer.writeheader()
                for row_data in data_to_save.values():
                    # Filter out internal fields
                    clean_data = {k: row_data.get(k, '') for k in headers}
                    writer.writerow(clean_data)
            
            # Atomic move - prevents corruption if process crashes during write
            temp_csv_path.replace(csv_path)
            
            self.logger.debug(f"Batch saved {len(data_to_save)} results to CSV")
            
        except Exception as e:
            self.logger.error(f"Failed to save batch results: {str(e)}")
            raise
            
    def force_save(self) -> None:
        """Force save all cached results immediately."""
        if self._results_cache:
            self.save_batch()
            self.logger.info("Forced save of all cached results completed")
            
    def get_cached_count(self) -> int:
        """Get number of cached results not yet saved."""
        with self._csv_lock:
            return len(self._results_cache)
            
    def clear_cache(self) -> None:
        """Clear the results cache (use with caution)."""
        with self._csv_lock:
            self._results_cache.clear()
            self._batch_counter = 0