# -*- coding: utf-8 -*-
"""
Chaoxing Web Application Entry Point
This file is kept for backward compatibility.
For running the web UI, use: python run_web.py
"""

# Legacy Flask/Celery setup - kept for compatibility
from celery import Celery, Task
from flask import Flask


def celery_init_app(app: Flask) -> Celery:
    """Initialize Celery with Flask app (for future use)"""
    class FlaskTask(Task):
        def __call__(self, *args: object, **kwargs: object) -> object:
            with app.app_context():
                return self.run(*args, **kwargs)

    celery_app = Celery(app.name, task_cls=FlaskTask)
    celery_app.config_from_object(app.config.get("CELERY", {}))
    celery_app.set_default()
    app.extensions["celery"] = celery_app
    return celery_app


if __name__ == "__main__":
    # Redirect to run_web.py
    import subprocess
    import sys

    print("Starting Chaoxing Web UI...")
    subprocess.run([sys.executable, "run_web.py"])
