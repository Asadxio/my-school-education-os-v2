from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class StudentPredictionBase(BaseModel):
    student_id: int
    churn_probability: float
    academic_score_prediction: float

class StudentPredictionCreate(StudentPredictionBase):
    pass

class StudentPredictionResponse(StudentPredictionBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True
