# -*- coding: utf-8 -*-
"""
Database initialization and session management
Supports SQLite and MySQL
"""
import os
from contextlib import contextmanager
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
from sqlalchemy.ext.declarative import declarative_base

# Database path (for SQLite)
PROJECT_ROOT = Path(__file__).parent.parent
DB_DIR = PROJECT_ROOT / 'data'
DB_PATH = DB_DIR / 'chaoxing.db'

# Ensure data directory exists
DB_DIR.mkdir(exist_ok=True)

# MySQL configuration from environment variables
MYSQL_HOST = os.environ.get('MYSQL_HOST', 'localhost')
MYSQL_PORT = os.environ.get('MYSQL_PORT', '3306')
MYSQL_USER = os.environ.get('MYSQL_USER', 'root')
MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', '')
MYSQL_DATABASE = os.environ.get('MYSQL_DATABASE', 'chaoxing')

# Database URL priority:
# 1. DATABASE_URL environment variable (full URL)
# 2. MySQL if MYSQL_HOST is set
# 3. SQLite (default)
if os.environ.get('DATABASE_URL'):
    DATABASE_URL = os.environ['DATABASE_URL']
elif os.environ.get('MYSQL_HOST') or os.environ.get('MYSQL_USER'):
    # Use MySQL
    DATABASE_URL = f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}?charset=utf8mb4"
else:
    # Use SQLite (default)
    DATABASE_URL = f'sqlite:///{DB_PATH.as_posix()}'

# Create engine with connection pooling
engine_kwargs = {
    'echo': False,  # Set to True for SQL query logging
    'pool_pre_ping': True,  # Verify connections before using
    'pool_recycle': 3600,  # Recycle connections after 1 hour
}

if 'sqlite' in DATABASE_URL:
    engine_kwargs['connect_args'] = {'check_same_thread': False}
elif 'mysql' in DATABASE_URL:
    engine_kwargs['connect_args'] = {'charset': 'utf8mb4'}
    engine_kwargs['pool_size'] = 10
    engine_kwargs['max_overflow'] = 20
    engine_kwargs['pool_recycle'] = 3600

engine = create_engine(DATABASE_URL, **engine_kwargs)

# Create session factory
SessionLocal = scoped_session(sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
))

# Create base class for models
Base = declarative_base()


def init_db():
    """Initialize database, create all tables"""
    from web.models import User, ChaoxingAccount, UserConfig, Task, LearningRecord

    Base.metadata.create_all(bind=engine)

    if 'mysql' in DATABASE_URL:
        print(f"Database initialized: MySQL at {MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}")
    else:
        print(f"Database initialized at: {DB_PATH}")


@contextmanager
def get_db():
    """
    Context manager for database sessions.
    Automatically closes the session and returns it to the pool.
    """
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
        SessionLocal.remove()


def get_db_session():
    """
    Get database session (raw, must be manually closed).
    Prefer using get_db() as a context manager.
    """
    return SessionLocal()


def close_db():
    """Remove the scoped session (for cleanup)"""
    SessionLocal.remove()
