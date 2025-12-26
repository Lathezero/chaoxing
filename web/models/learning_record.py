# -*- coding: utf-8 -*-
"""
Learning Record Model - Learning progress records
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from web.db import Base


class LearningRecord(Base):
    """Learning progress record"""
    __tablename__ = 'learning_records'

    id = Column(Integer, primary_key=True)
    account_id = Column(Integer, ForeignKey('chaoxing_accounts.id', ondelete='CASCADE'), nullable=False)
    task_id = Column(String(50), ForeignKey('tasks.task_id', ondelete='SET NULL'))
    course_id = Column(String(50))
    course_name = Column(String(255))
    chapter_index = Column(Integer)
    chapter_title = Column(String(255))
    status = Column(String(20))  # SUCCESS, ERROR, NOT_OPEN, PENDING
    completed_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    account = relationship('ChaoxingAccount', back_populates='learning_records')

    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'account_id': self.account_id,
            'task_id': self.task_id,
            'course_id': self.course_id,
            'course_name': self.course_name,
            'chapter_index': self.chapter_index,
            'chapter_title': self.chapter_title,
            'status': self.status,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
        }

    def __repr__(self):
        return f'<LearningRecord {self.course_name} - {self.chapter_title}>'
