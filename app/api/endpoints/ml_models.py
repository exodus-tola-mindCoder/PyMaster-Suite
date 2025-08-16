"""Machine learning model endpoints."""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import json
import os
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
import pandas as pd

from app.database import get_db
from app.models.ml_model import MLModel
from app.models.user import User
from app.schemas.ml_model import MLModelCreate, MLModelResponse, MLModelUpdate
from app.api.endpoints.auth import get_current_user

router = APIRouter()

MODELS_DIR = "models"
os.makedirs(MODELS_DIR, exist_ok=True)

@router.post("/train", response_model=MLModelResponse)
async def train_model(
    model_create: MLModelCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Train a new ML model."""
    try:
        # Load training data (example with iris dataset)
        from sklearn.datasets import load_iris
        iris = load_iris()
        X, y = iris.data, iris.target
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        # Train model
        model = RandomForestClassifier(n_estimators=100, random_state=42)
        model.fit(X_train, y_train)
        
        # Evaluate model
        y_pred = model.predict(X_test)
        accuracy = accuracy_score(y_test, y_pred)
        
        # Save model
        model_filename = f"model_{current_user.id}_{model_create.name.replace(' ', '_')}.pkl"
        model_path = os.path.join(MODELS_DIR, model_filename)
        joblib.dump(model, model_path)
        
        # Create model record
        ml_model = MLModel(
            name=model_create.name,
            model_type=model_create.model_type,
            accuracy=accuracy,
            model_path=model_path,
            parameters=json.dumps({"n_estimators": 100, "random_state": 42}),
            user_id=current_user.id,
            training_data_path="iris_dataset"
        )
        
        db.add(ml_model)
        await db.commit()
        await db.refresh(ml_model)
        
        return ml_model
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error training model: {str(e)}"
        )

@router.get("/", response_model=List[MLModelResponse])
async def list_models(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List user's ML models."""
    result = await db.execute(
        select(MLModel)
        .where(MLModel.user_id == current_user.id)
        .offset(skip)
        .limit(limit)
    )
    models = result.scalars().all()
    return models

@router.get("/{model_id}", response_model=MLModelResponse)
async def get_model(
    model_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get model by ID."""
    result = await db.execute(
        select(MLModel).where(
            MLModel.id == model_id,
            MLModel.user_id == current_user.id
        )
    )
    model = result.scalar_one_or_none()
    
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Model not found"
        )
    
    return model

@router.post("/{model_id}/predict")
async def predict(
    model_id: int,
    features: List[float],
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Make prediction with model."""
    result = await db.execute(
        select(MLModel).where(
            MLModel.id == model_id,
            MLModel.user_id == current_user.id
        )
    )
    model_record = result.scalar_one_or_none()
    
    if not model_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Model not found"
        )
    
    try:
        # Load model
        model = joblib.load(model_record.model_path)
        
        # Make prediction
        prediction = model.predict([features])
        
        return {
            "prediction": int(prediction[0]),
            "model_name": model_record.name,
            "model_type": model_record.model_type
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error making prediction: {str(e)}"
        )

@router.delete("/{model_id}")
async def delete_model(
    model_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete model."""
    result = await db.execute(
        select(MLModel).where(
            MLModel.id == model_id,
            MLModel.user_id == current_user.id
        )
    )
    model = result.scalar_one_or_none()
    
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Model not found"
        )
    
    # Delete model file
    try:
        os.remove(model.model_path)
    except OSError:
        pass
    
    await db.delete(model)
    await db.commit()
    
    return {"message": "Model deleted successfully"}
