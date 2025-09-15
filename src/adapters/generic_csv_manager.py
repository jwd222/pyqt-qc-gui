# src/imageqc_gui/adapters/csv_manager.py
import csv
import threading
import time
from pathlib import Path
from collections import defaultdict
from typing import Dict, Any, Optional, List
from imageqc_gui.adapters.logging_config import setup_logging, logging

class GenericCSVManager:
    """
    Generic batch CSV writer that supports flat or nested schema definitions.

    Features:
        - Schema-driven design: schema defines CSV structure (flat or nested dict).
        - Thread-safe batching with configurable batch size and save interval.
        - Atomic file writes to prevent corruption.
        - Reusable for any CSV type (QC, finance, logs, etc.).

    Example schema:
        qc_schema = {
            "Name": str,
            "Size": str,
            "Type": str,
            "Quality": {
                "Cloud": bool,
                "Cloud Shadow": bool,
                "Blur": bool
            }
        }
    """

    def __init__(
        self,
        output_dir: Path,
        schema: Dict[str, Any],
        batch_size: int = 50,
        save_interval: int = 30,
        filename: str = "results.csv",
        logger: Optional[logging.Logger] = None,
    ) -> None:
        """
        Args:
            output_dir: Directory where CSV will be written.
            schema: Nested dictionary defining CSV structure.
            batch_size: Number of updates before triggering save.
            save_interval: Max time (seconds) between saves.
            filename: Name of CSV file to write to.
            logger: Optional logger; if None, a module logger is used.
        """
        self.output_dir = output_dir
        self.schema = schema
        self.batch_size = batch_size
        self.save_interval = save_interval
        self.filename = filename

        self._results_cache: Dict[str, Dict[str, Any]] = defaultdict(dict)
        self._csv_lock = threading.Lock()
        self._batch_counter = 0
        self._last_save_time = time.time()

        # Ensure directory exists
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Flatten schema into CSV headers
        self.headers = self._flatten_schema(self.schema)

        # Configure logger
        if logger is None:
            setup_logging(console_level=logging.DEBUG)  # configures the root "HIT_Image_QC" logger
            logger = logging.getLogger(f"HIT_Image_QC.{self.__class__.__name__}")

        self.logger = logger
                
    # ----------------------------------------------------------------------
    # Schema Handling
    # ----------------------------------------------------------------------
    def _flatten_schema(self, schema: Dict[str, Any], parent_key: str = "") -> List[str]:
        """
        Flatten nested schema into a list of dot-separated column headers.

        Example:
            {"Quality": {"Cloud": bool, "Blur": bool}}
            -> ["Quality.Cloud", "Quality.Blur"]
        """
        headers = []
        for key, value in schema.items():
            full_key = f"{parent_key}.{key}" if parent_key else key
            if isinstance(value, dict):
                headers.extend(self._flatten_schema(value, full_key))
            else:
                headers.append(full_key)
        return headers

    def _initialize_row(self, row_id: str) -> Dict[str, Any]:
        """Create a blank row initialized with empty strings for all fields."""

        def recurse(schema: Dict[str, Any]) -> Dict[str, Any]:
            row = {}
            for k, v in schema.items():
                if isinstance(v, dict):
                    row.update(recurse(v))
                else:
                    row[k] = ""  # default empty value
            return row

        row = recurse(self.schema)
        row["_id"] = row_id  # internal identifier (not written to CSV)
        return row

    # ----------------------------------------------------------------------
    # Public API
    # ----------------------------------------------------------------------
    def add_result(self, row_id: str, field_path: str, value: Any) -> None:
        """
        Update a field in the cache row, creating row if needed.

        Args:
            row_id: Unique identifier (e.g., image name, transaction ID).
            field_path: Dot-separated field path (e.g., "Quality.Cloud").
            value: Value to store (will be cast to str).
        """
        with self._csv_lock:
            if row_id not in self._results_cache:
                self._results_cache[row_id] = self._initialize_row(row_id)
                
                # If schema has "name" (case-insensitive), auto-fill it
                for h in self.headers:
                    if h.lower() == "name":
                        self._results_cache[row_id][h] = row_id
                        break

            # Store by field name (full path)
            field_name = field_path
            self._results_cache[row_id][field_name] = str(value)

            self._batch_counter += 1

        self._check_and_save()

    def force_save(self) -> None:
        """Force save all cached results immediately."""
        if self._results_cache:
            self.save_batch()
            self.logger.info("Forced save of all cached results completed.")

    def get_cached_count(self) -> int:
        """Return number of cached rows."""
        with self._csv_lock:
            return len(self._results_cache)

    def clear_cache(self) -> None:
        """Clear in-memory results cache."""
        with self._csv_lock:
            self._results_cache.clear()
            self._batch_counter = 0
            self.logger.warning("Results cache cleared manually.")

    # ----------------------------------------------------------------------
    # Saving
    # ----------------------------------------------------------------------
    def _check_and_save(self) -> None:
        """Check batch/time thresholds and save if needed."""
        current_time = time.time()
        should_save = (
            self._batch_counter >= self.batch_size
            or (current_time - self._last_save_time) >= self.save_interval
        )

        if should_save:
            self.save_batch()

    def save_batch(self) -> None:
        """Save cached results to CSV using atomic write."""
        csv_path = self.output_dir / self.filename

        try:
            with self._csv_lock:
                if not self._results_cache:
                    return

                # Snapshot for safe writing
                data_to_save = {k: dict(v) for k, v in self._results_cache.items()}
                self._batch_counter = 0
                self._last_save_time = time.time()

            # Write to temporary file
            temp_csv_path = csv_path.with_suffix(".tmp")
            with open(temp_csv_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=self.headers)
                writer.writeheader()
                for row in data_to_save.values():
                    row_data = {h: row.get(h, "") for h in self.headers}
                    writer.writerow(row_data)

            # Replace old file atomically
            temp_csv_path.replace(csv_path)

            self.logger.debug(f"Batch saved {len(data_to_save)} rows to {csv_path}")

        except Exception as e:
            self.logger.error(f"Failed to save batch results: {e}", exc_info=True)
            raise
