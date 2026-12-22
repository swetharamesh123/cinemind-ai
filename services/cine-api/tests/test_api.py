def test_health(client):
    r=client.get("/health"); assert r.status_code==200
    assert r.json()["catalogue_size"]>=120 and len(r.json()["agents"])==6
def test_movies_and_detail(client):
    r=client.get("/api/movies",params={"language":"Malayalam"})
    assert r.status_code==200 and r.json()["total"]>=5
    d=client.get("/api/movies/interstellar")
    assert d.status_code==200 and len(d.json()["similar"])==8
def test_onboarding_feedback_profile(client):
    r=client.post("/api/profile/onboarding",json={"guest_id":"test-guest-1","picks":["inception","interstellar"],"genres":["Sci-Fi"],"moods":["mind-bending"]})
    assert r.status_code==200
    assert any(p["name"]=="Sci-Fi" for p in r.json()["top_preferences"]["genres"])
    f=client.post("/api/feedback",json={"guest_id":"test-guest-1","movie_id":"coco","action":"watchlist"})
    assert "coco" in f.json()["watchlist"]
    w=client.get("/api/watchlist",params={"guest_id":"test-guest-1"})
    assert w.json()["movies"][0]["id"]=="coco"
def test_recommend_and_stream(client):
    r=client.post("/api/recommend",json={"guest_id":"test-guest-2","query":"like Interstellar but shorter"})
    assert r.status_code==200 and all(m["runtime_min"]<=120 for m in r.json()["results"])
    s=client.post("/api/recommend/stream",json={"guest_id":"test-guest-2","query":"funny Malayalam movie"})
    assert s.status_code==200 and "event: agent" in s.text and "event: final" in s.text
def test_group_endpoint(client):
    r=client.post("/api/group",json={"guest_id":"test-guest-3","persona_ids":["action-fan","comedy-lover"],"query":"movie night with friends"})
    assert r.status_code==200 and len(r.json()["group_members"])==3
    assert all(len(m["per_person_fit"])==3 for m in r.json()["results"])
def test_auth_and_evals(client,auth):
    assert client.get("/api/traces").status_code==401
    r=client.post("/api/evals/run",headers=auth)
    assert r.status_code==200 and r.json()["total"]>=30 and r.json()["pass_rate"]>=0.85
    assert client.get("/api/metrics/summary",headers=auth).status_code==200
def test_tmdb_not_connected(client):
    r=client.get("/api/tmdb/search",params={"q":"Dune"})
    assert r.status_code==200 and r.json()["connected"] is False
