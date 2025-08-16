"""ML Model tracking model."""
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func

Base = declarative_base()


class MLModel(Base):
    """ML Model tracking model."""
    __tablename__ = "ml_models"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    model_type = Column(String, nullable=False)  # classification, regression, clustering
    accuracy = Column(Float, nullable=True)
    model_path = Column(String, nullable=False)
    parameters = Column(Text, nullable=True)  # JSON string of model parameters
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    training_data_path = Column(String, nullable=True)
    is_active = Column(Integer, default=1)  # 1: active, 0: inactive
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<MLModel(id={self.id}, name={self.name}, type={self.model_type})>"
