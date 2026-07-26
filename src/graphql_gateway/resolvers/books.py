import os
import httpx
import strawberry
from typing import Optional, List
from src.graphql_gateway.resolvers.students import Student, get_student
from strawberry.dataloader import DataLoader

LIBRARY_SERVICE_URL = os.getenv("LIBRARY_SERVICE_URL", "http://localhost:8002")

async def load_checkouts_by_book_ids(keys: List[str]) -> List[Optional[Student]]:
    import asyncio
    from src.shared.network.http_client import get_shared_client, retry_inter_service
    client = get_shared_client()
    
    @retry_inter_service
    async def fetch_checkout(book_id: str):
        try:
            response = await client.get(f"{LIBRARY_SERVICE_URL}/api/v1/library/books/{book_id}/checkout")
            response.raise_for_status()
            student_id = response.json().get("student_id")
            if student_id:
                # We reuse the student loader to avoid nested N+1
                from src.graphql_gateway.context import get_context
                return await get_student(student_id, strawberry.info) # note: this might need adjustment in real prod if we want pure DataLoader
            return None
        except httpx.RequestError as e:
            import logging
            logging.getLogger(__name__).error(f"HTTP Request failed for checkout: {e}")
            return None
        except httpx.HTTPStatusError as e:
            import logging
            logging.getLogger(__name__).error(f"HTTP Status error for checkout: {e}")
            return None
    
    results = await asyncio.gather(*(fetch_checkout(key) for key in keys))
    return list(results)

@strawberry.type
class Book:
    id: str
    title: str
    author: str
    isbn: str
    status: str

    @strawberry.field
    async def checked_out_by(self, info: strawberry.Info) -> Optional[Student]:
        if self.status != "CHECKED_OUT":
            return None
        return await info.context.checkout_loader.load(self.id)

async def load_books_by_ids(keys: List[str]) -> List[Optional["Book"]]:
    import asyncio
    from src.shared.network.http_client import get_shared_client, retry_inter_service
    client = get_shared_client()

    @retry_inter_service
    async def fetch_book(book_id: str):
        try:
            response = await client.get(f"{LIBRARY_SERVICE_URL}/api/v1/library/books/{book_id}")
            response.raise_for_status()
            data = response.json()
            return Book(
                id=data.get("id"),
                title=data.get("title"),
                author=data.get("author"),
                isbn=data.get("isbn"),
                status=data.get("status")
            )
        except httpx.RequestError as e:
            import logging
            logging.getLogger(__name__).error(f"HTTP Request failed for book: {e}")
            return None
        except httpx.HTTPStatusError as e:
            import logging
            logging.getLogger(__name__).error(f"HTTP Status error for book: {e}")
            return None
    
    results = await asyncio.gather(*(fetch_book(key) for key in keys))
    return list(results)

async def get_book(id: str, info: strawberry.Info) -> Optional[Book]:
    return await info.context.book_loader.load(id)
