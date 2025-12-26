# -*- coding: utf-8 -*-
"""
User Config Model - Not used in simplified system
Configuration is now stored in config.ini file
"""
import json
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Text

from web.db import Base


class UserConfig(Base):
    """Deprecated - Configuration now in config.ini"""
    __tablename__ = 'user_configs'

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, default=0)  # Not used
    config_json = Column(Text, nullable=False)  # JSON string with all settings
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @property
    def config(self):
        """Get configuration as dictionary"""
        return json.loads(self.config_json) if self.config_json else {}

    @config.setter
    def config(self, value):
        """Set configuration from dictionary"""
        self.config_json = json.dumps(value, ensure_ascii=False)

    def get(self, key, default=None):
        """Get configuration value"""
        return self.config.get(key, default)

    def set(self, key, value):
        """Set configuration value"""
        cfg = self.config
        cfg[key] = value
        self.config = cfg

    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'config': self.config,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }

    def __repr__(self):
        return f'<UserConfig id={self.id}>'
