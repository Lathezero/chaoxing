# -*- coding: utf-8 -*-
"""
Chaoxing Web UI - Flask Application Factory
"""
import os
from pathlib import Path
from flask import Flask, send_from_directory, render_template
from flask_cors import CORS
from flask_socketio import SocketIO

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv not installed, continue without it


def create_app(config=None):
    """Create and configure Flask application"""
    # Determine if we're in production mode (frontend is built)
    frontend_dist = Path(__file__).parent.parent / 'frontend' / 'dist'
    has_built_frontend = frontend_dist.exists() and any(frontend_dist.iterdir())

    if has_built_frontend:
        # Production mode: serve built frontend
        app = Flask(__name__,
                    static_folder=str(frontend_dist),
                    static_url_path='')
    else:
        # Development mode: no static folder (frontend runs on Vite dev server)
        app = Flask(__name__)

    # Default configuration
    app.config.update({
        'SECRET_KEY': 'chaoxing-web-secret-key',
        'SESSION_COOKIE_HTTPONLY': True,
        'SESSION_COOKIE_SAMESITE': 'Lax',
    })

    # Apply custom config if provided
    if config:
        app.config.update(config)

    # Enable CORS for development
    CORS(app, resources={
        r"/api/*": {"origins": "*"},
        r"/socket.io/*": {"origins": "*", "cors_allowed_origins": "*"}
    })

    # Initialize SocketIO
    socketio = SocketIO(
        app,
        cors_allowed_origins="*",
        async_mode='threading',
        logger=False,
        engineio_logger=False,
        path='/socket.io'
    )

    # Register blueprints
    from web.routes import auth_bp, accounts_bp, courses_bp, tasks_bp, config_bp, admin_bp

    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(accounts_bp, url_prefix='/api/accounts')
    app.register_blueprint(courses_bp, url_prefix='/api/courses')
    app.register_blueprint(tasks_bp, url_prefix='/api/tasks')
    app.register_blueprint(config_bp, url_prefix='/api/config')
    app.register_blueprint(admin_bp, url_prefix='/api/admin')

    # Initialize database
    from web.db import init_db
    try:
        init_db()
    except Exception as e:
        print(f"Database initialization note: {e}")

    # Serve frontend
    if has_built_frontend:
        # Production mode: serve built files
        @app.route('/')
        def index():
            return send_from_directory(app.static_folder, 'index.html')

        # SPA fallback - serve index.html for all non-API routes
        @app.route('/<path:path>')
        def catch_all(path):
            # Only serve index.html for non-file requests (no extension)
            if '.' not in path.split('/')[-1]:
                return send_from_directory(app.static_folder, 'index.html')
            # Try to serve the file if it exists
            try:
                return send_from_directory(app.static_folder, path)
            except:
                return send_from_directory(app.static_folder, 'index.html')
    else:
        # Development mode - show message
        @app.route('/')
        def index():
            return '''
            <!DOCTYPE html>
            <html>
            <head>
                <title>Chaoxing Web UI</title>
                <style>
                    body { font-family: Arial, sans-serif; max-width: 600px; margin: 50px auto; padding: 20px; }
                    h1 { color: #4F46E5; }
                    .info { background: #F3F4F6; padding: 15px; border-radius: 8px; margin: 10px 0; }
                    code { background: #E5E7EB; padding: 2px 6px; border-radius: 4px; }
                </style>
            </head>
            <body>
                <h1>Chaoxing Web UI</h1>
                <div class="info">
                    <h3>Development Mode</h3>
                    <p>Frontend development server should be running separately.</p>
                    <p>To start the frontend:</p>
                    <code>cd frontend && npm install && npm run dev</code>
                    <p>Then open <a href="http://localhost:5173">http://localhost:5173</a></p>
                </div>
                <div class="info">
                    <h3>Production Mode</h3>
                    <p>To build the frontend for production:</p>
                    <code>cd frontend && npm run build</code>
                    <p>Then refresh this page.</p>
                </div>
                <div class="info">
                    <h3>API Status</h3>
                    <p>Backend API is running on port 5000</p>
                    <p><a href="/api/config/tiku/providers">View Tiku Providers</a></p>
                </div>
            </body>
            </html>
            '''

    # Import and register WebSocket handlers
    from web.websocket import register_socket_events
    register_socket_events(socketio)

    return app, socketio
