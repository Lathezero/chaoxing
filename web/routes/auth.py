# -*- coding: utf-8 -*-
"""
Authentication Routes - Login with Chaoxing credentials or admin account
"""
from flask import request, jsonify, g
from web.routes import auth_bp
from api.logger import logger

from web.services.auth_service import AuthService, require_auth


@auth_bp.route('/login', methods=['POST'])
def login():
    """Login with Chaoxing credentials or admin account"""
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    login_type = data.get('type', 'chaoxing')  # 'chaoxing' or 'admin'

    if not username or not password:
        return jsonify({'success': False, 'error': '用户名和密码不能为空'}), 400

    try:
        if login_type == 'admin':
            # Admin login
            success, result = AuthService.login_admin(username, password)
            if success:
                logger.info(f"Admin logged in: {username}")
                return jsonify({
                    'success': True,
                    'message': '管理员登录成功',
                    'login_type': 'admin',
                    **result
                })
            else:
                return jsonify({'success': False, 'error': result}), 401
        else:
            # Chaoxing login
            success, result = AuthService.login_with_chaoxing(username, password)
            if success:
                logger.info(f"User logged in with Chaoxing: {username}")
                return jsonify({
                    'success': True,
                    'message': '登录成功',
                    'login_type': 'chaoxing',
                    **result
                })
            else:
                return jsonify({'success': False, 'error': result}), 401
    except Exception as e:
        logger.error(f"Login error: {e}")
        return jsonify({'success': False, 'error': f'登录出错: {str(e)}'}), 500


@auth_bp.route('/refresh', methods=['POST'])
def refresh():
    """Refresh access token using refresh token"""
    data = request.get_json()
    refresh_token = data.get('refresh_token')

    if not refresh_token:
        return jsonify({'error': 'Missing refresh token'}), 400

    try:
        payload = AuthService.decode_token(refresh_token)
        if not payload or payload.get('type') != 'refresh':
            return jsonify({'error': 'Invalid refresh token'}), 401

        # Check if admin or account token
        sub = payload['sub']
        is_admin = sub.startswith('admin_')

        from web.db import get_db
        from web.models import User, ChaoxingAccount

        with get_db() as db:
            if is_admin:
                user_id = int(sub.split('_')[1])
                user = db.query(User).filter_by(id=user_id).first()
                if not user:
                    return jsonify({'error': 'User not found'}), 401
                access_token = AuthService.generate_admin_token(user)
            else:
                account = db.query(ChaoxingAccount).filter_by(id=sub).first()
                if not account:
                    return jsonify({'error': 'Account not found'}), 401
                access_token = AuthService.generate_access_token(account)

        return jsonify({
            'success': True,
            'access_token': access_token
        })
    except Exception as e:
        logger.error(f"Token refresh error: {e}")
        return jsonify({'error': f'刷新失败: {str(e)}'}), 500


@auth_bp.route('/logout', methods=['POST'])
def logout():
    """Logout (client should discard tokens)"""
    return jsonify({'success': True, 'message': '已退出登录'})


@auth_bp.route('/me', methods=['GET'])
@require_auth
def get_current_user():
    """Get current logged in user info"""
    if g.is_admin:
        return jsonify({
            'success': True,
            'login_type': 'admin',
            'user': g.user  # Already a dict
        })
    else:
        return jsonify({
            'success': True,
            'login_type': 'chaoxing',
            'account': g.account  # Already a dict
        })
