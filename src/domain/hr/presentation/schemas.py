from typing import Optional
from pydantic import BaseModel, EmailStr


class HireEmployeeRequest(BaseModel):
    first_name:  str
    last_name:   str
    email:       str
    department:  str
    designation: str


class UpdateEmployeeRequest(BaseModel):
    first_name:  str
    last_name:   str
    email:       str
    department:  str
    designation: str
    status:      str = "active"


class EmployeeResponse(BaseModel):
    id:          str
    first_name:  str
    last_name:   str
    email:       str
    department:  str
    designation: str
    status:      str
