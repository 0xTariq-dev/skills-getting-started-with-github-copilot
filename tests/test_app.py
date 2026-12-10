from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

import src.app as app_module


@pytest.fixture
def client(monkeypatch):
    isolated_activities = deepcopy(app_module.activities)
    monkeypatch.setattr(app_module, "activities", isolated_activities)

    with TestClient(app_module.app) as test_client:
        yield test_client, isolated_activities


def test_activity_listing(client):
    # Arrange
    test_client, isolated_activities = client

    # Act
    response = test_client.get("/activities")

    # Assert
    assert response.status_code == 200
    assert response.json() == isolated_activities


def test_successful_signup(client):
    # Arrange
    test_client, isolated_activities = client
    activity_name = "Chess Club"
    email = "new.student@example.com"

    # Act
    response = test_client.post(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 200
    assert response.json() == {
        "message": f"Signed up {email} for {activity_name}"
    }
    assert email in isolated_activities[activity_name]["participants"]


def test_duplicate_signup(client):
    # Arrange
    test_client, isolated_activities = client
    activity_name = "Chess Club"
    email = isolated_activities[activity_name]["participants"][0]
    original_participants = list(
        isolated_activities[activity_name]["participants"]
    )

    # Act
    response = test_client.post(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 400
    assert response.json() == {"detail": "Student is already signed up"}
    assert (
        isolated_activities[activity_name]["participants"]
        == original_participants
    )


def test_successful_unregister(client):
    # Arrange
    test_client, isolated_activities = client
    activity_name = "Chess Club"
    email = isolated_activities[activity_name]["participants"][0]

    # Act
    response = test_client.delete(
        f"/activities/{activity_name}/unregister",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 200
    assert response.json() == {
        "message": f"Unregistered {email} from {activity_name}"
    }
    assert email not in isolated_activities[activity_name]["participants"]


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("post", "/activities/Missing Activity/signup"),
        ("delete", "/activities/Missing Activity/unregister"),
    ],
)
def test_missing_activity(client, method, path):
    # Arrange
    test_client, _ = client
    email = "missing.activity@example.com"

    # Act
    response = test_client.request(method, path, params={"email": email})

    # Assert
    assert response.status_code == 404
    assert response.json() == {"detail": "Activity not found"}


def test_missing_participant(client):
    # Arrange
    test_client, isolated_activities = client
    activity_name = "Chess Club"
    email = "missing.participant@example.com"
    assert email not in isolated_activities[activity_name]["participants"]

    # Act
    response = test_client.delete(
        f"/activities/{activity_name}/unregister",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 404
    assert response.json() == {"detail": "Participant not found"}
