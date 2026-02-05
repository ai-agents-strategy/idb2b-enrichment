import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_create_project():
    """Test project creation"""
    project_data = {
        "name": "Test Project",
        "description": "A test project",
        "created_by": "test_user"
    }

    response = client.post("/api/v1/projects/", json=project_data)

    assert response.status_code == 200
    data = response.json()
    assert data["name"] == project_data["name"]
    assert data["description"] == project_data["description"]
    assert "id" in data

def test_list_projects():
    """Test listing projects"""
    response = client.get("/api/v1/projects/")

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)

def test_get_project():
    """Test getting a specific project"""
    # First create a project
    project_data = {
        "name": "Test Project for Get",
        "description": "A test project for getting",
        "created_by": "test_user"
    }

    create_response = client.post("/api/v1/projects/", json=project_data)
    project_id = create_response.json()["id"]

    # Then get it
    response = client.get(f"/api/v1/projects/{project_id}")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == project_id
    assert data["name"] == project_data["name"]