from pydantic import BaseModel

class GenerateInvoiceRequest(BaseModel):
    student_id: str
    amount: float
    reason: str

class GenerateInvoiceResponse(BaseModel):
    id: str
    student_id: str
    amount: float
    reason: str

class UpdateInvoiceRequest(BaseModel):
    amount: float
    reason: str

class ReceivePaymentRequest(BaseModel):
    invoice_id: str
    amount: float

class ReceivePaymentResponse(BaseModel):
    id: str
    invoice_id: str
    amount: float

class UpdatePaymentRequest(BaseModel):
    amount: float
