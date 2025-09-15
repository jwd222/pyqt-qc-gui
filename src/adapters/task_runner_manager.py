# task_runner_manager.py
from PySide6.QtCore import QThreadPool
from PySide6.QtCore import Qt
from typing import Callable, Any, Optional, List
from .logging_config import logging
from .exceptions import CustomError
from .task_runner import TaskRunner

class TaskRunnerManager:
    """Manager for running tasks asynchronously using QThreadPool."""
    
    def __init__(self, max_threads: int = 4) -> None:
        self.pool = QThreadPool.globalInstance()
        self.pool.setMaxThreadCount(max_threads)
        self.logger = logging.getLogger(__name__)
        self.active_tasks: List[TaskRunner] = []
        self.logger.info(f"TaskRunnerManager initialized with max threads: {max_threads}")

    def run(self, job: Callable[[], Any], on_done: Optional[Callable[[], None]] = None, on_error: Optional[Callable[[str], None]] = None) -> None:
        """Run a task asynchronously."""
        self.logger.debug("TASK RUNNER MANAGER: Creating TaskRunner")
        task = TaskRunner(job, on_done, on_error)  # No manager parameter
        task.signals.taskFinished.connect(self.task_finished, Qt.ConnectionType.QueuedConnection)  # Connect signal
        self.active_tasks.append(task)

        self.logger.debug("TASK RUNNER MANAGER: Attempting to start task")
        if not self.pool.tryStart(task):
            self.logger.error("TASK RUNNER MANAGER: Pool is full, cannot start task")
            task.signals.taskFinished.disconnect(self.task_finished)  # Disconnect if task fails
            self.active_tasks.remove(task)
            raise CustomError("Task runner pool is full")

        self.logger.debug("TASK RUNNER MANAGER: Task started successfully")
        self.logger.debug(f"TASK RUNNER MANAGER: Pool stats - Active: {self.pool.activeThreadCount()}, Max: {self.pool.maxThreadCount()}")

    def task_finished(self, task: TaskRunner) -> None:
        """Handle task completion."""
        self.logger.debug(f"TASK RUNNER MANAGER: Received taskFinished signal for task {id(task)}")
        if task in self.active_tasks:
            self.active_tasks.remove(task)
            task.signals.taskFinished.disconnect(self.task_finished)
            self.logger.debug("TASK RUNNER MANAGER: Task removed from active tasks")

    def stop_all_tasks(self) -> None:
        """Stop all active tasks."""
        self.logger.debug("TASK RUNNER MANAGER: Stopping all active tasks")
        for task in self.active_tasks[:]:  # Copy to avoid modifying while iterating
            try:
                task.signals.taskFinished.disconnect(self.task_finished)
                self.active_tasks.remove(task)
                self.logger.debug(f"TASK RUNNER MANAGER: Task {id(task)} stopped")
            except Exception as e:
                self.logger.error(f"TASK RUNNER MANAGER: Error stopping task {id(task)}: {str(e)}")
        self.logger.debug(f"TASK RUNNER MANAGER: All tasks stopped, active tasks: {len(self.active_tasks)}")
