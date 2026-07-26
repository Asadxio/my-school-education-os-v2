import os

LMS_ROUTES = """from fastapi import APIRouter, Depends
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
"""

TRANSPORT_ROUTES = """from fastapi import APIRouter, Depends
from typing import List
from sqlalchemy.orm import Session
from src.shared.events.outbox import SessionLocal
from src.domain.transport.application.schemas import (
    VehicleSchema, DriverSchema, RouteSchema, StopSchema, StudentAllocationSchema
)
from src.domain.transport.domain.models import Vehicle, Driver, Route, Stop, StudentAllocation

router = APIRouter(prefix="/transport", tags=["Transport"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("/vehicles", response_model=List[VehicleSchema])
def list_vehicles(db: Session = Depends(get_db)):
    return db.query(Vehicle).all()

@router.post("/vehicles", response_model=VehicleSchema)
def create_vehicle(vehicle: VehicleSchema, db: Session = Depends(get_db)):
    db_vehicle = Vehicle(**vehicle.model_dump())
    db.add(db_vehicle)
    db.commit()
    db.refresh(db_vehicle)
    return db_vehicle

@router.get("/drivers", response_model=List[DriverSchema])
def list_drivers(db: Session = Depends(get_db)):
    return db.query(Driver).all()

@router.post("/drivers", response_model=DriverSchema)
def create_driver(driver: DriverSchema, db: Session = Depends(get_db)):
    db_driver = Driver(**driver.model_dump())
    db.add(db_driver)
    db.commit()
    db.refresh(db_driver)
    return db_driver

@router.get("/routes", response_model=List[RouteSchema])
def list_routes(db: Session = Depends(get_db)):
    return db.query(Route).all()

@router.post("/routes", response_model=RouteSchema)
def create_route(route: RouteSchema, db: Session = Depends(get_db)):
    db_route = Route(**route.model_dump())
    db.add(db_route)
    db.commit()
    db.refresh(db_route)
    return db_route

@router.get("/stops", response_model=List[StopSchema])
def list_stops(db: Session = Depends(get_db)):
    return db.query(Stop).all()

@router.post("/stops", response_model=StopSchema)
def create_stop(stop: StopSchema, db: Session = Depends(get_db)):
    db_stop = Stop(**stop.model_dump())
    db.add(db_stop)
    db.commit()
    db.refresh(db_stop)
    return db_stop

@router.get("/allocations", response_model=List[StudentAllocationSchema])
def list_allocations(db: Session = Depends(get_db)):
    return db.query(StudentAllocation).all()

@router.post("/allocations", response_model=StudentAllocationSchema)
def create_allocation(allocation: StudentAllocationSchema, db: Session = Depends(get_db)):
    db_allocation = StudentAllocation(**allocation.model_dump())
    db.add(db_allocation)
    db.commit()
    db.refresh(db_allocation)
    return db_allocation
"""

HOSTEL_ROUTES = """from fastapi import APIRouter, Depends
from typing import List
from sqlalchemy.orm import Session
from src.shared.events.outbox import SessionLocal
from src.domain.hostel.application.schemas import (
    RoomSchema, BedSchema, MessSchema, AllocationSchema, AttendanceSchema
)
from src.domain.hostel.domain.models import Room, Bed, Mess, Allocation, Attendance

router = APIRouter(prefix="/hostel", tags=["Hostel"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("/rooms", response_model=List[RoomSchema])
def list_rooms(db: Session = Depends(get_db)):
    return db.query(Room).all()

@router.post("/rooms", response_model=RoomSchema)
def create_room(room: RoomSchema, db: Session = Depends(get_db)):
    db_room = Room(**room.model_dump())
    db.add(db_room)
    db.commit()
    db.refresh(db_room)
    return db_room

@router.get("/beds", response_model=List[BedSchema])
def list_beds(db: Session = Depends(get_db)):
    return db.query(Bed).all()

@router.post("/beds", response_model=BedSchema)
def create_bed(bed: BedSchema, db: Session = Depends(get_db)):
    db_bed = Bed(**bed.model_dump())
    db.add(db_bed)
    db.commit()
    db.refresh(db_bed)
    return db_bed

@router.get("/messes", response_model=List[MessSchema])
def list_messes(db: Session = Depends(get_db)):
    return db.query(Mess).all()

@router.post("/messes", response_model=MessSchema)
def create_mess(mess: MessSchema, db: Session = Depends(get_db)):
    db_mess = Mess(**mess.model_dump())
    db.add(db_mess)
    db.commit()
    db.refresh(db_mess)
    return db_mess

@router.get("/allocations", response_model=List[AllocationSchema])
def list_allocations(db: Session = Depends(get_db)):
    return db.query(Allocation).all()

@router.post("/allocations", response_model=AllocationSchema)
def create_allocation(allocation: AllocationSchema, db: Session = Depends(get_db)):
    db_allocation = Allocation(**allocation.model_dump())
    db.add(db_allocation)
    db.commit()
    db.refresh(db_allocation)
    return db_allocation

@router.get("/attendance", response_model=List[AttendanceSchema])
def list_attendance(db: Session = Depends(get_db)):
    return db.query(Attendance).all()

@router.post("/attendance", response_model=AttendanceSchema)
def create_attendance(attendance: AttendanceSchema, db: Session = Depends(get_db)):
    db_attendance = Attendance(**attendance.model_dump())
    db.add(db_attendance)
    db.commit()
    db.refresh(db_attendance)
    return db_attendance
"""

with open("C:/Users/xioas/antigravity/silly-volta/src/domain/lms/presentation/routes.py", "w") as f:
    f.write(LMS_ROUTES)

with open("C:/Users/xioas/antigravity/silly-volta/src/domain/transport/presentation/routes.py", "w") as f:
    f.write(TRANSPORT_ROUTES)

with open("C:/Users/xioas/antigravity/silly-volta/src/domain/hostel/presentation/routes.py", "w") as f:
    f.write(HOSTEL_ROUTES)

print("Done generating routes!")
