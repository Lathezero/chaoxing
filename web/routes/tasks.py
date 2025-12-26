# -*- coding: utf-8 -*-
"""
Task Routes - Manage learning task execution
"""
from flask import request, jsonify, g
from web.routes import tasks_bp

from api.logger import logger
from web.services.task_manager import task_manager
from web.services.auth_service import require_chaoxing_auth
from web.db import get_db
from web.models import ChaoxingAccount


@tasks_bp.route('/start', methods=['POST'])
@require_chaoxing_auth
def start_tasks():
    """Start learning tasks for selected courses"""
    try:
        data = request.get_json()
        course_ids = data.get('course_ids', [])
        config = data.get('config', {})

        if not course_ids:
            return jsonify({'error': '请选择要学习的课程'}), 400

        # Use logged in account
        with get_db() as db:
            account = db.query(ChaoxingAccount).filter_by(
                id=g.account_id
            ).first()
            if not account:
                return jsonify({'error': '账号不存在'}), 404

        # Validate config
        config.setdefault('speed', 1.0)
        config.setdefault('jobs', 4)
        config.setdefault('notopen_action', 'retry')

        # Start tasks (only account_id needed now)
        task_id = task_manager.start_tasks(
            g.account_id,
            course_ids,
            config
        )

        return jsonify({
            'success': True,
            'task_id': task_id,
            'message': f'已开始学习 {len(course_ids)} 个课程'
        })
    except RuntimeError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        logger.error(f"Error starting tasks: {e}")
        return jsonify({
            'error': f'启动任务失败: {str(e)}'
        }), 500


@tasks_bp.route('/status', methods=['GET'])
@require_chaoxing_auth
def get_task_status():
    """Get current task status"""
    try:
        status = task_manager.get_task_status(g.account_id)
        return jsonify({
            'success': True,
            'status': status
        })
    except Exception as e:
        logger.error(f"Error getting task status: {e}")
        return jsonify({
            'error': f'获取任务状态失败: {str(e)}'
        }), 500


@tasks_bp.route('/history', methods=['GET'])
@require_chaoxing_auth
def get_task_history():
    """Get task history for logged in account"""
    try:
        with get_db() as db:
            from web.models import Task
            tasks = db.query(Task).filter_by(
                account_id=g.account_id
            ).order_by(Task.started_at.desc()).limit(20).all()

        return jsonify({
            'success': True,
            'tasks': [task.to_dict() for task in tasks]
        })
    except Exception as e:
        logger.error(f"Error getting task history: {e}")
        return jsonify({
            'error': f'获取任务历史失败: {str(e)}'
        }), 500


@tasks_bp.route('/stop', methods=['POST'])
@require_chaoxing_auth
def stop_tasks():
    """Stop running tasks"""
    try:
        task_manager.stop_tasks(g.account_id)
        return jsonify({
            'success': True,
            'message': '已停止所有任务'
        })
    except Exception as e:
        logger.error(f"Error stopping tasks: {e}")
        return jsonify({
            'error': f'停止任务失败: {str(e)}'
        }), 500


@tasks_bp.route('/pause', methods=['POST'])
@require_chaoxing_auth
def pause_tasks():
    """Pause running tasks"""
    try:
        task_manager.pause_tasks(g.account_id)
        return jsonify({
            'success': True,
            'message': '已暂停任务'
        })
    except Exception as e:
        logger.error(f"Error pausing tasks: {e}")
        return jsonify({
            'error': f'暂停任务失败: {str(e)}'
        }), 500


@tasks_bp.route('/resume', methods=['POST'])
@require_chaoxing_auth
def resume_tasks():
    """Resume paused tasks"""
    try:
        task_manager.resume_tasks(g.account_id)
        return jsonify({
            'success': True,
            'message': '已恢复任务'
        })
    except Exception as e:
        logger.error(f"Error resuming tasks: {e}")
        return jsonify({
            'error': f'恢复任务失败: {str(e)}'
        }), 500
