# -*- coding: utf-8 -*-
"""
Chaoxing Account Model - Simplified without user association
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text
from sqlalchemy.orm import relationship

from web.db import Base


class ChaoxingAccount(Base):
    """Chaoxing account - users log in directly with these"""
    __tablename__ = 'chaoxing_accounts'

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, default=0)  # Kept for compatibility, but not used
    account_name = Column(String(100))  # User-friendly name
    username = Column(String(255), nullable=False, unique=True)
    password_encrypted = Column(Text, nullable=False)  # AES-256 encrypted
    cookies = Column(Text)  # Stored cookies for re-login (encrypted)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    tasks = relationship('Task', back_populates='account', cascade='all, delete-orphan')
    learning_records = relationship('LearningRecord', back_populates='account', cascade='all, delete-orphan')

    def to_dict(self, include_sensitive=False):
        """Convert account to dictionary"""
        data = {
            'id': self.id,
            'account_name': self.account_name,
            'username': self.username,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_sensitive:
            data['password_encrypted'] = self.password_encrypted
            data['cookies'] = self.cookies
        return data

    def __repr__(self):
        return f'<ChaoxingAccount {self.account_name or self.username}>'
