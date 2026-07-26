from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime
from src.shared.events.outbox import Base
import datetime

class StudentPrediction(Base):
    __tablename__ = "ai_student_predictions"
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, nullable=False)
    churn_probability = Column(Float, nullable=False)
    academic_score_prediction = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
