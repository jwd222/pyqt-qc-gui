import logging
import sys
from datetime import datetime
from pathlib import Path


# Define the root directory of the project to ensure paths are correct
# This goes up two levels from logger_setup.py -> app -> root
ROOT_DIR = Path(__file__).resolve().parents[2]


def setup_logging(log_dir: str = "logs",
                  console_level: int = logging.INFO,
                  file_level: int = logging.INFO) -> logging.Logger:
    """
    Configure logging for the HIT_Image_QC application.
    All child loggers (HIT_Image_QC.*) will inherit these handlers.

    Args:
        log_dir (str): Directory name for log files (relative to ROOT_DIR).
        console_level (int): Logging level for console.
        file_level (int): Logging level for file.

    Returns:
        logging.Logger: Configured logger instance.
    """
    logger = logging.getLogger("HIT_Image_QC")
    logger.setLevel(logging.DEBUG)   # capture everything
    logger.propagate = False

    # Only configure once
    if logger.hasHandlers():
        return logger

    # 1. Ensure log directory exists
    log_path = ROOT_DIR / log_dir
    log_path.mkdir(parents=True, exist_ok=True)

    # 2. Create a timestamped log file
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    log_file = log_path / f"log_{timestamp}.log"

    # 3. Define formatter (include thread + logger name)
    formatter = logging.Formatter(
        "%(asctime)s - %(threadName)s - %(name)s - %(levelname)s - "
        "[%(filename)s:%(lineno)d] - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # 4. File handler
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(file_level)
    file_handler.setFormatter(formatter)

    # 5. Console handler
    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setLevel(console_level)
    stream_handler.setFormatter(formatter)

    # 6. Attach handlers
    logger.addHandler(file_handler)
    logger.addHandler(stream_handler)

    logger.info("Logging configured successfully.")
    return logger
