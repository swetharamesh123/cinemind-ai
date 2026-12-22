from __future__ import annotations
import json,logging
from contextlib import asynccontextmanager
from fastapi import Depends,FastAPI,HTTPException,Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel,Field
from sqlalchemy.orm import Session
from .auth import current_user,make_token,seed_admin,verify_password
from .catalog import MOVIES,BY_ID
from .config import settings
from .db import Base,engine,get_db
from .evals import run_evals
from .models import EvalRun,Feedback,Profile,Run,User
from . import tmdb
from .pipeline import run_pipeline,similar_movies,AGENTS
from .taste import PERSONAS,apply_feedback,empty_profile,persona_profile,profile_from_picks,top_preferences
logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(name)s %(message)s")
log=logging.getLogger("cinemind")
@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    from .db import SessionLocal
    db=SessionLocal()
    try: seed_admin(db)
    finally: db.close()
    yield
app=FastAPI(title="CineMind — Agentic Movie Companion API",version="1.0.0",lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=settings.cors_origins,allow_credentials=True,
                   allow_methods=["*"],allow_headers=["*"])
class LoginIn(BaseModel): email:str; password:str
class OnboardingIn(BaseModel):
    guest_id:str; picks:list[str]=[]; genres:list[str]=[]; moods:list[str]=[]
class FeedbackIn(BaseModel): guest_id:str; movie_id:str; action:str
class RecommendIn(BaseModel):
    guest_id:str="guest"; query:str; limit:int=Field(default=10,ge=1,le=20); family_mode:bool=False
class GroupIn(BaseModel):
    guest_id:str="guest"; persona_ids:list[str]=[]; query:str="a great movie for movie night"; limit:int=10
def get_or_create_profile(db,guest_id):
    p=db.query(Profile).filter(Profile.guest_id==guest_id).first()
    if not p:
        p=Profile(guest_id=guest_id,weights=json.dumps(empty_profile()),picks="[]")
        db.add(p); db.commit(); db.refresh(p)
    return p
def profile_payload(db,p):
    fb=db.query(Feedback).filter(Feedback.profile_id==p.id).order_by(Feedback.id.desc()).all()
    latest={}
    for f in fb: latest.setdefault(f.movie_id,f.action)
    weights=json.loads(p.weights or "{}")
    return {"guest_id":p.guest_id,"weights":weights,"top_preferences":top_preferences(weights),
            "picks":json.loads(p.picks or "[]"),
            "liked":[m for m,a in latest.items() if a=="like"],
            "disliked":[m for m,a in latest.items() if a=="dislike"],
            "watched":[m for m,a in latest.items() if a=="watched"],
            "watchlist":[m for m,a in latest.items() if a=="watchlist"]}
@app.get("/health")
def health():
    return {"status":"ok","service":"cinemind-cine-api","provider":settings.provider,
            "model":settings.openai_model if not settings.demo_mode else "mock-agent-v1 (demo mode)",
            "demo_mode":settings.demo_mode,"agents":AGENTS,"catalogue_size":len(MOVIES)}
@app.get("/api/settings/status")
def status():
    return {"provider":settings.provider,"demo_mode":settings.demo_mode,
            "model":settings.openai_model if not settings.demo_mode else "mock-agent-v1 (demo mode)",
            "tmdb_connected":bool(settings.tmdb_api_key),"catalogue_size":len(MOVIES),
            "agents":AGENTS,"demo_data":True}
@app.post("/api/auth/login")
def login(body:LoginIn,db:Session=Depends(get_db)):
    user=db.query(User).filter(User.email==body.email).first()
    if not user or not verify_password(body.password,user.password_hash):
        raise HTTPException(401,"Invalid email or password")
    return {"token":make_token(user),"email":user.email}
@app.get("/api/auth/me")
def me(user:User=Depends(current_user)): return {"email":user.email}
@app.get("/api/movies")
def movies(search:str="",genre:str="",language:str="",limit:int=Query(default=60,le=200)):
    out=MOVIES
    if search: out=[m for m in out if search.lower() in m["title"].lower()]
    if genre: out=[m for m in out if genre in m["genres"]]
    if language: out=[m for m in out if m["language"]==language]
    return {"movies":out[:limit],"total":len(out),"demo_data":True,
            "genres":sorted({g for m in MOVIES for g in m["genres"]}),
            "languages":sorted({m["language"] for m in MOVIES}),
            "moods":sorted({x for m in MOVIES for x in m["moods"]})}
@app.get("/api/movies/{movie_id}")
def movie_detail(movie_id:str):
    m=BY_ID.get(movie_id)
    if not m: raise HTTPException(404,"Movie not found")
    return {"movie":m,"similar":similar_movies(movie_id,8)}
@app.get("/api/profile")
def get_profile(guest_id:str,db:Session=Depends(get_db)):
    return profile_payload(db,get_or_create_profile(db,guest_id))
@app.post("/api/profile/onboarding")
def onboarding(body:OnboardingIn,db:Session=Depends(get_db)):
    p=get_or_create_profile(db,body.guest_id)
    p.weights=json.dumps(profile_from_picks(body.picks,body.genres,body.moods))
    p.picks=json.dumps(body.picks); db.commit()
    return profile_payload(db,p)
@app.post("/api/feedback")
def feedback(body:FeedbackIn,db:Session=Depends(get_db)):
    if body.movie_id not in BY_ID: raise HTTPException(404,"Movie not found")
    if body.action not in {"like","dislike","watched","watchlist","unwatchlist"}:
        raise HTTPException(422,"Unknown action")
    p=get_or_create_profile(db,body.guest_id)
    db.add(Feedback(profile_id=p.id,movie_id=body.movie_id,action=body.action))
    p.weights=json.dumps(apply_feedback(json.loads(p.weights or "{}"),body.movie_id,body.action))
    db.commit()
    return profile_payload(db,p)
@app.get("/api/watchlist")
def watchlist(guest_id:str,db:Session=Depends(get_db)):
    payload=profile_payload(db,get_or_create_profile(db,guest_id))
    return {"movies":[BY_ID[m] for m in payload["watchlist"] if m in BY_ID]}
@app.get("/api/history")
def history(guest_id:str,db:Session=Depends(get_db)):
    runs=db.query(Run).filter(Run.guest_id==guest_id).order_by(Run.id.desc()).limit(30).all()
    payload=profile_payload(db,get_or_create_profile(db,guest_id))
    return {"runs":[{"id":r.id,"query":r.query,"result_ids":json.loads(r.result_ids or "[]"),
                     "latency_ms":r.latency_ms,"created_at":r.created_at.isoformat() if r.created_at else None} for r in runs],
            "feedback":payload}
def _recommend(db,body:RecommendIn):
    p=get_or_create_profile(db,body.guest_id)
    payload=profile_payload(db,p)
    excluded=set(payload["watched"])|set(payload["disliked"])
    result=run_pipeline(body.query,weights=payload["weights"],excluded_ids=excluded,
                        liked_ids=payload["liked"]+payload["picks"],limit=body.limit,family_mode=body.family_mode)
    run=Run(guest_id=body.guest_id,query=body.query,
            result_ids=json.dumps([m["id"] for m in result["results"]]),
            trace=json.dumps(result["trace"]),latency_ms=result["latency_ms"],provider=result["provider"])
    db.add(run); db.commit(); db.refresh(run)
    result["run_id"]=run.id
    return result
@app.post("/api/recommend")
def recommend(body:RecommendIn,db:Session=Depends(get_db)):
    return _recommend(db,body)
@app.post("/api/recommend/stream")
def recommend_stream(body:RecommendIn,db:Session=Depends(get_db)):
    result=_recommend(db,body)
    def gen():
        for event in result["trace"]:
            yield f"event: agent\ndata: {json.dumps(event)}\n\n"
        yield f"event: final\ndata: {json.dumps(result)}\n\n"
    return StreamingResponse(gen(),media_type="text/event-stream")
@app.get("/api/personas")
def personas():
    return {"personas":[{"id":pid,"name":p["name"],"picks":p["picks"],"genres":p["genres"],"moods":p["moods"]}
                         for pid,p in PERSONAS.items()]}
@app.post("/api/group")
def group(body:GroupIn,db:Session=Depends(get_db)):
    p=get_or_create_profile(db,body.guest_id)
    payload=profile_payload(db,p)
    profiles=[payload["weights"]]; names=["You"]
    for pid in body.persona_ids[:3]:
        if pid not in PERSONAS: raise HTTPException(422,f"Unknown persona {pid}")
        profiles.append(persona_profile(pid)); names.append(PERSONAS[pid]["name"])
    result=run_pipeline(body.query,weights=payload["weights"],
                        excluded_ids=set(payload["watched"])|set(payload["disliked"]),
                        liked_ids=payload["liked"],limit=body.limit,group_profiles=profiles)
    result["group_members"]=names
    run=Run(guest_id=body.guest_id,query="[group] "+body.query,
            result_ids=json.dumps([m["id"] for m in result["results"]]),
            trace=json.dumps(result["trace"]),latency_ms=result["latency_ms"],provider=result["provider"])
    db.add(run); db.commit()
    return result
@app.get("/api/traces")
def traces(db:Session=Depends(get_db),user:User=Depends(current_user)):
    runs=db.query(Run).order_by(Run.id.desc()).limit(50).all()
    return {"traces":[{"id":r.id,"guest_id":r.guest_id,"query":r.query,
                        "result_ids":json.loads(r.result_ids or "[]"),"trace":json.loads(r.trace or "[]"),
                        "latency_ms":r.latency_ms,"provider":r.provider,
                        "created_at":r.created_at.isoformat() if r.created_at else None} for r in runs]}
@app.get("/api/metrics/summary")
def metrics(db:Session=Depends(get_db),user:User=Depends(current_user)):
    runs=db.query(Run).all()
    return {"total_runs":len(runs),
            "avg_latency_ms":round(sum(r.latency_ms for r in runs)/len(runs),2) if runs else 0,
            "profiles":db.query(Profile).count(),"feedback_events":db.query(Feedback).count(),
            "catalogue_size":len(MOVIES)}
@app.post("/api/evals/run")
def evals_run(db:Session=Depends(get_db),user:User=Depends(current_user)):
    summary=run_evals()
    db.add(EvalRun(summary=json.dumps(summary))); db.commit()
    return summary
@app.get("/api/evals/latest")
def evals_latest(db:Session=Depends(get_db),user:User=Depends(current_user)):
    row=db.query(EvalRun).order_by(EvalRun.id.desc()).first()
    return json.loads(row.summary) if row else {"total":0,"passed":0,"pass_rate":0,"results":[],"by_category":{}}
@app.get("/api/tmdb/home")
def tmdb_home():
    return tmdb.home_rows()
@app.get("/api/tmdb/search")
def tmdb_search(q:str):
    """Live TMDB search (normalized). connected:false when no key is set."""
    return tmdb.search_movies(q)
@app.get("/api/tmdb/enrich")
def tmdb_enrich(title:str,year:int|None=None):
    """Real poster/overview/rating + India where-to-watch for a title."""
    return tmdb.enrich_movie(title,year)
@app.get("/api/movies/{movie_id}/enrich")
def movie_enrich(movie_id:str):
    """TMDB enrichment for a catalogue movie (matched by title + year)."""
    m=BY_ID.get(movie_id)
    if not m: raise HTTPException(404,"Movie not found")
    return tmdb.enrich_movie(m["title"],m["year"])
