import os,sys
os.environ["DATABASE_URL"]="sqlite:///./test-cinemind.db"
os.environ["TMDB_API_KEY"]=""  # deterministic: TMDB tests opt in via monkeypatch
sys.path.insert(0,os.path.join(os.path.dirname(__file__),".."))
import pytest
from fastapi.testclient import TestClient
from app.main import app
@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c: yield c
@pytest.fixture(scope="session")
def auth(client):
    r=client.post("/api/auth/login",json={"email":"admin@cinemind.ai","password":"demo1234"})
    assert r.status_code==200
    return {"Authorization":f"Bearer {r.json()['token']}"}
