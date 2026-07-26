from sqlalchemy import Column, String
from src.shared.events.outbox import Base


class EmployeeModel(Base):
    __tablename__ = "hr_employees"

    id          = Column(String, primary_key=True)
    first_name  = Column(String, nullable=False)
    last_name   = Column(String, nullable=False)
    email       = Column(String, nullable=False, index=True)
    department  = Column(String, nullable=False)
    designation = Column(String, nullable=False)
    status      = Column(String, nullable=False, default="active")
