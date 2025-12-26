# -*- coding: utf-8 -*-
"""
Configuration Routes - Manage account-specific settings
"""
import configparser
import os
from pathlib import Path
from flask import request, jsonify, g
from web.routes import config_bp

from api.answer import Tiku
from api.notification import Notification
from api.logger import logger
from web.services.auth_service import require_auth, optional_auth, require_admin
from web.db import get_db
from web.models import UserConfig

# Config file path (for backwards compatibility and default config)
CONFIG_FILE = Path(__file__).parent.parent / 'config.ini'

# Available tiku providers
TIKU_PROVIDERS = {
    'TikuYanxi': {
        'name': '言溪题库',
        'description': 'https://tk.enncy.cn/',
        'config_fields': ['tokens', 'delay', 'cover_rate', 'submit']
    },
    'TikuLike': {
        'name': 'LIKE知识库',
        'description': 'https://www.datam.site/',
        'config_fields': ['tokens', 'delay', 'cover_rate', 'submit',
                          'likeapi_search', 'likeapi_vision', 'likeapi_model',
                          'likeapi_retry', 'likeapi_retry_times']
    },
    'TikuAdapter': {
        'name': 'TikuAdapter',
        'description': 'https://github.com/DokiDoki1103/tikuAdapter',
        'config_fields': ['url', 'delay', 'cover_rate', 'submit']
    },
    'AI': {
        'name': 'AI大模型',
        'description': 'OpenAI兼容API',
        'config_fields': ['endpoint', 'key', 'model', 'min_interval_seconds', 'delay', 'cover_rate', 'submit']
    },
    'SiliconFlow': {
        'name': '硅基流动AI',
        'description': 'https://siliconflow.cn/',
        'config_fields': ['siliconflow_key', 'siliconflow_model', 'siliconflow_endpoint', 'delay', 'cover_rate', 'submit']
    }
}

# Available notification providers
NOTIFICATION_PROVIDERS = {
    'ServerChan': {
        'name': 'Server酱',
        'description': 'https://sct.ftqq.com/',
        'config_fields': ['url']
    },
    'Qmsg': {
        'name': 'Qmsg酱',
        'description': 'https://qmsg.zendee.cn/',
        'config_fields': ['url']
    },
    'Bark': {
        'name': 'Bark',
        'description': 'https://bark.day.app/',
        'config_fields': ['url']
    },
    'Telegram': {
        'name': 'Telegram',
        'description': 'https://api.telegram.org/',
        'config_fields': ['url', 'tg_chat_id']
    }
}


def _get_default_config():
    """Get default configuration"""
    return {
        'speed': 1.0,
        'jobs': 4,
        'notopen_action': 'retry',
        'tiku': {
            'provider': None,
            'submit': False,
            'cover_rate': 0.9,
            'delay': 1.0,
            # Add empty defaults for all possible fields
            'tokens': '',
            'url': '',
            'endpoint': '',
            'key': '',
            'model': '',
            'min_interval_seconds': 3,
            'siliconflow_key': '',
            'siliconflow_model': '',
            'siliconflow_endpoint': '',
            'likeapi_search': False,
            'likeapi_vision': True,
            'likeapi_model': '',
            'likeapi_retry': True,
            'likeapi_retry_times': 3
        },
        'notification': {
            'provider': None,
            'url': '',
            'tg_chat_id': ''
        }
    }


def _load_config_from_file():
    """Load configuration from config.ini file (for backwards compatibility)"""
    if not CONFIG_FILE.exists():
        return None

    config = configparser.ConfigParser()
    config.read(CONFIG_FILE, encoding='utf8')

    result = _get_default_config()

    # Load common section
    if config.has_section('common'):
        common = config['common']
        if 'speed' in common:
            result['speed'] = float(common['speed'])
        if 'jobs' in common:
            result['jobs'] = int(common['jobs'])
        if 'notopen_action' in common:
            result['notopen_action'] = common['notopen_action']

    # Load tiku section
    if config.has_section('tiku'):
        tiku = config['tiku']
        result['tiku'] = {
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
        result['notification'] = {
            'provider': notification.get('provider'),
            'url': notification.get('url', ''),
            'tg_chat_id': notification.get('tg_chat_id', '')
        }

    return result


@config_bp.route('', methods=['GET'])
@require_auth
def get_config():
    """Get current configuration (use default file config)"""
    # Try to load from file for backwards compatibility
    saved_config = _load_config_from_file()

    if saved_config:
        return jsonify({
            'success': True,
            'config': saved_config,
            'source': 'file'
        })

    # Return default config
    default_config = _get_default_config()
    return jsonify({
        'success': True,
        'config': default_config,
        'source': 'default'
    })


@config_bp.route('', methods=['PUT', 'POST'])
@require_admin
def update_config():
    """Update and save global configuration (admin only)"""
    try:
        data = request.get_json()

        # Write to config.ini file
        config = configparser.ConfigParser()
        config.read(CONFIG_FILE, encoding='utf8')

        # Update common section
        if not config.has_section('common'):
            config.add_section('common')
        config.set('common', 'speed', str(data.get('speed', 1.0)))
        config.set('common', 'jobs', str(data.get('jobs', 4)))
        config.set('common', 'notopen_action', data.get('notopen_action', 'retry'))

        # Update tiku section
        tiku = data.get('tiku', {})
        if not config.has_section('tiku'):
            config.add_section('tiku')
        config.set('tiku', 'provider', tiku.get('provider') or '')
        config.set('tiku', 'submit', str(tiku.get('submit', False)).lower())
        config.set('tiku', 'cover_rate', str(tiku.get('cover_rate', 0.9)))
        config.set('tiku', 'delay', str(tiku.get('delay', 1.0)))
        config.set('tiku', 'tokens', tiku.get('tokens', ''))
        config.set('tiku', 'url', tiku.get('url', ''))
        config.set('tiku', 'endpoint', tiku.get('endpoint', ''))
        config.set('tiku', 'key', tiku.get('key', ''))
        config.set('tiku', 'model', tiku.get('model', ''))
        config.set('tiku', 'min_interval_seconds', str(tiku.get('min_interval_seconds', 3)))
        config.set('tiku', 'siliconflow_key', tiku.get('siliconflow_key', ''))
        config.set('tiku', 'siliconflow_model', tiku.get('siliconflow_model', ''))
        config.set('tiku', 'siliconflow_endpoint', tiku.get('siliconflow_endpoint', ''))
        config.set('tiku', 'likeapi_search', str(tiku.get('likeapi_search', False)).lower())
        config.set('tiku', 'likeapi_vision', str(tiku.get('likeapi_vision', True)).lower())
        config.set('tiku', 'likeapi_model', tiku.get('likeapi_model', ''))
        config.set('tiku', 'likeapi_retry', str(tiku.get('likeapi_retry', True)).lower())
        config.set('tiku', 'likeapi_retry_times', str(tiku.get('likeapi_retry_times', 3)))

        # Update notification section
        notification = data.get('notification', {})
        if not config.has_section('notification'):
            config.add_section('notification')
        config.set('notification', 'provider', notification.get('provider') or '')
        config.set('notification', 'url', notification.get('url', ''))
        config.set('notification', 'tg_chat_id', notification.get('tg_chat_id', ''))

        # Write to file
        with open(CONFIG_FILE, 'w', encoding='utf8') as f:
            config.write(f)

        return jsonify({
            'success': True,
            'message': '配置已保存'
        })
    except Exception as e:
        logger.error(f"Error saving config: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return jsonify({
            'error': f'保存配置失败: {str(e)}'
        }), 500


@config_bp.route('/tiku/providers', methods=['GET'])
@optional_auth
def get_tiku_providers():
    """Get available tiku providers"""
    return jsonify({
        'success': True,
        'providers': TIKU_PROVIDERS
    })


@config_bp.route('/notification/providers', methods=['GET'])
@optional_auth
def get_notification_providers():
    """Get available notification providers"""
    return jsonify({
        'success': True,
        'providers': NOTIFICATION_PROVIDERS
    })
