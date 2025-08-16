"""File upload endpoints."""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import os
import uuid
from pathlib import Path

from app.database import get_db
from app.models.file import FileUpload
from app.models.user import User
from app.schemas.file import FileUploadResponse, FileUploadCreate
from app.api.endpoints.auth import get_current_user

router = APIRouter()

# File upload configuration
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/upload", response_model=FileUploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Upload file."""
    # Validate file
    if file.size > 16 * 1024 * 1024:  # 16MB limit
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File too large"
        )
    
    # Generate unique filename
    file_extension = Path(file.filename).suffix
    unique_filename = f"{uuid.uuid4()}{file_extension}"
    file_path = os.path.join(UPLOAD_DIR, unique_filename)
    
    # Save file
    with open(file_path, "wb") as buffer:
        buffer.write(await file.read())
    
    # Create file record
    file_upload = FileUpload(
        filename=unique_filename,
        original_filename=file.filename,
        file_path=file_path,
        file_size=file.size,
        file_type=file.content_type,
        user_id=current_user.id
    )
    
    db.add(file_upload)
    await db.commit()
    await db.refresh(file_upload)
    
    return file_upload

@router.get("/", response_model=List[FileUploadResponse])
async def list_files(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List uploaded files."""
    result = await db.execute(
        select(FileUpload)
        .where(FileUpload.user_id == current_user.id)
        .offset(skip)
        .limit(limit)
    )
    files = result.scalars().all()
    return files

@router.get("/{file_id}", response_model=FileUploadResponse)
async def get_file(
    file_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get file by ID."""
    result = await db.execute(
        select(FileUpload).where(
            FileUpload.id == file_id,
            FileUpload.user_id == current_user.id
        )
    )
    file_upload = result.scalar_one_or_none()
    
    if not file_upload:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    return file_upload

@router.delete("/{file_id}")
async def delete_file(
    file_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete file."""
    result = await db.execute(
        select(FileUpload).where(
            FileUpload.id == file_id,
            FileUpload.user_id == current_user.id
        )
    )
    file_upload = result.scalar_one_or_none()
    
    if not file_upload:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    # Delete file from filesystem
    try:
        os.remove(file_upload.file_path)
    except OSError:
        pass
    
    await db.delete(file_upload)
    await db.commit()
    
    return {"message": "File deleted successfully"}
