from fastapi import APIRouter, Depends
from typing import List
from sqlalchemy.orm import Session
from src.shared.events.outbox import SessionLocal
from src.domain.lms.application.schemas import (
    CourseSchema, LessonSchema, TopicSchema,
    VideoSchema, PDFSchema, AssignmentSchema, QuizSchema
)
from src.domain.lms.domain.models import Course, Lesson, Topic, Video, PDF, Assignment, Quiz

router = APIRouter(prefix="/lms", tags=["LMS"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("/courses", response_model=List[CourseSchema])
def list_courses(db: Session = Depends(get_db)):
    return db.query(Course).all()

@router.post("/courses", response_model=CourseSchema)
def create_course(course: CourseSchema, db: Session = Depends(get_db)):
    db_course = Course(**course.model_dump())
    db.add(db_course)
    db.commit()
    db.refresh(db_course)
    return db_course

@router.get("/lessons", response_model=List[LessonSchema])
def list_lessons(db: Session = Depends(get_db)):
    return db.query(Lesson).all()

@router.post("/lessons", response_model=LessonSchema)
def create_lesson(lesson: LessonSchema, db: Session = Depends(get_db)):
    db_lesson = Lesson(**lesson.model_dump())
    db.add(db_lesson)
    db.commit()
    db.refresh(db_lesson)
    return db_lesson

@router.get("/topics", response_model=List[TopicSchema])
def list_topics(db: Session = Depends(get_db)):
    return db.query(Topic).all()

@router.post("/topics", response_model=TopicSchema)
def create_topic(topic: TopicSchema, db: Session = Depends(get_db)):
    db_topic = Topic(**topic.model_dump())
    db.add(db_topic)
    db.commit()
    db.refresh(db_topic)
    return db_topic

@router.get("/videos", response_model=List[VideoSchema])
def list_videos(db: Session = Depends(get_db)):
    return db.query(Video).all()

@router.post("/videos", response_model=VideoSchema)
def create_video(video: VideoSchema, db: Session = Depends(get_db)):
    db_video = Video(**video.model_dump())
    db.add(db_video)
    db.commit()
    db.refresh(db_video)
    return db_video

@router.get("/pdfs", response_model=List[PDFSchema])
def list_pdfs(db: Session = Depends(get_db)):
    return db.query(PDF).all()

@router.post("/pdfs", response_model=PDFSchema)
def create_pdf(pdf: PDFSchema, db: Session = Depends(get_db)):
    db_pdf = PDF(**pdf.model_dump())
    db.add(db_pdf)
    db.commit()
    db.refresh(db_pdf)
    return db_pdf

@router.get("/assignments", response_model=List[AssignmentSchema])
def list_assignments(db: Session = Depends(get_db)):
    return db.query(Assignment).all()

@router.post("/assignments", response_model=AssignmentSchema)
def create_assignment(assignment: AssignmentSchema, db: Session = Depends(get_db)):
    db_assignment = Assignment(**assignment.model_dump())
    db.add(db_assignment)
    db.commit()
    db.refresh(db_assignment)
    return db_assignment

@router.get("/quizzes", response_model=List[QuizSchema])
def list_quizzes(db: Session = Depends(get_db)):
    return db.query(Quiz).all()

@router.post("/quizzes", response_model=QuizSchema)
def create_quiz(quiz: QuizSchema, db: Session = Depends(get_db)):
    db_quiz = Quiz(**quiz.model_dump())
    db.add(db_quiz)
    db.commit()
    db.refresh(db_quiz)
    return db_quiz
