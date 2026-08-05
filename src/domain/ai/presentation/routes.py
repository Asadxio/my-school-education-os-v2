from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from src.shared.events.outbox import SessionLocal
from src.domain.ai.infrastructure.models import StudentPrediction
from src.domain.ai.application.schemas import StudentPredictionCreate, StudentPredictionResponse
from typing import List
from src.shared.auth.dependencies import require_auth

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

router = APIRouter(prefix="/api/v1/ai", tags=["AI"], dependencies=[Depends(require_auth)])


@router.post("/predictions", response_model=StudentPredictionResponse)
def create_prediction(prediction: StudentPredictionCreate, db: Session = Depends(get_db)):
    db_prediction = StudentPrediction(**prediction.dict())
    db.add(db_prediction)
    db.commit()
    db.refresh(db_prediction)
    return db_prediction

@router.get("/predictions/{student_id}", response_model=List[StudentPredictionResponse])
def get_student_predictions(student_id: int, db: Session = Depends(get_db)):
    predictions = db.query(StudentPrediction).filter(StudentPrediction.student_id == student_id).all()
    if not predictions:
        raise HTTPException(status_code=404, detail="No predictions found for this student")
    return predictions

