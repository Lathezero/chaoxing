# -*- coding: utf-8 -*-
"""
Course Routes - Get course list and chapters
"""
import json
from flask import request, jsonify, g
from web.routes import courses_bp

from api.base import Chaoxing, Account, SessionManager
from api.cookies import save_cookies, use_cookies, load_cookies_to_session
from api.logger import logger
from web.services.auth_service import require_chaoxing_auth
from web.db import get_db
from web.models import ChaoxingAccount
from cryptography.fernet import Fernet
import base64


# AES decryption
from cryptography.fernet import Fernet
import os
ENCRYPTION_KEY = os.environ.get('ENCRYPTION_KEY', b'UDsOqVWBKx9GnrV87k8hPWJrTrc_YTnHDkxxAchpY5c=')
cipher = Fernet(ENCRYPTION_KEY)


def decrypt_password(encrypted: str) -> str:
    """Decrypt password using AES"""
    return cipher.decrypt(encrypted.encode('utf-8')).decode('utf-8')


def _get_chaoxing_client():
    """Helper to get authenticated Chaoxing client for logged in user"""
    import requests

    with get_db() as db:
        account = db.query(ChaoxingAccount).filter_by(
            id=g.account_id
        ).first()

        if not account:
            return None, None

        # Capture account_id before session closes
        account_id = account.id

        # Decrypt password
        password = decrypt_password(account.password_encrypted)

        # Create Chaoxing client with dedicated session
        acc = Account(account.username, password)

        # Create a dedicated session for this account (multi-user support)
        account_session = requests.Session()
        from api.config import GlobalConst as gc
        account_session.headers.update(gc.HEADERS)
        acc.set_session(account_session)

        chaoxing = Chaoxing(account=acc, tiku=None)

        # Load cookies if available (deserialize from JSON)
        if account.cookies:
            stored_cookies = json.loads(account.cookies) if isinstance(account.cookies, str) else account.cookies
            # Load cookies into account's session
            load_cookies_to_session(account_session, stored_cookies)
            # Try login with cookies
            result = chaoxing.login(login_with_cookies=True)
            if result['status']:
                # Return account_id instead of account object
                return chaoxing, account_id

        # If cookies failed, login with password
        result = chaoxing.login(login_with_cookies=False)
        if result['status']:
            # Copy cookies from global SessionManager to account session
            from api.base import SessionManager
            global_cookies = SessionManager.get_instance()._session.cookies
            for name, value in global_cookies.items():
                account_session.cookies.set(name, value)

            # Save new cookies (serialize to JSON)
            new_cookies = dict(account_session.cookies)
            account.cookies = json.dumps(new_cookies)
            db.commit()
            # Return account_id instead of account object
            return chaoxing, account_id

        return None, None


@courses_bp.route('', methods=['GET'])
@require_chaoxing_auth
def list_courses():
    """Get all available courses for logged in user"""
    try:
        chaoxing, account_id = _get_chaoxing_client()
        if not chaoxing:
            return jsonify({'error': '未登录'}), 401

        # Get courses
        courses = chaoxing.get_course_list()

        return jsonify({
            'success': True,
            'courses': courses,
            'account_id': account_id
        })
    except ValueError as e:
        logger.error(f"Session expired: {e}")
        return jsonify({'error': '登录已过期，请重新登录'}), 401
    except Exception as e:
        logger.error(f"Error getting courses: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return jsonify({
            'error': f'获取课程列表失败: {str(e)}'
        }), 500


@courses_bp.route('/<course_id>', methods=['GET'])
@require_chaoxing_auth
def get_course(course_id):
    """Get course details"""
    try:
        chaoxing, account_id = _get_chaoxing_client()
        if not chaoxing:
            return jsonify({'error': '未登录'}), 401

        courses = chaoxing.get_course_list()
        course = next((c for c in courses if str(c['courseId']) == str(course_id)), None)

        if not course:
            return jsonify({'error': '课程不存在'}), 404

        return jsonify({
            'success': True,
            'course': course
        })
    except Exception as e:
        logger.error(f"Error getting course: {e}")
        return jsonify({
            'error': f'获取课程详情失败: {str(e)}'
        }), 500


@courses_bp.route('/<course_id>/points', methods=['GET'])
@require_chaoxing_auth
def get_course_points(course_id):
    """Get course chapters/points"""
    try:
        chaoxing, account_id = _get_chaoxing_client()
        if not chaoxing:
            return jsonify({'error': '未登录'}), 401

        courses = chaoxing.get_course_list()
        course = next((c for c in courses if str(c['courseId']) == str(course_id)), None)

        if not course:
            return jsonify({'error': '课程不存在'}), 404

        points = chaoxing.get_course_point(
            course['courseId'],
            course['clazzId'],
            course['cpi']
        )

        return jsonify({
            'success': True,
            'points': points
        })
    except Exception as e:
        logger.error(f"Error getting course points: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return jsonify({
            'error': f'获取课程章节失败: {str(e)}'
        }), 500
