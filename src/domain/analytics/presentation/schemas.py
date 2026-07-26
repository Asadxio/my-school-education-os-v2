from pydantic import BaseModel

class GenerateReportRequest(BaseModel):
    report_type: str
    generated_by: str

class GenerateReportResponse(BaseModel):
    id: str
    report_type: str
    generated_by: str
    s3_key: str
    status: str = "PENDING"
