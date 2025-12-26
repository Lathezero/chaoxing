# -*- coding: utf-8 -*-
"""
Web UI Routes - Package exports
"""
from flask import Blueprint

# Create blueprints
auth_bp = Blueprint('auth', __name__)
accounts_bp = Blueprint('accounts', __name__)  # Chaoxing account management (admin only)
courses_bp = Blueprint('courses', __name__)
tasks_bp = Blueprint('tasks', __name__)
config_bp = Blueprint('config', __name__)
admin_bp = Blueprint('admin', __name__)  # Admin dashboard

# Import routes to register them with blueprints
from web.routes import auth, accounts, courses, tasks, config, admin
