import pytest
from fastapi.testclient import TestClient
from src.graphql_gateway.main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "graphql_gateway"}

def test_graphql_schema_is_accessible():
    # Simple introspection query to ensure GraphQL endpoint is up
    query = """
    query {
      __schema {
        types {
          name
        }
      }
    }
    """
    response = client.post("/graphql", json={"query": query})
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "__schema" in data["data"]
    
    # Check that our custom types are in the schema
    type_names = [t["name"] for t in data["data"]["__schema"]["types"]]
    assert "Student" in type_names
    assert "Course" in type_names
    assert "Invoice" in type_names
    assert "Book" in type_names
    assert "Employee" in type_names
