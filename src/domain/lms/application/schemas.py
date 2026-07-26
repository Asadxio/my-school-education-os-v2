from pydantic import BaseModel
from typing import Optional

class CourseSchema(BaseModel):
    id: str
    title: str
    description: Optional[str] = None

class LessonSchema(BaseModel):
    id: str
    course_id: str
    title: str
    order: int

class TopicSchema(BaseModel):
    id: str
    lesson_id: str
    title: str

class VideoSchema(BaseModel):
    id: str
    topic_id: str
    url: str
    duration: Optional[int] = None

class PDFSchema(BaseModel):
    id: str
    topic_id: str
    file_url: str

class AssignmentSchema(BaseModel):
    id: str
    topic_id: str
    title: str
    due_date: Optional[str] = None

class QuizSchema(BaseModel):
    id: str
    topic_id: str
    title: str
    total_score: Optional[int] = None
