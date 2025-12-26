# -*- coding: utf-8 -*-
"""
Task Model - Task execution records
"""
import json
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship

from web.db import Base


class Task(Base):
    """Task execution record"""
    __tablename__ = 'tasks'

    id = Column(Integer, primary_key=True)
    account_id = Column(Integer, ForeignKey('chaoxing_accounts.id', ondelete='CASCADE'), nullable=False)
    task_id = Column(String(50), unique=True, nullable=False, index=True)  # UUID
    state = Column(String(20), nullable=False)  # idle, running, paused, stopped, completed, error
    course_ids = Column(Text, nullable=False)  # JSON array
    config_json = Column(Text, nullable=False)  # Task configuration
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    error_message = Column(Text)

    # Relationships
    account = relationship('ChaoxingAccount', back_populates='tasks')

    @property
    def course_list(self):
        """Get course IDs as list"""
        return json.loads(self.course_ids) if self.course_ids else []

    @course_list.setter
    def course_list(self, value):
        """Set course IDs from list"""
        self.course_ids = json.dumps(value)

    @property
    def config(self):
        """Get configuration as dictionary"""
        return json.loads(self.config_json) if self.config_json else {}

    @config.setter
    def config(self, value):
        """Set configuration from dictionary"""
        self.config_json = json.dumps(value, ensure_ascii=False)

    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'account_id': self.account_id,
            'task_id': self.task_id,
            'state': self.state,
            'course_ids': self.course_list,
            'config': self.config,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'error_message': self.error_message,
        }

    def __repr__(self):
        return f'<Task {self.task_id} ({self.state})>'
