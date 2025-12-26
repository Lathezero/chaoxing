# -*- coding: utf-8 -*-
"""
Authentication Service - JWT token generation and validation
Users log in directly with Chaoxing credentials
"""
import os
import json
from datetime import datetime, timedelta
from functools import wraps
from typing import Optional, Dict, Any

import bcrypt
import jwt
from flask import g, request, jsonify

from web.db import get_db
from web.models import User, ChaoxingAccount
from api.base import Chaoxing, Account
from api.cookies import save_cookies, use_cookies, load_cookies_to_session
from api.logger import logger

# JWT configuration
JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'your-secret-key-change-in-production')
JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=15)
JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=7)

# AES decryption for Chaoxing passwords
from cryptography.fernet import Fernet
ENCRYPTION_KEY = os.environ.get('ENCRYPTION_KEY', b'UDsOqVWBKx9GnrV87k8hPWJrTrc_YTnHDkxxAchpY5c=')
cipher = Fernet(ENCRYPTION_KEY)


def decrypt_password(encrypted: str) -> str:
    """Decrypt password using AES"""
    return cipher.decrypt(encrypted.encode('utf-8')).decode('utf-8')


class AuthService:
    """Service for authentication operations"""

    @staticmethod
    def hash_password(password: str) -> str:
        """Hash password using bcrypt (for admin users)"""
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

    @staticmethod
    def verify_password(password: str, password_hash: str) -> bool:
        """Verify password against hash (for admin users)"""
        return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))

    @staticmethod
    def generate_access_token(account: ChaoxingAccount) -> str:
        """Generate JWT access token for Chaoxing account"""
        payload = {
            'sub': str(account.id),
            'username': account.username,
            'type': 'access',
            'exp': datetime.utcnow() + JWT_ACCESS_TOKEN_EXPIRES,
            'iat': datetime.utcnow(),
        }
        return jwt.encode(payload, JWT_SECRET_KEY, algorithm='HS256')

    @staticmethod
    def generate_admin_token(user: User) -> str:
        """Generate JWT access token for admin user"""
        payload = {
            'sub': f"admin_{user.id}",
            'username': user.username,
            'role': 'admin',
            'type': 'access',
            'exp': datetime.utcnow() + JWT_ACCESS_TOKEN_EXPIRES,
            'iat': datetime.utcnow(),
        }
        return jwt.encode(payload, JWT_SECRET_KEY, algorithm='HS256')

    @staticmethod
    def generate_refresh_token(account_id: int, is_admin: bool = False) -> str:
        """Generate JWT refresh token"""
        sub = f"admin_{account_id}" if is_admin else str(account_id)
        payload = {
            'sub': sub,
            'type': 'refresh',
            'exp': datetime.utcnow() + JWT_REFRESH_TOKEN_EXPIRES,
            'iat': datetime.utcnow(),
        }
        return jwt.encode(payload, JWT_SECRET_KEY, algorithm='HS256')

    @staticmethod
    def decode_token(token: str) -> Optional[Dict[str, Any]]:
        """Decode and validate JWT token"""
        try:
            payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=['HS256'])
            return payload
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None

    @staticmethod
    def login_with_chaoxing(username: str, password: str) -> tuple[bool, dict | str]:
        """Login with Chaoxing credentials"""
        import requests

        with get_db() as db:
            # Find the Chaoxing account in database
            account = db.query(ChaoxingAccount).filter_by(username=username).first()

            if not account:
                return False, "账号不存在，请联系管理员添加"

            # Check if this is first-time login (no password saved yet)
            is_first_login = not account.password_encrypted

            # Try to login with Chaoxing API using provided password
            try:
                acc = Account(username, password)

                # Create a dedicated session for this account (multi-user support)
                account_session = requests.Session()
                from api.config import GlobalConst as gc
                account_session.headers.update(gc.HEADERS)
                acc.set_session(account_session)

                chaoxing = Chaoxing(account=acc, tiku=None)

                # Try with stored cookies first (if not first login)
                if not is_first_login and account.cookies:
                    # Deserialize cookies from JSON
                    stored_cookies = json.loads(account.cookies) if isinstance(account.cookies, str) else account.cookies
                    # Load cookies into account's session
                    load_cookies_to_session(account_session, stored_cookies)
                    result = chaoxing.login(login_with_cookies=True)
                    if result['status']:
                        # Cookies work, update them
                        new_cookies = dict(account_session.cookies)
                        # Serialize cookies to JSON for storage
                        account.cookies = json.dumps(new_cookies)
                        # Generate tokens
                        access_token = AuthService.generate_access_token(account)
                        refresh_token = AuthService.generate_refresh_token(account.id)
                        return True, {
                            'access_token': access_token,
                            'refresh_token': refresh_token,
                            'account': account.to_dict(include_sensitive=False)
                        }

                # Cookies didn't work, don't exist, or first login - try with password
                result = chaoxing.login(login_with_cookies=False)

                if result['status']:
                    # Login successful!
                    # The login process updates the global SessionManager with cookies
                    # Copy these cookies to the account's session for multi-user isolation
                    from api.base import SessionManager
                    global_cookies = SessionManager.get_instance()._session.cookies
                    for name, value in global_cookies.items():
                        account_session.cookies.set(name, value)

                    # Save cookies from account session for next time
                    new_cookies = dict(account_session.cookies)
                    # Serialize cookies to JSON for storage
                    account.cookies = json.dumps(new_cookies)

                    # Save password (first login or password update)
                    account.password_encrypted = cipher.encrypt(password.encode('utf-8')).decode('utf-8')

                    # Generate tokens
                    access_token = AuthService.generate_access_token(account)
                    refresh_token = AuthService.generate_refresh_token(account.id)

                    return True, {
                        'access_token': access_token,
                        'refresh_token': refresh_token,
                        'account': account.to_dict(include_sensitive=False)
                    }
                else:
                    return False, result.get('msg', '登录超星失败，请检查账号密码')

            except Exception as e:
                logger.error(f"Chaoxing login error: {e}")
                import traceback
                logger.error(traceback.format_exc())
                return False, f"登录出错: {str(e)}"

    @staticmethod
    def login_admin(username: str, password: str) -> tuple[bool, dict | str]:
        """Login admin user"""
        with get_db() as db:
            user = db.query(User).filter_by(username=username).first()
            if not user:
                return False, "管理员账号不存在"

            if user.role != 'admin':
                return False, "该账号不是管理员"

            if not AuthService.verify_password(password, user.password_hash):
                return False, "密码错误"

            # Generate tokens
            access_token = AuthService.generate_admin_token(user)
            refresh_token = AuthService.generate_refresh_token(user.id, is_admin=True)

            return True, {
                'access_token': access_token,
                'refresh_token': refresh_token,
                'user': user.to_dict()
            }


# Decorators for route protection
def require_auth(f):
    """Decorator to require authentication"""
    @wraps(f)
    def decorated(*args, **kwargs):
        # Get token from Authorization header
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Missing authorization header'}), 401

        token = auth_header.replace('Bearer ', '')
        payload = AuthService.decode_token(token)
        if not payload:
            return jsonify({'error': 'Invalid or expired token'}), 401

        # Check if admin token or account token
        sub = payload['sub']
        is_admin = sub.startswith('admin_')

        with get_db() as db:
            if is_admin:
                # Admin user
                user_id = int(sub.split('_')[1])
                user = db.query(User).filter_by(id=user_id).first()
                if not user:
                    return jsonify({'error': 'Admin not found'}), 401
                g.user_id = user.id
                g.user = user.to_dict()  # Store dict representation
                g.is_admin = True
                g.account_id = None
                g.username = user.username  # Store username directly
            else:
                # Chaoxing account
                account = db.query(ChaoxingAccount).filter_by(id=sub).first()
                if not account:
                    return jsonify({'error': 'Account not found'}), 401
                g.user_id = account.id
                g.account = account.to_dict(include_sensitive=False)  # Store dict representation
                g.is_admin = False
                g.account_id = account.id
                g.username = account.account_name  # Store display name

        return f(*args, **kwargs)
    return decorated


def require_admin(f):
    """Decorator to require admin role"""
    @wraps(f)
    def decorated(*args, **kwargs):
        # First check auth
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Missing authorization header'}), 401

        token = auth_header.replace('Bearer ', '')
        payload = AuthService.decode_token(token)
        if not payload:
            return jsonify({'error': 'Invalid or expired token'}), 401

        # Check if admin token
        sub = payload['sub']
        if not sub.startswith('admin_'):
            return jsonify({'error': 'Forbidden: Admin role required'}), 403

        # Get admin user
        with get_db() as db:
            user_id = int(sub.split('_')[1])
            user = db.query(User).filter_by(id=user_id).first()
            if not user or user.role != 'admin':
                return jsonify({'error': 'Forbidden: Admin role required'}), 403

            g.user_id = user.id
            g.user = user.to_dict()  # Store dict representation
            g.is_admin = True
            g.username = user.username  # Store username directly for later use

        return f(*args, **kwargs)
    return decorated


def optional_auth(f):
    """Decorator for optional authentication - sets g.user if token provided"""
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get('Authorization', '')
        if auth_header.startswith('Bearer '):
            token = auth_header.replace('Bearer ', '')
            payload = AuthService.decode_token(token)
            if payload:
                sub = payload['sub']
                is_admin = sub.startswith('admin_')

                with get_db() as db:
                    if is_admin:
                        user_id = int(sub.split('_')[1])
                        user = db.query(User).filter_by(id=user_id).first()
                        if user:
                            g.user_id = user.id
                            g.user = user
                            g.is_admin = True
                    else:
                        account = db.query(ChaoxingAccount).filter_by(id=sub).first()
                        if account:
                            g.user_id = account.id
                            g.account = account
                            g.is_admin = False
                            g.account_id = account.id
        return f(*args, **kwargs)
    return decorated


def require_chaoxing_auth(f):
    """Decorator to require Chaoxing account authentication (excludes admin users)"""
    @wraps(f)
    def decorated(*args, **kwargs):
        # Get token from Authorization header
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Missing authorization header'}), 401

        token = auth_header.replace('Bearer ', '')
        payload = AuthService.decode_token(token)
        if not payload:
            return jsonify({'error': 'Invalid or expired token'}), 401

        # Check if this is an admin token - block admin users
        sub = payload['sub']
        if sub.startswith('admin_'):
            return jsonify({'error': 'Admin users cannot access this endpoint'}), 403

        # Verify Chaoxing account exists
        with get_db() as db:
            account = db.query(ChaoxingAccount).filter_by(id=sub).first()
            if not account:
                return jsonify({'error': 'Account not found'}), 401
            g.user_id = account.id
            g.account = account.to_dict(include_sensitive=False)
            g.is_admin = False
            g.account_id = account.id
            g.username = account.account_name

        return f(*args, **kwargs)
    return decorated
