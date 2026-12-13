import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import os
import sys

# Ensure app is importable
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.main import app
from app.database import Base, get_db

from sqlalchemy.pool import StaticPool

# Shared in-memory SQLite so all connections see the same tables
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "ContribBase" in data["service"]


def test_create_and_list_contribution():
    payload = {
        "title": "Momentum Gapper Setup",
        "content": "Look for low-float stocks with high relative volume and news catalyst before 9:30am. Risk 1% max.",
        "category": "trading",
        "contributor": "trader_one",
    }
    create_res = client.post("/api/contributions", json=payload)
    assert create_res.status_code == 201
    created = create_res.json()
    assert created["title"] == payload["title"]
    assert created["upvotes"] == 0
    assert created["contributor"] == "trader_one"

    list_res = client.get("/api/contributions")
    assert list_res.status_code == 200
    items = list_res.json()
    assert len(items) >= 1
    assert any(i["title"] == "Momentum Gapper Setup" for i in items)


def test_upvote():
    # Create
    payload = {
        "title": "Useful Prompt Pattern",
        "content": "Always include verification steps and edge cases when asking an AI to generate production code.",
        "category": "prompts",
    }
    create_res = client.post("/api/contributions", json=payload)
    assert create_res.status_code == 201
    cid = create_res.json()["id"]

    # Upvote twice
    for _ in range(2):
        up_res = client.post(f"/api/contributions/{cid}/upvote")
        assert up_res.status_code == 200

    final = client.get(f"/api/contributions/{cid}").json()
    assert final["upvotes"] == 2


def test_search_and_sort():
    client.post("/api/contributions", json={
        "title": "Alpha Strategy",
        "content": "High relative volume breakout on low float.",
        "category": "trading",
    })
    client.post("/api/contributions", json={
        "title": "Beta Workflow",
        "content": "Daily review of community contributions.",
        "category": "productivity",
    })

    search_res = client.get("/api/contributions?search=volume")
    assert search_res.status_code == 200
    results = search_res.json()
    assert len(results) >= 1
    assert "volume" in results[0]["content"].lower() or "volume" in results[0]["title"].lower()


def test_stats():
    client.post("/api/contributions", json={
        "title": "Test Entry",
        "content": "This is a test contribution to verify stats.",
        "category": "testing",
    })
    stats = client.get("/api/stats").json()
    assert stats["total_contributions"] >= 1
    assert "moat_strength" in stats
    assert stats["moat_strength"] >= 10


def test_validation_rejects_short_content():
    payload = {
        "title": "Hi",
        "content": "short",
        "category": "x",
    }
    res = client.post("/api/contributions", json=payload)
    assert res.status_code == 422  # validation error


def test_not_found():
    res = client.get("/api/contributions/99999")
    assert res.status_code == 404
