import os
import httpx
import strawberry
from typing import Optional, List
from src.graphql_gateway.resolvers.courses import Course
from strawberry.dataloader import DataLoader

ACADEMICS_SERVICE_URL = os.getenv("ACADEMICS_SERVICE_URL", "http://localhost:8001")
HR_SERVICE_URL = os.getenv("HR_SERVICE_URL", "http://localhost:8003")

async def load_courses_by_instructor_ids(keys: List[str]) -> List[List[Course]]:
    import asyncio
    from src.shared.network.http_client import get_shared_client, retry_inter_service
    client = get_shared_client()
    
    @retry_inter_service
    async def fetch_courses(instructor_id: str):
        try:
            response = await client.get(f"{ACADEMICS_SERVICE_URL}/api/v1/academics/courses/instructor/{instructor_id}")
            response.raise_for_status()
            return [Course(id=c["id"], name=c["name"], credits=c["credits"]) for c in response.json()]
        except httpx.RequestError as e:
            import logging
            logging.getLogger(__name__).error(f"HTTP Request failed for courses: {e}")
            return []
        except httpx.HTTPStatusError as e:
            import logging
            logging.getLogger(__name__).error(f"HTTP Status error for courses: {e}")
            return []
    
    results = await asyncio.gather(*(fetch_courses(key) for key in keys))
    return list(results)

@strawberry.type
class Employee:
    id: str
    first_name: str
    last_name: str
    department: str
    role: str

    @strawberry.field
    async def courses_taught(self, info: strawberry.Info) -> List[Course]:
        if self.role not in ["PROFESSOR", "INSTRUCTOR"]:
            return []
        return await info.context.courses_taught_loader.load(self.id)

async def load_employees_by_ids(keys: List[str]) -> List[Optional["Employee"]]:
    import asyncio
    from src.shared.network.http_client import get_shared_client, retry_inter_service
    client = get_shared_client()

    @retry_inter_service
    async def fetch_employee(employee_id: str):
        try:
            response = await client.get(f"{HR_SERVICE_URL}/api/v1/hr/employees/{employee_id}")
            response.raise_for_status()
            data = response.json()
            return Employee(
                id=data.get("id"),
                first_name=data.get("first_name"),
                last_name=data.get("last_name"),
                department=data.get("department"),
                role=data.get("role")
            )
        except httpx.RequestError as e:
            import logging
            logging.getLogger(__name__).error(f"HTTP Request failed for employee: {e}")
            return None
        except httpx.HTTPStatusError as e:
            import logging
            logging.getLogger(__name__).error(f"HTTP Status error for employee: {e}")
            return None
    
    results = await asyncio.gather(*(fetch_employee(key) for key in keys))
    return list(results)

async def get_employee(id: str, info: strawberry.Info) -> Optional[Employee]:
    return await info.context.employee_loader.load(id)
