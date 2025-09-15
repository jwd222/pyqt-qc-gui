# task_runner.py
from PySide6.QtCore import QRunnable, QThread, Qt, Signal, QObject
from typing import Callable, Any, Optional
from .logging_config import logging
from .exceptions import CustomError


class TaskSignals(QObject):
    """Signals for task completion and error."""
    done = Signal()
    error = Signal(str)
    taskFinished = Signal(object)  # Python object, works across threads


class TaskRunner(QRunnable):
    """Runnable task for async execution in QThreadPool."""

    def __init__(
        self,
        job: Callable[[], Any],
        on_done: Optional[Callable[[], None]] = None,
        on_error: Optional[Callable[[str], None]] = None,
    ) -> None:
        super().__init__()
        self.job = job
        self.on_done = on_done
        self.on_error = on_error
        self.signals = TaskSignals()
        self.logger = logging.getLogger(__name__)

        if on_done:
            self.logger.debug("Connecting done signal to on_done callback")
            self.signals.done.connect(on_done, Qt.ConnectionType.QueuedConnection)
            self.signals.done.connect(self._task_done, Qt.ConnectionType.QueuedConnection)
        if on_error:
            self.signals.error.connect(on_error, Qt.ConnectionType.QueuedConnection)

    def _task_done(self):
        """Emit taskFinished signal with self as argument."""
        self.logger.debug("Emitting taskFinished signal")
        self.signals.taskFinished.emit(self)

    def run(self) -> None:
        self.logger.debug("=== TASK RUNNER: Starting job execution ===")
        try:
            self.logger.debug("TASK RUNNER: About to call job function")
            self.job()
            self.logger.debug("TASK RUNNER: Job function completed successfully")

            self.logger.debug(f"Emitting done signal from thread: {QThread.currentThread()}")
            self.signals.done.emit()
            self.logger.debug("TASK RUNNER: Done signal emitted successfully")

            self.logger.debug("Emitting taskFinished signal")
            self.signals.taskFinished.emit(self)
            self.logger.debug("TASK RUNNER: taskFinished signal emitted successfully")

        except CustomError as e:
            self.logger.error(f"TASK RUNNER: CustomError caught: {str(e)}")
            self.signals.error.emit(str(e))
        except Exception as e:
            self.logger.error(
                f"TASK RUNNER: Unexpected error caught: {type(e).__name__}: {str(e)}"
            )
            self.logger.error("TASK RUNNER: Exception details:", exc_info=True)
            self.signals.error.emit(f"Unexpected error: {str(e)}")
