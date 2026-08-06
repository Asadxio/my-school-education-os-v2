import pytest
import uuid
from fastapi.testclient import TestClient
from src.main import app
from src.shared.events.outbox import SessionLocal
from src.shared.auth.tenant import TenantContext, UserContext

client = TestClient(app)
TEST_TENANT = "test_tenant_ai"
TEST_USER = "test_user_ai"

@pytest.fixture(autouse=True)
def setup_contexts():
    TenantContext.set_tenant_id(TEST_TENANT)
    UserContext.set_user_id(TEST_USER)
    yield
    TenantContext.set_tenant_id(None)
    UserContext.set_user_id(None)

def test_ai_prediction_flow():
    # 1. Create Student Prediction
    dto = {
        "student_id": 1001,
        "churn_probability": 0.15,
        "academic_score_prediction": 88.5
    }
    res = client.post("/api/v1/ai/predictions", json=dto)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["student_id"] == 1001
    assert data["churn_probability"] == 0.15
    assert data["academic_score_prediction"] == 88.5

    # 2. Get Student Predictions
    res_get = client.get("/api/v1/ai/predictions/1001")
    assert res_get.status_code == 200
    predictions = res_get.json()
    assert len(predictions) >= 1
    assert predictions[0]["student_id"] == 1001

def test_ai_prediction_not_found():
    res_get = client.get("/api/v1/ai/predictions/99999999")
    assert res_get.status_code == 404
