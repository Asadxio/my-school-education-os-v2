from fastapi import FastAPI, Depends
from src.domain.students.presentation.api import router
from src.domain.students.application.services import StudentService
from src.domain.students.infrastructure.repositories import StudentRepository
from src.shared.events.outbox import SessionLocal

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_student_service(db = Depends(get_db)):
    return StudentService(StudentRepository(db))

app = FastAPI(title="Students Service")

app.dependency_overrides[StudentService] = get_student_service
app.dependency_overrides[StudentRepository] = lambda db=Depends(get_db): StudentRepository(db)

app.include_router(router)


