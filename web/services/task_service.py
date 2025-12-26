# -*- coding: utf-8 -*-
"""
Background Task Service - Manages learning task execution in background threads
"""
import threading
import time
import uuid
from enum import Enum
from queue import PriorityQueue
from dataclasses import dataclass, field
from typing import Any, Callable, Optional
from concurrent.futures.thread import ThreadPoolExecutor

from api.base import Chaoxing, StudyResult
from api.answer import Tiku
from api.logger import logger


class ShutDown(Exception):
    """Exception to signal thread shutdown"""
    pass


class TaskState(Enum):
    """Task execution states"""
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPED = "stopped"
    COMPLETED = "completed"
    ERROR = "error"


class ChapterResult(Enum):
    SUCCESS = 0
    ERROR = 1
    NOT_OPEN = 2
    PENDING = 3


@dataclass(order=True)
class ChapterTask:
    index: int
    point: dict[str, Any]
    result: ChapterResult = ChapterResult.PENDING
    tries: int = 0


# Global progress callback for WebSocket updates
_progress_callback: Optional[Callable] = None


def set_progress_callback(callback: Callable):
    """Set the progress callback for WebSocket updates"""
    global _progress_callback
    _progress_callback = callback


def emit_progress(event_type: str, data: dict):
    """Emit progress event via callback if available"""
    global _progress_callback
    if _progress_callback:
        _progress_callback(event_type, data)


class TaskService:
    """Service for managing background task execution"""

    def __init__(self):
        self._state = TaskState.IDLE
        self._task_id: Optional[str] = None
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._config: dict[str, Any] = {}
        self._current_chaoxing: Optional[Chaoxing] = None
        self._pause_event = threading.Event()
        self._pause_event.set()  # Start unpaused
        self._stop_requested = False

    def start_tasks(self, course_ids: list[str], config: dict[str, Any]) -> str:
        """Start learning tasks for the given courses"""
        with self._lock:
            if self._state == TaskState.RUNNING:
                raise RuntimeError("任务已在运行中")

            self._task_id = str(uuid.uuid4())
            self._config = config
            self._stop_requested = False
            self._pause_event.set()

            # Start task in background thread
            self._thread = threading.Thread(
                target=self._run_tasks,
                args=(course_ids,),
                daemon=True
            )
            self._thread.start()

            self._state = TaskState.RUNNING
            emit_progress('task_started', {'task_id': self._task_id})

            return self._task_id

    def _run_tasks(self, course_ids: list[str]):
        """Run learning tasks in background thread"""
        try:
            # Update cookies before starting tasks
            from api.base import SessionManager
            try:
                SessionManager.update_cookies()
            except Exception as e:
                logger.warning(f"Failed to update cookies: {e}")

            # Initialize Tiku with config
            tiku_config = self._config.get('tiku', {})
            logger.debug(f"Config received: {self._config}")
            logger.info(f"Tiku config: provider={tiku_config.get('provider')}, delay={tiku_config.get('delay')}, submit={tiku_config.get('submit')}, cover_rate={tiku_config.get('cover_rate')}")

            tiku = Tiku()
            if tiku_config and tiku_config.get('provider'):
                tiku.config_set(tiku_config)
                logger.info(f"Config set, getting tiku from config...")
                tiku = tiku.get_tiku_from_config()
                logger.info(f"get_tiku_from_config returned: {tiku}, name={tiku.name if tiku else 'None'}")
                if tiku:
                    tiku.init_tiku()
                    logger.info(f"Tiku initialized: {tiku.name}, SUBMIT={tiku.SUBMIT}, COVER_RATE={tiku.COVER_RATE}")
                else:
                    logger.warning("No tiku provider configured")
                    tiku = None
            else:
                logger.warning("No tiku config or provider specified")
                tiku = None

            # Get query delay setting
            query_delay = tiku_config.get('delay', 0) if tiku_config else 0

            # Initialize Chaoxing client
            self._current_chaoxing = Chaoxing(account=None, tiku=tiku, query_delay=query_delay)

            # Verify login is still valid
            try:
                uid = self._current_chaoxing.get_uid()
                logger.info(f"Task execution started with UID: {uid}")
            except ValueError:
                raise ValueError("登录已过期，请重新登录")

            # Get all courses
            all_courses = self._current_chaoxing.get_course_list()

            # Filter selected courses
            selected_courses = [
                c for c in all_courses
                if str(c['courseId']) in course_ids
            ]

            emit_progress('courses_loaded', {
                'total': len(selected_courses),
                'courses': [{'id': c['courseId'], 'name': c['title']} for c in selected_courses]
            })

            # Process each course
            for idx, course in enumerate(selected_courses):
                if self._stop_requested:
                    break

                self._wait_if_paused()

                emit_progress('course_started', {
                    'index': idx,
                    'course_id': course['courseId'],
                    'course_name': course['title']
                })

                # Process course
                self._process_course(course, idx)

            self._state = TaskState.COMPLETED
            emit_progress('task_completed', {
                'task_id': self._task_id,
                'message': '所有课程学习任务已完成'
            })

        except Exception as e:
            logger.error(f"Task execution error: {e}")
            self._state = TaskState.ERROR
            emit_progress('task_error', {
                'task_id': self._task_id,
                'error': str(e)
            })

    def _process_course(self, course: dict, course_index: int):
        """Process a single course"""
        try:
            logger.info(f"开始学习课程: {course['title']}")

            # Get course points
            point_list = self._current_chaoxing.get_course_point(
                course["courseId"],
                course["clazzId"],
                course["cpi"]
            )

            points = point_list.get("points", [])
            total_points = len(points)

            emit_progress('course_progress', {
                'course_id': course['courseId'],
                'total_chapters': total_points,
                'chapters': [{'id': i, 'title': p['title'], 'completed': p.get('has_finished', False)}
                           for i, p in enumerate(points)]
            })

            # Create chapter tasks
            tasks = [
                ChapterTask(point=point, index=i)
                for i, point in enumerate(points)
            ]

            # Process chapters
            for task in tasks:
                if self._stop_requested:
                    break

                self._wait_if_paused()

                result = self._process_chapter(course, task.point, task.index)

                emit_progress('chapter_completed', {
                    'course_id': course['courseId'],
                    'chapter_index': task.index,
                    'result': result.name,
                    'title': task.point['title']
                })

        except Exception as e:
            logger.error(f"Error processing course: {e}")
            emit_progress('course_error', {
                'course_id': course['courseId'],
                'error': str(e)
            })

    def _process_chapter(self, course: dict, point: dict, index: int) -> ChapterResult:
        """Process a single chapter"""
        try:
            logger.info(f"当前章节: {point['title']}")

            # Note: Don't skip chapters based on has_finished flag from course list page
            # This flag is not reliable - it may show completed even when some tasks are not done
            # Instead, we always fetch the job list and let the card-level isPassed flag determine which tasks to skip

            # Rate limiting
            time.sleep(0.1)

            # Get job list
            jobs, job_info = self._current_chaoxing.get_job_list(course, point)

            logger.info(f"章节 '{point['title']}' 包含 {len(jobs)} 个待处理任务")

            # Check if chapter is not open
            if job_info.get("notOpen", False):
                return ChapterResult.NOT_OPEN

            if not jobs:
                logger.info(f"章节 '{point['title']}' 没有需要处理的任务")
                return ChapterResult.SUCCESS

            # Process jobs
            job_results = []
            with ThreadPoolExecutor(max_workers=5) as executor:
                for result in executor.map(
                    lambda job: self._process_job(course, job, job_info),
                    jobs
                ):
                    job_results.append(result)

            # Check if all jobs succeeded
            for result in job_results:
                if result.is_failure():
                    return ChapterResult.ERROR

            return ChapterResult.SUCCESS

        except Exception as e:
            logger.error(f"Error processing chapter: {e}")
            return ChapterResult.ERROR

    def _process_job(self, course: dict, job: dict, job_info: dict) -> StudyResult:
        """Process a single job"""
        job_type = job.get('type')
        job_name = job.get('name', '未知任务')
        logger.info(f"处理任务: [{job_type}] {job_name}")

        if job_type == 'video':
            return self._current_chaoxing.study_video(
                course, job, job_info,
                _speed=self._config.get('speed', 1.0),
                _type="Video"
            )
        elif job_type == 'document':
            return self._current_chaoxing.study_document(course, job)
        elif job_type == 'workid':
            return self._current_chaoxing.study_work(course, job, job_info)
        elif job_type == 'read':
            return self._current_chaoxing.study_read(course, job, job_info)
        elif job_type == 'live':
            # Live tasks are handled separately
            return StudyResult.SUCCESS
        else:
            logger.warning(f"未知任务类型: {job_type}")
            return StudyResult.ERROR

    def _wait_if_paused(self):
        """Wait if task is paused"""
        while not self._pause_event.is_set() and not self._stop_requested:
            time.sleep(0.1)

    def stop_tasks(self):
        """Stop running tasks"""
        with self._lock:
            if self._state not in [TaskState.RUNNING, TaskState.PAUSED]:
                return

            self._stop_requested = True
            self._pause_event.set()  # Unpause to allow stop
            self._state = TaskState.STOPPED
            emit_progress('task_stopped', {'message': '任务已停止'})

    def pause_tasks(self):
        """Pause running tasks"""
        with self._lock:
            if self._state != TaskState.RUNNING:
                return

            self._pause_event.clear()
            self._state = TaskState.PAUSED
            emit_progress('task_paused', {'message': '任务已暂停'})

    def resume_tasks(self):
        """Resume paused tasks"""
        with self._lock:
            if self._state != TaskState.PAUSED:
                return

            self._pause_event.set()
            self._state = TaskState.RUNNING
            emit_progress('task_resumed', {'message': '任务已恢复'})

    def get_status(self) -> dict:
        """Get current task status"""
        with self._lock:
            return {
                'state': self._state.value,
                'task_id': self._task_id,
                'config': self._config
            }


# Global task service instance
task_service = TaskService()
