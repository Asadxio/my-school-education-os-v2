import pytest
import httpx
from strawberry.dataloader import DataLoader
from src.graphql_gateway.resolvers.students import load_invoices_by_student_ids
from src.graphql_gateway.resolvers.courses import load_courses_by_ids
from src.shared.network.http_client import get_shared_client

@pytest.mark.asyncio
async def test_shared_http_client_is_singleton():
    client1 = get_shared_client()
    client2 = get_shared_client()
    assert client1 is client2
    assert isinstance(client1, httpx.AsyncClient)
    assert client1.timeout.read == 10.0

@pytest.mark.asyncio
async def test_load_invoices_by_student_ids_handles_httpx_errors(monkeypatch):
    class MockClient:
        async def get(self, *args, **kwargs):
            raise httpx.RequestError("Mock timeout")
    
    monkeypatch.setattr("src.shared.network.http_client.get_shared_client", lambda: MockClient())
    
    # It should not raise an exception, but instead return empty lists due to our narrow exception handling
    results = await load_invoices_by_student_ids(["mock_id_1"])
    assert results == [[]]

@pytest.mark.asyncio
async def test_load_courses_by_ids_handles_httpx_errors(monkeypatch):
    class MockClient:
        async def get(self, *args, **kwargs):
            class MockResponse:
                def raise_for_status(self):
                    raise httpx.HTTPStatusError("Not found", request=None, response=None)
            return MockResponse()
            
    monkeypatch.setattr("src.shared.network.http_client.get_shared_client", lambda: MockClient())
    
    results = await load_courses_by_ids(["mock_course_1"])
    assert results == [None]
