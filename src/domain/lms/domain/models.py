from sqlalchemy import Column, String, Integer, ForeignKey
from sqlalchemy.orm import relationship
from src.shared.database.core import Base

class Course(Base):
    __tablename__ = "lms_courses"
    id = Column(String, primary_key=True)
    title = Column(String, nullable=False)
    description = Column(String)

class Lesson(Base):
    __tablename__ = "lms_lessons"
    id = Column(String, primary_key=True)
    course_id = Column(String, ForeignKey("lms_courses.id"), nullable=False)
    title = Column(String, nullable=False)
    order = Column(Integer, nullable=False)

class Topic(Base):
    __tablename__ = "lms_topics"
    id = Column(String, primary_key=True)
    lesson_id = Column(String, ForeignKey("lms_lessons.id"), nullable=False)
    title = Column(String, nullable=False)

class Video(Base):
    __tablename__ = "lms_videos"
    id = Column(String, primary_key=True)
    topic_id = Column(String, ForeignKey("lms_topics.id"), nullable=False)
    url = Column(String, nullable=False)
    duration = Column(Integer)

class PDF(Base):
    __tablename__ = "lms_pdfs"
    id = Column(String, primary_key=True)
    topic_id = Column(String, ForeignKey("lms_topics.id"), nullable=False)
    file_url = Column(String, nullable=False)

class Assignment(Base):
    __tablename__ = "lms_assignments"
    id = Column(String, primary_key=True)
    topic_id = Column(String, ForeignKey("lms_topics.id"), nullable=False)
    title = Column(String, nullable=False)
    due_date = Column(String)

class Quiz(Base):
    __tablename__ = "lms_quizzes"
    id = Column(String, primary_key=True)
    topic_id = Column(String, ForeignKey("lms_topics.id"), nullable=False)
    title = Column(String, nullable=False)
    total_score = Column(Integer)
