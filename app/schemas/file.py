"""File upload schemas."""
from typing import Optional
from pydantic import BaseModel


class FileUploadBase(BaseModel):
    """File upload base schema."""
    filename: str
    original_filename: str
    file_size: int
    file_type: str
    processed: int = 0


class FileUploadCreate(FileUploadBase):
    """File upload creation schema."""
    user_id: int


class FileUploadResponse(FileUploadBase):
    """File upload response schema."""
    id: int
    file_path: str
    processing_result: Optional[str] = None
    created_at: str
    updated_at: str
    
    class Config:
        from_attributes = True
