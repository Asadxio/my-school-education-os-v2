from sqlalchemy import Column, String, Integer, JSON, DateTime
from src.shared.events.outbox import Base

class CourseDB(Base):
    __tablename__ = "academics_courses"
    id = Column(String, primary_key=True)
    tenant_id = Column(String, index=True)
    code = Column(String, index=True)
    title = Column(String)
    description = Column(String)
    credits = Column(Integer)
    prerequisites = Column(JSON) # List of course codes

class AcademicTermDB(Base):
    __tablename__ = "academics_terms"
    id = Column(String, primary_key=True)
    name = Column(String, unique=True)
    start_date = Column(DateTime)
    end_date = Column(DateTime)

class CourseOfferingDB(Base):
    __tablename__ = "academics_course_offerings"
    id = Column(String, primary_key=True)
    course_id = Column(String, index=True)
    term_id = Column(String, index=True)
    capacity = Column(Integer)
    enrolled_count = Column(Integer, default=0)
    time_slots = Column(JSON) # List of string time slots

class RegistrationRequestDB(Base):
    __tablename__ = "academics_registration_requests"
    id = Column(String, primary_key=True)
    student_id = Column(String, index=True)
    offering_id = Column(String, index=True)
    status = Column(String)
    rejection_reason = Column(String, nullable=True)
    created_at = Column(DateTime)
    updated_at = Column(DateTime)

class StudentPassedCourseProjectionDB(Base):
    __tablename__ = "academics_student_passed_courses"
    id = Column(String, primary_key=True)  # Composite key or unique id (student_id + course_id)
    student_id = Column(String, index=True)
    course_id = Column(String, index=True)
    grade_value = Column(String)
    processed_at = Column(DateTime)

class AcademicYearDB(Base):
    __tablename__ = 'academics_years'
    id = Column(String, primary_key=True)
    tenant_id = Column(String, index=True)
    name = Column(String)
    start_date = Column(DateTime)
    end_date = Column(DateTime)
    is_active = Column(Integer, default=0)
    created_at = Column(DateTime)
    updated_at = Column(DateTime)

class AcademicSessionDB(Base):
    __tablename__ = 'academics_sessions'
    id = Column(String, primary_key=True)
    tenant_id = Column(String, index=True)
    name = Column(String)
    academic_year_id = Column(String, index=True)
    start_date = Column(DateTime)
    end_date = Column(DateTime)
    created_at = Column(DateTime)
    updated_at = Column(DateTime)

class CampusDB(Base):
    __tablename__ = 'academics_campuses'
    id = Column(String, primary_key=True)
    tenant_id = Column(String, index=True)
    name = Column(String)
    address = Column(String)
    contact_info = Column(String)
    created_at = Column(DateTime)
    updated_at = Column(DateTime)

class AcademicClassDB(Base):
    __tablename__ = 'academics_classes'
    id = Column(String, primary_key=True)
    tenant_id = Column(String, index=True)
    name = Column(String)
    campus_id = Column(String, index=True)
    created_at = Column(DateTime)
    updated_at = Column(DateTime)

class AcademicSectionDB(Base):
    __tablename__ = 'academics_sections'
    id = Column(String, primary_key=True)
    tenant_id = Column(String, index=True)
    name = Column(String)
    academic_class_id = Column(String, index=True)
    capacity = Column(Integer)
    created_at = Column(DateTime)
    updated_at = Column(DateTime)

class SubjectDB(Base):
    __tablename__ = 'academics_subjects'
    id = Column(String, primary_key=True)
    tenant_id = Column(String, index=True)
    name = Column(String)
    code = Column(String)
    description = Column(String)
    created_at = Column(DateTime)
    updated_at = Column(DateTime)
