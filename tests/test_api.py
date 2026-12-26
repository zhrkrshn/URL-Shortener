import pytest

from app import create_app
from app.models import db


@pytest.fixture
def client():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
    with app.test_client() as client:
        yield client
    with app.app_context():
        db.drop_all()


def create(client, url="https://www.example.com/some/long/url"):
    return client.post("/shorten", json={"url": url})


def test_create_returns_201(client):
    resp = create(client)
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["url"] == "https://www.example.com/some/long/url"
    assert len(body["shortCode"]) == 6
    assert set(body) == {"id", "url", "shortCode", "createdAt", "updatedAt"}


@pytest.mark.parametrize("payload", [None, {}, {"url": ""}, {"url": "not a url"}, {"url": "ftp://x.com"}, {"url": 5}])
def test_create_rejects_bad_input(client, payload):
    resp = client.post("/shorten", json=payload) if payload is not None else client.post("/shorten", data="x")
    assert resp.status_code == 400


def test_retrieve_and_count(client):
    code = create(client).get_json()["shortCode"]
    for _ in range(3):
        resp = client.get(f"/shorten/{code}")
        assert resp.status_code == 200
        assert "accessCount" not in resp.get_json()
    stats = client.get(f"/shorten/{code}/stats").get_json()
    assert stats["accessCount"] == 3
    # Fetching stats doesn't count as an access.
    assert client.get(f"/shorten/{code}/stats").get_json()["accessCount"] == 3


def test_retrieve_missing(client):
    assert client.get("/shorten/nope00").status_code == 404
    assert client.get("/shorten/nope00/stats").status_code == 404


def test_update(client):
    code = create(client).get_json()["shortCode"]
    resp = client.put(f"/shorten/{code}", json={"url": "https://example.org/new"})
    assert resp.status_code == 200
    assert resp.get_json()["url"] == "https://example.org/new"
    assert resp.get_json()["shortCode"] == code
    assert client.put(f"/shorten/{code}", json={"url": "bad"}).status_code == 400
    assert client.put("/shorten/nope00", json={"url": "https://a.com"}).status_code == 404


def test_delete(client):
    code = create(client).get_json()["shortCode"]
    resp = client.delete(f"/shorten/{code}")
    assert resp.status_code == 204
    assert resp.data == b""
    assert client.get(f"/shorten/{code}").status_code == 404
    assert client.delete(f"/shorten/{code}").status_code == 404
