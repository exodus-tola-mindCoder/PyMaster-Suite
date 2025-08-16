"""ML Model schemas."""
from typing import Optional
from pydantic import BaseModel


class MLModelBase(BaseModel):
    """ML Model base schema."""
    name: str
    model_type: str
    accuracy: Optional[float] = None
    parameters: Optional[str] = None
    training_data_path: Optional[str] = None
    is_active: int = 1


class MLModelCreate(MLModelBase):
    """ML Model creation schema."""
    user_id: int


class MLModelUpdate(BaseModel):
    """ML Model update schema."""
    name: Optional[str] = None
    accuracy: Optional[float] = None
    parameters: Optional[str] = None
    is_active: Optional[int] = None


class MLModelResponse(MLModelBase):
    """ML Model response schema."""
    id: int
    model_path: str
    created_at: str
    updated_at: str
    
    class Config:
        from_attributes = True
