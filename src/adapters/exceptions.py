from typing import Optional

class CustomError(Exception):
    """Base class for custom errors in the application.

    This class can be extended for specific error types, allowing centralized error handling.

    Args:
        message: Optional error message.
        cause: Optional cause of the error.
    """
    def __init__(self, message: Optional[str] = None, cause: Optional[Exception] = None) -> None:
        if message:
            self.message = message
        else:
            self.message = "An error occurred in the application."
        if cause:
            self.cause = cause
        super().__init__(self.message)

class FileNotFoundCustomError(CustomError):
    """Custom error for file not found scenarios."""
    pass

class InvalidInputCustomError(CustomError):
    """Custom error for invalid input."""
    pass

class InferenceError(CustomError):
    """Custom error for inference failures."""
    pass

class SaveError(CustomError):
    """Custom error for save operations."""
    pass