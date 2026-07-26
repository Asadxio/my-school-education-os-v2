from pydantic import BaseModel

class AdmitStudentRequest(BaseModel):
    first_name: str
    last_name: str
    program: str

class AdmitStudentResponse(BaseModel):
    id: str
    first_name: str
    last_name: str
    program: str

class UpdateStudentRequest(BaseModel):
    first_name: str
    last_name: str
    program: str
