# -*- coding: utf-8 -*-
"""
Chaoxing Account Management Routes - Admin only
"""
import json
from flask import request, jsonify, g
from web.routes import accounts_bp
from api.logger import logger

from web.db import get_db
from web.models import ChaoxingAccount
from web.services.auth_service import require_admin
from api.base import Chaoxing, Account
from api.cookies import save_cookies, use_cookies
from cryptography.fernet import Fernet
import base64


# AES encryption key
import os
ENCRYPTION_KEY = os.environ.get('ENCRYPTION_KEY', b'UDsOqVWBKx9GnrV87k8hPWJrTrc_YTnHDkxxAchpY5c=')
cipher = Fernet(ENCRYPTION_KEY)


def encrypt_password(password: str) -> str:
    """Encrypt password using AES"""
    return cipher.encrypt(password.encode('utf-8')).decode('utf-8')


@accounts_bp.route('', methods=['GET'])
@require_admin
def list_accounts():
    """Get all Chaoxing accounts (admin only)"""
    with get_db() as db:
        accounts = db.query(ChaoxingAccount).all()

        return jsonify({
            'success': True,
            'accounts': [acc.to_dict(include_sensitive=False) for acc in accounts]
        })


@accounts_bp.route('', methods=['POST'])
@require_admin
def add_account():
    """Add new Chaoxing account (admin only) - No password needed initially"""
    data = request.get_json()
    account_name = data.get('account_name')  # Display name
    username = data.get('username')  # Chaoxing username

    if not username:
        return jsonify({'success': False, 'error': '用户名不能为空'}), 400

    if not account_name:
        return jsonify({'success': False, 'error': '显示名字不能为空'}), 400

    # Get admin username from g (set by decorator)
    admin_username = getattr(g, 'username', 'admin')

    try:
        with get_db() as db:
            # Check if account already exists
            existing = db.query(ChaoxingAccount).filter_by(
                username=username
            ).first()
            if existing:
                return jsonify({'success': False, 'error': '该账号已存在'}), 400

            # Create account without password initially
            # Password will be set when user logs in for the first time
            account = ChaoxingAccount(
                user_id=0,  # No user association needed
                account_name=account_name,
                username=username,
                password_encrypted='',  # Empty initially, set on first login
                is_active=True
            )

            db.add(account)
            db.flush()

            account_id = account.id

        logger.info(f"Admin {admin_username} added Chaoxing account: {username} ({account_name})")
        return jsonify({
            'success': True,
            'message': '账号添加成功',
            'account': {
                'id': account_id,
                'account_name': account_name,
                'username': username,
                'is_active': True
            }
        })

    except Exception as e:
        logger.error(f"Add account error: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return jsonify({'success': False, 'error': f'添加账号出错: {str(e)}'}), 500


@accounts_bp.route('/<int:account_id>', methods=['DELETE'])
@require_admin
def delete_account(account_id):
    """Delete Chaoxing account (admin only)"""
    admin_username = getattr(g, 'username', 'admin')

    with get_db() as db:
        account = db.query(ChaoxingAccount).filter_by(
            id=account_id
        ).first()

        if not account:
            return jsonify({'success': False, 'error': '账号不存在'}), 404

        try:
            username = account.username
            db.delete(account)

            logger.info(f"Admin {admin_username} deleted Chaoxing account: {username}")
            return jsonify({'success': True, 'message': '账号删除成功'})

        except Exception as e:
            logger.error(f"Delete account error: {e}")
            return jsonify({'success': False, 'error': f'删除账号出错: {str(e)}'}), 500


@accounts_bp.route('/<int:account_id>', methods=['PUT'])
@require_admin
def update_account(account_id):
    """Update Chaoxing account (admin only)"""
    data = request.get_json()
    account_name = data.get('account_name')
    password = data.get('password')
    admin_username = getattr(g, 'username', 'admin')

    with get_db() as db:
        account = db.query(ChaoxingAccount).filter_by(
            id=account_id
        ).first()

        if not account:
            return jsonify({'success': False, 'error': '账号不存在'}), 404

        try:
            if account_name:
                account.account_name = account_name

            if password:
                account.password_encrypted = encrypt_password(password)

            logger.info(f"Admin {admin_username} updated Chaoxing account: {account.username}")
            return jsonify({
                'success': True,
                'message': '账号更新成功',
                'account': account.to_dict(include_sensitive=False)
            })

        except Exception as e:
            logger.error(f"Update account error: {e}")
            return jsonify({'success': False, 'error': f'更新账号出错: {str(e)}'}), 500


@accounts_bp.route('/<int:account_id>/status', methods=['GET'])
@require_admin
def check_account_status(account_id):
    """Check Chaoxing login status (admin only)"""
    from web.services.auth_service import decrypt_password

    with get_db() as db:
        account = db.query(ChaoxingAccount).filter_by(
            id=account_id
        ).first()

        if not account:
            return jsonify({'success': False, 'error': '账号不存在'}), 404

        # Check if password has been set
        if not account.password_encrypted:
            return jsonify({
                'success': True,
                'logged_in': False,
                'message': '该账号尚未设置密码，用户首次登录时将自动设置'
            })

        # Decrypt password and check login
        password = decrypt_password(account.password_encrypted)
        acc = Account(account.username, password)

        # Set cookies if available
        if account.cookies:
            # Deserialize cookies from JSON
            stored_cookies = json.loads(account.cookies) if isinstance(account.cookies, str) else account.cookies
            save_cookies(stored_cookies)

        chaoxing = Chaoxing(account=acc, tiku=None)
        result = chaoxing.login(login_with_cookies=bool(account.cookies))

        if result['status']:
            # Update cookies for next login
            new_cookies = use_cookies()
            # Serialize cookies to JSON for storage
            account.cookies = json.dumps(new_cookies)

            return jsonify({
                'success': True,
                'logged_in': True,
                'message': result['msg']
            })
        else:
            return jsonify({
                'success': True,
                'logged_in': False,
                'message': result.get('msg', '登录失败')
            })
