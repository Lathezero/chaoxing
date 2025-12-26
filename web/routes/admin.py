# -*- coding: utf-8 -*-
"""
Admin Dashboard Routes - Platform statistics and overview
"""
from flask import jsonify, g
from web.routes import admin_bp
from sqlalchemy import func
from api.logger import logger

from web.db import get_db
from web.models import User, ChaoxingAccount, Task, LearningRecord
from web.services.auth_service import require_admin


@admin_bp.route('/users', methods=['GET'])
@require_admin
def get_all_users():
    """Get all admin users (admin only)"""
    with get_db() as db:
        users = db.query(User).order_by(User.created_at.desc()).all()

    return jsonify({
        'success': True,
        'users': [user.to_dict() for user in users]
    })


@admin_bp.route('/stats', methods=['GET'])
@require_admin
def get_platform_stats():
    """Get platform statistics (admin only)"""
    with get_db() as db:
        # Count Chaoxing accounts
        account_count = db.query(func.count(ChaoxingAccount.id)).scalar()

        # Count tasks by state
        task_stats = db.query(
            Task.state,
            func.count(Task.id)
        ).group_by(Task.state).all()
        task_counts = {state: count for state, count in task_stats}

        # Count learning records
        learning_count = db.query(func.count(LearningRecord.id)).scalar()

        # Recent accounts
        recent_accounts = db.query(ChaoxingAccount).order_by(
            ChaoxingAccount.created_at.desc()
        ).limit(5).all()

        # Running tasks with account info
        running_tasks = db.query(Task).filter_by(state='running').all()

        return jsonify({
            'success': True,
            'stats': {
                'chaoxing_accounts': account_count,
                'tasks': {
                    'total': sum(task_counts.values()),
                    'running': task_counts.get('running', 0),
                    'completed': task_counts.get('completed', 0),
                    'error': task_counts.get('error', 0),
                },
                'learning_records': learning_count,
            },
            'recent_accounts': [a.to_dict() for a in recent_accounts],
            'running_tasks': [t.to_dict() for t in running_tasks]
        })


@admin_bp.route('/tasks', methods=['GET'])
@require_admin
def get_all_tasks():
    """Get all tasks across all accounts (admin only)"""
    with get_db() as db:
        tasks = db.query(Task).order_by(Task.started_at.desc()).limit(50).all()

    return jsonify({
        'success': True,
        'tasks': [task.to_dict() for task in tasks]
    })


@admin_bp.route('/learning', methods=['GET'])
@require_admin
def get_all_learning_records():
    """Get learning records across all accounts (admin only)"""
    with get_db() as db:
        records = db.query(LearningRecord).order_by(
            LearningRecord.completed_at.desc()
        ).limit(100).all()

    return jsonify({
        'success': True,
        'records': [record.to_dict() for record in records]
    })
