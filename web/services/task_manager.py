# -*- coding: utf-8 -*-
"""
Multi-User Task Manager - Manages TaskService instances for each account
"""
import threading
from datetime import datetime
from typing import Dict, Optional, Tuple, Any, Callable

from api.logger import logger
from web.db import get_db_session
from web.models import User, ChaoxingAccount, Task
from web.services.task_service import TaskService, TaskState, emit_progress


class UserTaskContext:
    """Context for an account's task service"""

    def __init__(self, account_id: int, task_service: TaskService):
        self.account_id = account_id
        self.task_service = task_service

    def emit_progress(self, event_type: str, data: dict):
        """Emit progress event for this account"""
        emit_user_progress(self.account_id, event_type, data)


class TaskManager:
    """
    Manages TaskService instances for each account.
    Each account can run one task at a time.
    """

    _instance: Optional['TaskManager'] = None
    _lock = threading.Lock()

    def __init__(self):
        self._account_tasks: Dict[int, UserTaskContext] = {}
        self._lock = threading.Lock()

    @classmethod
    def get_instance(cls) -> 'TaskManager':
        """Get singleton instance"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    def get_task_service(self, account_id: int) -> TaskService:
        """Get or create TaskService for account"""
        key = account_id

        with self._lock:
            if key not in self._account_tasks:
                # Check if there's a running task in database to resume
                task_record = self._get_running_task_from_db(account_id)
                if task_record:
                    logger.info(f"Resuming task {task_record.task_id} for account {account_id}")
                    task_service = self._create_task_service_from_db(task_record)
                else:
                    task_service = TaskService()

                context = UserTaskContext(account_id, task_service)
                self._account_tasks[key] = context

            return self._account_tasks[key].task_service

    def start_tasks(
        self,
        account_id: int,
        course_ids: list[str],
        config: dict[str, Any]
    ) -> str:
        """Start learning tasks for an account"""
        # Get task service
        task_service = self.get_task_service(account_id)

        # Check if already running
        if task_service.get_status()['state'] == TaskState.RUNNING.value:
            raise RuntimeError("任务已在运行中")

        # Setup progress callback for this account
        self._setup_progress_callback(account_id)

        # Start tasks
        task_id = task_service.start_tasks(course_ids, config)

        # Save task to database
        self._save_task_to_db(account_id, task_id, course_ids, config)

        logger.info(f"Started task {task_id} for account {account_id}")
        return task_id

    def _setup_progress_callback(self, account_id: int):
        """Setup progress callback to emit to specific user"""
        def progress_callback(event_type: str, data: dict):
            emit_user_progress(account_id, event_type, data)

        from web.services.task_service import set_progress_callback
        set_progress_callback(progress_callback)

    def _save_task_to_db(
        self,
        account_id: int,
        task_id: str,
        course_ids: list[str],
        config: dict[str, Any]
    ):
        """Save task record to database"""
        db = get_db_session()
        try:
            task = Task(
                account_id=account_id,
                task_id=task_id,
                state='running',
                course_ids=str(course_ids),  # Will be converted by property
                config_json='',  # Will be converted by property
            )
            task.course_list = course_ids
            task.config = config
            task.started_at = datetime.utcnow()

            db.add(task)
            db.commit()
        except Exception as e:
            logger.error(f"Failed to save task to DB: {e}")
            db.rollback()

    def _get_running_task_from_db(self, account_id: int) -> Optional[Task]:
        """Check if there's a running task to resume"""
        db = get_db_session()
        try:
            return db.query(Task).filter_by(
                account_id=account_id,
                state='running'
            ).first()
        finally:
            pass  # Don't close session yet

    def _create_task_service_from_db(self, task_record: Task) -> TaskService:
        """Create TaskService from saved task record"""
        task_service = TaskService()
        # Could restore state here if needed
        task_service._task_id = task_record.task_id
        task_service._config = task_record.config
        return task_service

    def update_task_state(self, account_id: int, state: str, error_message: str = None):
        """Update task state in database"""
        db = get_db_session()
        try:
            task = db.query(Task).filter_by(
                account_id=account_id,
                state='running'
            ).first()

            if task:
                task.state = state
                if state == 'completed' or state == 'stopped' or state == 'error':
                    task.completed_at = datetime.utcnow()
                if error_message:
                    task.error_message = error_message
                db.commit()
        except Exception as e:
            logger.error(f"Failed to update task state: {e}")
            db.rollback()

    def get_task_status(self, account_id: int) -> dict:
        """Get task status for account"""
        task_service = self.get_task_service(account_id)
        return task_service.get_status()

    def stop_tasks(self, account_id: int):
        """Stop running tasks for account"""
        task_service = self.get_task_service(account_id)
        task_service.stop_tasks()
        self.update_task_state(account_id, 'stopped')

    def pause_tasks(self, account_id: int):
        """Pause running tasks for account"""
        task_service = self.get_task_service(account_id)
        task_service.pause_tasks()
        self.update_task_state(account_id, 'paused')

    def resume_tasks(self, account_id: int):
        """Resume paused tasks for account"""
        task_service = self.get_task_service(account_id)
        task_service.resume_tasks()
        self.update_task_state(account_id, 'running')


# User-isolated progress emission
def emit_user_progress(account_id: int, event_type: str, data: dict):
    """Emit progress event to specific user via WebSocket"""
    # Import here to avoid circular import
    try:
        from web.websocket import emit_to_user
        emit_to_user(account_id, event_type, data)
    except ImportError:
        # Fallback to global callback if WebSocket not yet initialized
        from web.services.task_service import emit_progress
        emit_progress(event_type, data)


# Global task manager instance
task_manager = TaskManager()
