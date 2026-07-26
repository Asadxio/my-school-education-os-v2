from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.ext.asyncio import AsyncSession
from src.shared.database.core import get_db
from src.domain.ai.infrastructure.models import StudentPrediction
from src.domain.ai.application.schemas import StudentPredictionCreate, StudentPredictionResponse
from typing import List
from sqlalchemy import select

router = APIRouter(prefix="/api/v1/ai", tags=["AI"])

@router.post("/predictions", response_model=StudentPredictionResponse)
async def create_prediction(prediction: StudentPredictionCreate, db: AsyncSession = Depends(get_db)):
    db_prediction = StudentPrediction(**prediction.dict())
    db.add(db_prediction)
    await db.commit()
    await db.refresh(db_prediction)
    return db_prediction

@router.get("/predictions/{student_id}", response_model=List[StudentPredictionResponse])
async def get_student_predictions(student_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(StudentPrediction).where(StudentPrediction.student_id == student_id))
    predictions = result.scalars().all()
    if not predictions:
        raise HTTPException(status_code=404, detail="No predictions found for this student")
    return predictions
