from datetime import date

import pytest
from fastapi.testclient import TestClient

from tracker.api import create_app
from tracker.cli import seed
from tracker.db import Database

NEW = {"company": "Nimbus", "position": "Stagiaire Python", "location": "Paris"}


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(db_path=tmp_path / "t.db", static_dir=tmp_path / "none"))


def test_create_list_get(client):
    created = client.post("/api/applications", json=NEW)
    assert created.status_code == 201
    body = created.json()
    assert body["status"] == "wishlist" and body["applied_on"] is None
    assert client.get(f"/api/applications/{body['id']}").json()["company"] == "Nimbus"
    assert [a["id"] for a in client.get("/api/applications").json()] == [body["id"]]


def test_status_change_records_history_and_applied_date(client):
    app_id = client.post("/api/applications", json=NEW).json()["id"]
    updated = client.patch(f"/api/applications/{app_id}", json={"status": "applied"}).json()
    assert updated["applied_on"] == date.today().isoformat()
    client.patch(f"/api/applications/{app_id}", json={"status": "interview"})
    client.patch(f"/api/applications/{app_id}", json={"notes": "RDV lundi"})  # no event
    history = client.get(f"/api/applications/{app_id}/events").json()
    assert [(e["from_status"], e["to_status"]) for e in history] == [
        (None, "wishlist"),
        ("wishlist", "applied"),
        ("applied", "interview"),
    ]


def test_partial_update_keeps_other_fields(client):
    app_id = client.post("/api/applications", json={**NEW, "notes": "à relancer"}).json()["id"]
    updated = client.patch(f"/api/applications/{app_id}", json={"location": "Lyon"}).json()
    assert updated["location"] == "Lyon" and updated["notes"] == "à relancer"


def test_filters(client):
    client.post("/api/applications", json=NEW)
    client.post("/api/applications", json={**NEW, "company": "Orbitale", "status": "applied"})
    assert [a["company"] for a in client.get("/api/applications?status=applied").json()] == [
        "Orbitale"
    ]
    assert len(client.get("/api/applications?q=nimb").json()) == 1


@pytest.mark.parametrize(
    "payload",
    [
        {"position": "x"},  # company missing
        {**NEW, "status": "hired"},  # unknown status
        {**NEW, "url": "not a url"},
        {**NEW, "company": ""},
    ],
)
def test_validation(client, payload):
    assert client.post("/api/applications", json=payload).status_code == 422


def test_sql_injection_is_harmless(client):
    client.post("/api/applications", json=NEW)
    assert client.get("/api/applications", params={"q": "' OR 1=1 --"}).json() == []
    assert len(client.get("/api/applications").json()) == 1


def test_delete_and_404(client):
    app_id = client.post("/api/applications", json=NEW).json()["id"]
    assert client.delete(f"/api/applications/{app_id}").status_code == 204
    assert client.delete(f"/api/applications/{app_id}").status_code == 404
    assert client.get(f"/api/applications/{app_id}").status_code == 404
    assert client.get(f"/api/applications/{app_id}/events").status_code == 404


def test_stats_use_history(tmp_path):
    db_path = tmp_path / "s.db"
    seed(Database(db_path))
    stats = TestClient(create_app(db_path=db_path)).get("/api/stats").json()
    assert stats["total"] == 5
    assert stats["by_status"] == {
        "wishlist": 1,
        "applied": 2,
        "interview": 1,
        "offer": 0,
        "rejected": 1,
    }
    assert stats["applied"] == 4
    assert stats["response_rate"] == 0.5  # interview + rejected out of 4 sent
    # The rejected application had reached an interview first.
    assert stats["interview_rate"] == 0.5


def test_match_endpoint(client):
    result = client.post(
        "/api/match", json={"cv_text": "Python, Docker", "offer_text": "Python, SQL"}
    ).json()
    assert result["matched"] == ["Python"] and result["missing"] == ["SQL"]


def test_advice_disabled_by_default(client):
    response = client.post("/api/advice", json={"cv_text": "Python", "offer_text": "Python"})
    assert response.status_code == 503


def test_advice_with_an_advisor(tmp_path):
    class FakeAdvisor:
        def advise(self, cv_text, offer_text, result):
            return f"score {result.score}"

    client = TestClient(create_app(db_path=tmp_path / "a.db", advisor=FakeAdvisor()))
    body = client.post("/api/advice", json={"cv_text": "Python", "offer_text": "Python"}).json()
    assert body["advice"] == "score 100" and body["match"]["score"] == 100


def test_serves_the_frontend_build(tmp_path):
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<h1>app</h1>")
    client = TestClient(create_app(db_path=tmp_path / "f.db", static_dir=dist))
    assert client.get("/").text == "<h1>app</h1>"
    assert client.get("/api/health").json()["status"] == "ok"
