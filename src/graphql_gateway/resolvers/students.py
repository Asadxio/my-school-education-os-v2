import os
import httpx
import strawberry
from typing import Optional, List
from strawberry.dataloader import DataLoader

FINANCE_SERVICE_URL = os.getenv("FINANCE_SERVICE_URL", "http://localhost:8006")
ADMISSIONS_SERVICE_URL = os.getenv("ADMISSIONS_SERVICE_URL", "http://localhost:8005")

@strawberry.type
class Invoice:
    id: str
    student_id: str
    amount: float
    reason: str
    status: str

async def load_invoices_by_student_ids(keys: List[str]) -> List[List[Invoice]]:
    import asyncio
    from src.shared.network.http_client import get_shared_client, retry_inter_service
    client = get_shared_client()
    
    @retry_inter_service
    async def fetch_invoices(student_id: str):
        try:
            response = await client.get(f"{FINANCE_SERVICE_URL}/api/v1/invoices/student/{student_id}")
            response.raise_for_status()
            return [Invoice(**inv) for inv in response.json()]
        except httpx.RequestError as e:
            import logging
            logging.getLogger(__name__).error(f"HTTP Request failed for invoices: {e}")
            return []
        except httpx.HTTPStatusError as e:
            import logging
            logging.getLogger(__name__).error(f"HTTP Status error for invoices: {e}")
            return []
    
    results = await asyncio.gather(*(fetch_invoices(key) for key in keys))
    return list(results)

invoice_loader = DataLoader(load_fn=load_invoices_by_student_ids)

@strawberry.type
class Student:
    id: str
    first_name: str
    last_name: str
    program: str

    @strawberry.field
    async def invoices(self, info: strawberry.Info) -> List[Invoice]:
        return await info.context.invoice_loader.load(self.id)

async def load_students_by_ids(keys: List[str]) -> List[Optional["Student"]]:
    import asyncio
    from src.shared.network.http_client import get_shared_client, retry_inter_service
    client = get_shared_client()

    @retry_inter_service
    async def fetch_student(student_id: str):
        try:
            response = await client.get(f"{ADMISSIONS_SERVICE_URL}/api/v1/admissions/students/{student_id}")
            response.raise_for_status()
            data = response.json()
            return Student(
                id=data.get("id"),
                first_name=data.get("first_name"),
                last_name=data.get("last_name"),
                program=data.get("program")
            )
        except httpx.RequestError as e:
            import logging
            logging.getLogger(__name__).error(f"HTTP Request failed: {e}")
            return None
        except httpx.HTTPStatusError as e:
            import logging
            logging.getLogger(__name__).error(f"HTTP Status error: {e}")
            return None
    
    results = await asyncio.gather(*(fetch_student(key) for key in keys))
    return list(results)

async def get_student(id: str, info: strawberry.Info) -> Optional[Student]:
    return await info.context.student_loader.load(id)
