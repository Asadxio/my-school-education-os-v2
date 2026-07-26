import os
import httpx
import strawberry
from typing import Optional, List
from strawberry.dataloader import DataLoader

ATTENDANCE_SERVICE_URL = os.getenv("ATTENDANCE_SERVICE_URL", "http://localhost:8004")
ACADEMICS_SERVICE_URL = os.getenv("ACADEMICS_SERVICE_URL", "http://localhost:8001")

@strawberry.type
class StudentAttendance:
    student_id: str
    present: bool
    date: str

async def load_attendance_by_course_ids(keys: List[str]) -> List[List[StudentAttendance]]:
    import asyncio
    from src.shared.network.http_client import get_shared_client, retry_inter_service
    client = get_shared_client()
    
    @retry_inter_service
    async def fetch_attendance(course_id: str):
        try:
            response = await client.get(f"{ATTENDANCE_SERVICE_URL}/api/v1/attendance/courses/{course_id}/students")
            response.raise_for_status()
            return [StudentAttendance(**item) for item in response.json()]
        except httpx.RequestError as e:
            import logging
            logging.getLogger(__name__).error(f"HTTP Request failed for attendance: {e}")
            return []
        except httpx.HTTPStatusError as e:
            import logging
            logging.getLogger(__name__).error(f"HTTP Status error for attendance: {e}")
            return []
    
    results = await asyncio.gather(*(fetch_attendance(key) for key in keys))
    return list(results)

attendance_loader = DataLoader(load_fn=load_attendance_by_course_ids)

@strawberry.type
class Course:
    id: str
    name: str
    credits: float

    @strawberry.field
    async def students(self, info: strawberry.Info) -> List["StudentAttendance"]:
        return await info.context.attendance_loader.load(self.id)

async def load_courses_by_ids(keys: List[str]) -> List[Optional["Course"]]:
    import asyncio
    from src.shared.network.http_client import get_shared_client, retry_inter_service
    client = get_shared_client()

    @retry_inter_service
    async def fetch_course(course_id: str):
        try:
            response = await client.get(f"{ACADEMICS_SERVICE_URL}/api/v1/academics/courses/{course_id}")
            response.raise_for_status()
            data = response.json()
            return Course(
                id=data.get("id"),
                name=data.get("name"),
                credits=data.get("credits")
            )
        except httpx.RequestError as e:
            import logging
            logging.getLogger(__name__).error(f"HTTP Request failed for courses: {e}")
            return None
        except httpx.HTTPStatusError as e:
            import logging
            logging.getLogger(__name__).error(f"HTTP Status error for courses: {e}")
            return None
    
    results = await asyncio.gather(*(fetch_course(key) for key in keys))
    return list(results)

async def get_course(id: str, info: strawberry.Info) -> Optional[Course]:
    return await info.context.course_loader.load(id)
