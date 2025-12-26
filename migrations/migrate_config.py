# -*- coding: utf-8 -*-
"""
Migration Script - Migrate existing config.ini to database
"""
import sys
import configparser
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from web.db import get_db_session, init_db
from web.models import User, UserConfig, ChaoxingAccount
from web.services.auth_service import AuthService
from cryptography.fernet import Fernet
import base64


# AES encryption
# Fernet key: 44 bytes base64 (from 32 raw bytes)
import os
ENCRYPTION_KEY = os.environ.get('ENCRYPTION_KEY', b'UDsOqVWBKx9GnrV87k8hPWJrTrc_YTnHDkxxAchpY5c=')
cipher = Fernet(ENCRYPTION_KEY)


def encrypt_password(password: str) -> str:
    """Encrypt password using AES"""
    return cipher.encrypt(password.encode('utf-8')).decode('utf-8')


def migrate_config_to_db(username: str):
    """Migrate existing config.ini to database for a user"""
    config_file = PROJECT_ROOT / 'config.ini'

    if not config_file.exists():
        print("No config.ini file found. Nothing to migrate.")
        return

    config = configparser.ConfigParser()
    config.read(config_file, encoding='utf8')

    db = get_db_session()

    # Get or create user
    user = db.query(User).filter_by(username=username).first()
    if not user:
        print(f"User '{username}' not found. Please register first.")
        return

    # Build config dict
    user_config = UserConfig(user_id=user.id)
    cfg = {
        'speed': 1.0,
        'jobs': 4,
        'notopen_action': 'retry',
        'tiku': {},
        'notification': {}
    }

    # Load common section
    if config.has_section('common'):
        common = config['common']
        if 'speed' in common:
            cfg['speed'] = float(common['speed'])
        if 'jobs' in common:
            cfg['jobs'] = int(common['jobs'])
        if 'notopen_action' in common:
            cfg['notopen_action'] = common['notopen_action']

    # Load tiku section
    if config.has_section('tiku'):
        tiku = config['tiku']
        cfg['tiku'] = {
            'provider': tiku.get('provider'),
            'submit': tiku.get('submit', 'false').lower() == 'true',
            'cover_rate': float(tiku.get('cover_rate', '0.9')),
            'delay': float(tiku.get('delay', '1.0')),
            'tokens': tiku.get('tokens', ''),
            'url': tiku.get('url', ''),
            'endpoint': tiku.get('endpoint', ''),
            'key': tiku.get('key', ''),
            'model': tiku.get('model', ''),
            'min_interval_seconds': float(tiku.get('min_interval_seconds', '3')),
            'siliconflow_key': tiku.get('siliconflow_key', ''),
            'siliconflow_model': tiku.get('siliconflow_model', ''),
            'siliconflow_endpoint': tiku.get('siliconflow_endpoint', ''),
            'likeapi_search': tiku.get('likeapi_search', 'false').lower() == 'true',
            'likeapi_vision': tiku.get('likeapi_vision', 'true').lower() == 'true',
            'likeapi_model': tiku.get('likeapi_model', ''),
            'likeapi_retry': tiku.get('likeapi_retry', 'true').lower() == 'true',
            'likeapi_retry_times': int(tiku.get('likeapi_retry_times', '3'))
        }

    # Load notification section
    if config.has_section('notification'):
        notification = config['notification']
        cfg['notification'] = {
            'provider': notification.get('provider'),
            'url': notification.get('url', ''),
            'tg_chat_id': notification.get('tg_chat_id', '')
        }

    # Check if user config already exists
    existing_config = db.query(UserConfig).filter_by(user_id=user.id).first()
    if existing_config:
        print(f"User '{username}' already has config in database. Skipping config migration.")
        return

    # Save config
    user_config.config = cfg
    db.add(user_config)

    # Try to migrate Chaoxing account if exists
    if config.has_section('account'):
        account_section = config['account']
        username_chaoxing = account_section.get('username')
        password_chaoxing = account_section.get('password')

        if username_chaoxing and password_chaoxing:
            # Check if account already exists
            existing_account = db.query(ChaoxingAccount).filter_by(
                user_id=user.id,
                username=username_chaoxing
            ).first()

            if not existing_account:
                chaoxing_account = ChaoxingAccount(
                    user_id=user.id,
                    account_name=username_chaoxing,
                    username=username_chaoxing,
                    password_encrypted=encrypt_password(password_chaoxing),
                    is_active=True
                )
                db.add(chaoxing_account)
                print(f"Chaoxing account '{username_chaoxing}' migrated.")
            else:
                print(f"Chaoxing account already exists. Skipping account migration.")

    db.commit()
    print(f"Config migrated to database for user '{username}'.")


def main():
    """Main migration function"""
    print("Config Migration Script")
    print("=" * 50)

    # Initialize database
    print("Initializing database...")
    init_db()
    print("Database initialized.")

    # Get username
    username = input("Enter username to migrate config for: ").strip()

    if not username:
        print("Username cannot be empty.")
        return

    migrate_config_to_db(username)
    print("\nMigration complete!")


if __name__ == '__main__':
    main()
