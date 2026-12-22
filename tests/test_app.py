import copy

import pytest
from fastapi.testclient import TestClient

from src.app import activities, app


@pytest.fixture(autouse=True)
def restore_activities():
    original = copy.deepcopy(activities)
    yield
    activities.clear()
    activities.update(original)


@pytest.fixture
def client():
    return TestClient(app)


def test_root_redirects_to_static_app(client):
    response = client.get("/", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"


def test_get_activities(client):
    response = client.get("/activities")

    assert response.status_code == 200
    assert "Chess Club" in response.json()


def test_signup_adds_student(client):
    response = client.post(
        "/activities/Soccer Team/signup",
        params={"email": "student@mergington.edu"},
    )

    assert response.status_code == 200
    assert "student@mergington.edu" in activities["Soccer Team"]["participants"]


def test_signup_rejects_duplicate_student(client):
    email = "duplicate@mergington.edu"
    activities["Soccer Team"]["participants"].append(email)

    response = client.post(
        "/activities/Soccer Team/signup",
        params={"email": email},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Student already signed up for this activity"


def test_unregister_removes_student(client):
    email = "student@mergington.edu"
    activities["Soccer Team"]["participants"].append(email)

    response = client.delete(
        "/activities/Soccer Team/participants",
        params={"email": email},
    )

    assert response.status_code == 200
    assert email not in activities["Soccer Team"]["participants"]


@pytest.mark.parametrize(
    ("method", "path", "params"),
    [
        ("post", "/activities/Unknown/signup", {"email": "student@mergington.edu"}),
        ("delete", "/activities/Unknown/participants", {"email": "student@mergington.edu"}),
        ("delete", "/activities/Soccer Team/participants", {"email": "missing@mergington.edu"}),
    ],
)
def test_missing_activity_or_registration_returns_error(client, method, path, params):
    response = getattr(client, method)(path, params=params)

    assert response.status_code == 404
