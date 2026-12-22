from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app import database
from app.main import app


def create_event(client: TestClient, category_id: int) -> int:
    start = datetime.now(timezone.utc) + timedelta(days=5)
    response = client.post(
        "/api/events",
        json={
            "name": "Build for Good",
            "category_id": category_id,
            "venue": "Online",
            "starts_at": start.isoformat(),
            "ends_at": (start + timedelta(days=1)).isoformat(),
            "description": "A weekend of creative projects.",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_registration_team_submission_and_judging_flow(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE_PATH", tmp_path / "test.db")
    with TestClient(app) as client:
        categories = client.get("/api/categories").json()
        event_id = create_event(client, categories[0]["id"])

        team = client.post(
            "/api/teams",
            json={"event_id": event_id, "category_id": categories[0]["id"], "name": "Green Sparks"},
        )
        assert team.status_code == 201
        team_id = team.json()["id"]

        session_start = datetime.now(timezone.utc) + timedelta(days=5, hours=1)
        schedule_item = client.post(
            "/api/schedule",
            json={
                "event_id": event_id,
                "title": "Opening keynote",
                "starts_at": session_start.isoformat(),
                "ends_at": (session_start + timedelta(hours=1)).isoformat(),
                "location": "Main stage",
                "description": "Welcome and kickoff.",
            },
        )
        assert schedule_item.status_code == 201
        assert client.get(f"/api/schedule?event_id={event_id}").json()[0]["title"] == "Opening keynote"

        registration = {
            "event_id": event_id,
            "full_name": "Ari Chen",
            "email": "ARI@example.com",
            "institution": "North Campus",
            "team_id": team_id,
        }
        assert client.post("/api/participants", json=registration).status_code == 201
        duplicate = client.post("/api/participants", json=registration)
        assert duplicate.status_code == 409

        submission = client.post(
            "/api/submissions",
            json={
                "team_id": team_id,
                "title": "Solar Neighbors",
                "summary": "A simple way to share community solar power.",
                "project_url": "https://example.com/demo",
            },
        )
        assert submission.status_code == 201
        submission_id = submission.json()["id"]
        evaluation = client.patch(
            f"/api/submissions/{submission_id}/evaluation",
            json={"score": 92.5, "judge_notes": "Clear impact and a strong demo."},
        )
        assert evaluation.status_code == 200
        assert evaluation.json()["score"] == 92.5

        dashboard = client.get("/api/dashboard").json()
        assert dashboard["counts"] == {
            "events": 1, "participants": 1, "teams": 1, "submissions": 1,
        }
        assert dashboard["leaderboard"][0]["title"] == "Solar Neighbors"


def test_rejects_invalid_event_dates_and_cross_event_team(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE_PATH", tmp_path / "test.db")
    with TestClient(app) as client:
        category_id = client.get("/api/categories").json()[0]["id"]
        start = datetime.now(timezone.utc) + timedelta(days=5)
        invalid_event = client.post(
            "/api/events",
            json={
                "name": "Date Check",
                "category_id": category_id,
                "venue": "Online",
                "starts_at": start.isoformat(),
                "ends_at": start.isoformat(),
                "description": "",
            },
        )
        assert invalid_event.status_code == 422

        event_one = create_event(client, category_id)
        team = client.post(
            "/api/teams",
            json={"event_id": event_one, "category_id": category_id, "name": "One Team"},
        ).json()
        event_two_response = client.post(
            "/api/events",
            json={
                "name": "Build Another",
                "category_id": category_id,
                "venue": "Online",
                "starts_at": (start + timedelta(days=10)).isoformat(),
                "ends_at": (start + timedelta(days=11)).isoformat(),
                "description": "",
            },
        )
        event_two = event_two_response.json()["id"]
        registration = client.post(
            "/api/participants",
            json={
                "event_id": event_two,
                "full_name": "Sam Lee",
                "email": "sam@example.com",
                "team_id": team["id"],
            },
        )
        assert registration.status_code == 422
