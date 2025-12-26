# -*- coding: utf-8 -*-
"""
WebSocket Handlers - Real-time progress updates with user isolation
"""
from flask import request, session
from flask_socketio import emit, join_room, leave_room, disconnect, rooms
from api.logger import logger

from web.services.auth_service import AuthService
from web.db import get_db
from web.models import User, ChaoxingAccount


# Global socketio reference - will be set when events are registered
_socketio = None


def register_socket_events(socketio):
    """Register Socket.IO event handlers"""
    global _socketio
    _socketio = socketio

    @socketio.on('connect')
    def handle_connect():
        """Handle client connection"""
        logger.info(f"Client connected: {request.sid}")

        # Get token from query params
        token = request.args.get('token')

        if token:
            # Validate token and get user info
            payload = AuthService.decode_token(token)
            if payload:
                # Check if admin or account token
                sub = payload['sub']
                is_admin = sub.startswith('admin_')

                with get_db() as db:
                    if is_admin:
                        user_id = int(sub.split('_')[1])
                        user = db.query(User).filter_by(id=user_id).first()
                        if user:
                            room = f'user_{user.id}'
                            join_room(room)
                            logger.info(f"Admin {user.username} joined room: {room}")
                            emit('connected', {
                                'message': 'Connected to Chaoxing Web UI',
                                'user_id': user.id,
                                'role': 'admin'
                            })
                            return
                    else:
                        # Chaoxing account
                        account = db.query(ChaoxingAccount).filter_by(id=sub).first()
                        if account:
                            room = f'user_{account.id}'
                            join_room(room)
                            logger.info(f"Chaoxing user {account.username} joined room: {room}")
                            emit('connected', {
                                'message': 'Connected to Chaoxing Web UI',
                                'user_id': account.id,
                                'role': 'chaoxing'
                            })
                            return

                # Token invalid
                emit('error', {'message': 'Invalid token'})
                disconnect()
            else:
                emit('error', {'message': 'Invalid token'})
                disconnect()
        else:
            # Allow connection for backwards compatibility (single-user mode)
            emit('connected', {'message': 'Connected to Chaoxing Web UI (unauthenticated)'})

    @socketio.on('disconnect')
    def handle_disconnect():
        """Handle client disconnection"""
        logger.info(f"Client disconnected: {request.sid}")

    @socketio.on('subscribe_progress')
    def handle_subscribe():
        """Subscribe to progress updates (legacy, auto-subscribe on connect)"""
        token = request.args.get('token')
        if token:
            payload = AuthService.decode_token(token)
            if payload:
                logger.info(f"User subscribed to progress: {request.sid}")
            else:
                logger.warning(f"Unauthenticated subscribe attempt: {request.sid}")
        else:
            logger.info(f"Client subscribed to progress: {request.sid}")

    @socketio.on('unsubscribe_progress')
    def handle_unsubscribe():
        """Unsubscribe from progress updates"""
        logger.info(f"Client unsubscribed from progress: {request.sid}")


def emit_progress_event(event_type: str, data: dict):
    """Emit progress event to all connected clients (legacy, broadcast)"""
    global _socketio
    if _socketio:
        try:
            _socketio.emit('progress', {
                'type': event_type,
                'data': data,
                'timestamp': __import__('time').time()
            })
        except Exception as e:
            logger.error(f"Error emitting progress: {e}")


def emit_to_user(user_id: int, event_type: str, data: dict):
    """Emit progress event to specific user"""
    global _socketio
    if _socketio:
        try:
            room = f'user_{user_id}'
            _socketio.emit('progress', {
                'type': event_type,
                'data': data,
                'timestamp': __import__('time').time()
            }, room=room)
        except Exception as e:
            logger.error(f"Error emitting to user {user_id}: {e}")


def emit_to_all(event_type: str, data: dict):
    """Emit event to all connected clients"""
    emit_progress_event(event_type, data)
