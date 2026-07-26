from sqlalchemy import Column, String, Integer, ForeignKey
from src.shared.database.core import Base

class Vehicle(Base):
    __tablename__ = "transport_vehicles"
    id = Column(String, primary_key=True)
    license_plate = Column(String, nullable=False)
    capacity = Column(Integer, nullable=False)

class Driver(Base):
    __tablename__ = "transport_drivers"
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    contact_number = Column(String, nullable=False)

class Route(Base):
    __tablename__ = "transport_routes"
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    vehicle_id = Column(String, ForeignKey("transport_vehicles.id"))
    driver_id = Column(String, ForeignKey("transport_drivers.id"))

class Stop(Base):
    __tablename__ = "transport_stops"
    id = Column(String, primary_key=True)
    route_id = Column(String, ForeignKey("transport_routes.id"), nullable=False)
    name = Column(String, nullable=False)
    order = Column(Integer, nullable=False)

class StudentAllocation(Base):
    __tablename__ = "transport_student_allocations"
    id = Column(String, primary_key=True)
    student_id = Column(String, nullable=False)
    route_id = Column(String, ForeignKey("transport_routes.id"), nullable=False)
    stop_id = Column(String, ForeignKey("transport_stops.id"), nullable=False)
