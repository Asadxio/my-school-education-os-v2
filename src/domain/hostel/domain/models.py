from sqlalchemy import Column, String, Integer, ForeignKey, Boolean, DateTime
from src.shared.database.core import Base

class Room(Base):
    __tablename__ = "hostel_rooms"
    id = Column(String, primary_key=True)
    room_number = Column(String, nullable=False)
    capacity = Column(Integer, nullable=False)

class Bed(Base):
    __tablename__ = "hostel_beds"
    id = Column(String, primary_key=True)
    room_id = Column(String, ForeignKey("hostel_rooms.id"), nullable=False)
    bed_number = Column(String, nullable=False)
    is_occupied = Column(Boolean, default=False)

class Mess(Base):
    __tablename__ = "hostel_messes"
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)

class Allocation(Base):
    __tablename__ = "hostel_allocations"
    id = Column(String, primary_key=True)
    student_id = Column(String, nullable=False)
    bed_id = Column(String, ForeignKey("hostel_beds.id"), nullable=False)
    mess_id = Column(String, ForeignKey("hostel_messes.id"), nullable=True)

class Attendance(Base):
    __tablename__ = "hostel_attendance"
    id = Column(String, primary_key=True)
    student_id = Column(String, nullable=False)
    date = Column(DateTime, nullable=False)
    is_present = Column(Boolean, default=False)
