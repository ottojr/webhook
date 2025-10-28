import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.security import token_validator, api_key_validator

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_webhook_unauthorized():
    response = client.post("/webhook/pedidos", json={})
    assert response.status_code == 401

def test_webhook_invalid_token():
    headers = {"Authorization": "Bearer invalid-token"}
    response = client.post("/webhook/pedidos", json={}, headers=headers)
    assert response.status_code == 401

def test_token_validator():
    assert token_validator.verify_token("invalid-token") == False

def test_api_key_validator():
    assert api_key_validator.verify_api_key("invalid-key") == False

def test_webhook_missing_data():
    headers = {"X-API-Key": "test-key"}
    response = client.post("/webhook/pedidos", json={}, headers=headers)
    assert response.status_code == 422  # Validation error