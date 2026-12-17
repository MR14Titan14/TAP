import pytest
from fastapi.testclient import TestClient

from app.database import Base, SessionLocal, engine
from app.main import app
from app.models import Track


@pytest.fixture()
def client():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        db.query(Track).delete()
        db.add_all(
            [
                Track(
                    title="Alpha Beat",
                    artist="Artist A",
                    album="Album A",
                    genre="Electronic",
                    rating=4,
                    notes="Тестовый трек 1",
                    file_path="alpha.wav",
                    duration_sec=120,
                ),
                Track(
                    title="Gamma Wave",
                    artist="Artist G",
                    album="Album G",
                    genre="Synthwave",
                    rating=5,
                    notes="Тестовый трек 2",
                    file_path="gamma.wav",
                    duration_sec=240,
                ),
                Track(
                    title="Beta Chill",
                    artist="Artist B",
                    album="Album B",
                    genre="Lo-Fi",
                    rating=3,
                    notes="Тестовый трек 3",
                    file_path="beta.wav",
                    duration_sec=90,
                ),
            ]
        )
        db.commit()
    finally:
        db.close()

    with TestClient(app) as tc:
        yield tc


def test_health_endpoint(client: TestClient):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert "env" in body


def test_default_list_and_total_duration(client: TestClient):
    resp = client.get("/")
    assert resp.status_code == 200
    html = resp.text
    assert "Показано: <b>3</b> из <b>3</b>" in html
    assert "Общая длительность: <b>450</b> сек" in html
    assert "CI/CD:" in html


def test_sort_by_title_and_duration(client: TestClient):
    resp_title = client.get("/", params={"sort": "title_asc"})
    assert resp_title.status_code == 200
    h1 = resp_title.text
    assert h1.index("Alpha Beat") < h1.index("Beta Chill") < h1.index("Gamma Wave")

    resp_dur_desc = client.get("/", params={"sort": "duration_desc"})
    assert resp_dur_desc.status_code == 200
    h2 = resp_dur_desc.text
    assert h2.index("Gamma Wave") < h2.index("Alpha Beat") < h2.index("Beta Chill")

    resp_dur_asc = client.get("/", params={"sort": "duration_asc"})
    assert resp_dur_asc.status_code == 200
    h3 = resp_dur_asc.text
    assert h3.index("Beta Chill") < h3.index("Alpha Beat") < h3.index("Gamma Wave")


def test_filter_genre_updates_duration(client: TestClient):
    resp = client.get("/", params={"genre": "Synthwave"})
    assert resp.status_code == 200
    html = resp.text
    assert "Показано: <b>1</b> из <b>3</b>" in html
    assert "Общая длительность: <b>240</b> сек" in html
    assert "Gamma Wave" in html
    assert "Alpha Beat" not in html


def test_empty_filter_zero_duration(client: TestClient):
    resp = client.get("/", params={"genre": "Classical"})
    assert resp.status_code == 200
    html = resp.text
    assert "Показано: <b>0</b> из <b>3</b>" in html
    assert "Общая длительность: <b>0</b> сек" in html
    assert "По заданным фильтрам треки не найдены." in html
