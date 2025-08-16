"""Analytics dashboard endpoints."""
from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.sql import text

from app.database import get_db
from app.models.user import User
from app.models.file import FileUpload
from app.models.ml_model import MLModel
from app.api.endpoints.auth import get_current_user

router = APIRouter()


@router.get("/dashboard", response_model=Dict[str, Any])
async def get_dashboard_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get dashboard statistics."""
    
    # User stats
    user_result = await db.execute(
        select(func.count(User.id))
    )
    total_users = user_result.scalar()
    
    # File stats
    file_result = await db.execute(
        select(func.count(FileUpload.id)).where(
            FileUpload.user_id == current_user.id
        )
    )
    total_files = file_result.scalar()
    
    # Model stats
    model_result = await db.execute(
        select(func.count(MLModel.id)).where(
            MLModel.user_id == current_user.id
        )
    )
    total_models = model_result.scalar()
    
    # Average model accuracy
    accuracy_result = await db.execute(
        select(func.avg(MLModel.accuracy)).where(
            MLModel.user_id == current_user.id,
            MLModel.accuracy.isnot(None)
        )
    )
    avg_accuracy = accuracy_result.scalar() or 0.0
    
    # File processing stats
    processing_stats = await db.execute(
        select(
            FileUpload.processed,
            func.count(FileUpload.id)
        ).where(
            FileUpload.user_id == current_user.id
        ).group_by(FileUpload.processed)
    )
    
    processing_counts = {}
    for status, count in processing_stats:
        processing_counts[status] = count
    
    return {
        "total_users": total_users,
        "user_files": total_files,
        "user_models": total_models,
        "average_accuracy": round(avg_accuracy, 3),
        "processing_status": processing_counts,
        "user_info": {
            "id": current_user.id,
            "username": current_user.username,
            "email": current_user.email,
            "is_superuser": current_user.is_superuser
        }
    }


@router.get("/system-health")
async def get_system_health(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get system health information."""
    
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )
    
    # Database health check
    try:
        await db.execute(text("SELECT 1"))
        db_health = "healthy"
    except Exception:
        db_health = "unhealthy"
    
    # Get system metrics
    user_count = await db.execute(select(func.count(User.id)))
    file_count = await db.execute(select(func.count(FileUpload.id)))
    model_count = await db.execute(select(func.count(MLModel.id)))
    
    return {
        "database": db_health,
        "total_users": user_count.scalar(),
        "total_files": file_count.scalar(),
        "total_models": model_count.scalar(),
        "system_status": "operational"
    }


@router.get("/user-activity")
async def get_user_activity(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get user activity timeline."""
    
    # Recent files
    recent_files = await db.execute(
        select(FileUpload)
        .where(FileUpload.user_id == current_user.id)
        .order_by(FileUpload.created_at.desc())
        .limit(5)
    )
    
    # Recent models
    recent_models = await db.execute(
        select(MLModel)
        .where(MLModel.user_id == current_user.id)
        .order_by(MLModel.created_at.desc())
        .limit(5)
    )
    
    return {
        "recent_files": [
            {
                "id": file.id,
                "filename": file.original_filename,
                "created_at": file.created_at.isoformat(),
                "status": file.processed
            }
            for file in recent_files.scalars()
        ],
        "recent_models": [
            {
                "id": model.id,
                "name": model.name,
                "type": model.model_type,
                "accuracy": model.accuracy,
                "created_at": model.created_at.isoformat()
            }
            for model in recent_models.scalars()
        ]
    }
