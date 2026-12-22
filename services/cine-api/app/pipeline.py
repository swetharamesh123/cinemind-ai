"""6-agent recommendation pipeline: Intent -> Taste -> Retrieval -> Ranking -> Explainer -> Critic.
Deterministic zero-key mode; optional OpenAI-compatible intent/explanation enrichment when a key is set.
"""
from __future__ import annotations
import json,time
from .catalog import MOVIES,BY_ID
from .embeddings import TfidfIndex
from .intent import parse_intent
from .taste import taste_fit,top_preferences,era_of
from .config import settings
INDEX=TfidfIndex(MOVIES)
AGENTS=["Intent","Taste","Retrieval","Ranking","Explainer","Critic"]

def _event(name,summary,detail=None,started=None):
    return {"agent":name,"status":"done","summary":summary,"detail":detail or {},
            "latency_ms":round((time.time()-started)*1000,2) if started else 0}

def constraint_violations(movie,intent,excluded_ids):
    v=[]
    if movie["id"] in excluded_ids: v.append("already watched/disliked")
    if intent.get("max_runtime") and movie["runtime_min"]>intent["max_runtime"]: v.append(f"runtime {movie['runtime_min']}m > {intent['max_runtime']}m")
    if intent.get("min_runtime") and movie["runtime_min"]<intent["min_runtime"]: v.append("shorter than requested")
    if intent.get("languages") and movie["language"] not in intent["languages"]: v.append(f"language {movie['language']} not requested")
    if intent.get("min_rating") and movie["rating"]<intent["min_rating"]: v.append(f"rating {movie['rating']} below floor")
    if any(g in movie["genres"] for g in intent.get("avoid_genres",[])): v.append("avoided genre")
    if any(m in movie["moods"] for m in intent.get("avoid_moods",[])): v.append("avoided mood")
    if intent.get("family_mode") and not movie["family_safe"]: v.append("not family-safe")
    if intent.get("era"):
        era=intent["era"]
        if era>=2020:
            if movie["year"]<2020: v.append("not recent")
        elif not (era<=movie["year"]<era+10): v.append(f"not from the {era}s")
    if intent.get("reference_id")==movie["id"]: v.append("is the reference movie itself")
    return v

def _semantic_score(movie,intent,query_vec):
    vec=INDEX.vectors[INDEX.by_id[movie["id"]]]
    score=INDEX.cosine(query_vec,vec)
    if intent.get("reference_id"):
        score=max(score,INDEX.similarity(movie["id"],intent["reference_id"])*0.95)
    # explicit mood/genre hits boost semantic relevance
    hits=sum(1 for m in intent.get("moods",[]) if m in movie["moods"])
    ghits=sum(1 for g in intent.get("genres",[]) if g in movie["genres"])
    score+=0.08*hits+0.08*ghits
    return min(1.0,score)

def explain(movie,intent,weights,liked_titles):
    reasons=[]
    mood_hits=[m for m in intent.get("moods",[]) if m in movie["moods"]]
    if mood_hits: reasons.append(f"matches the {', '.join(mood_hits)} mood you asked for")
    genre_hits=[g for g in intent.get("genres",[]) if g in movie["genres"]]
    if genre_hits: reasons.append(f"it's a {'/'.join(genre_hits)} film")
    if intent.get("reference_title"):
        sim=INDEX.similarity(movie["id"],intent["reference_id"])
        reasons.append(f"shares themes/mood with {intent['reference_title']} (similarity {sim:.2f})")
    if intent.get("max_runtime") and movie["runtime_min"]<=intent["max_runtime"]:
        reasons.append(f"runs {movie['runtime_min']} minutes, inside your {intent['max_runtime']}-minute limit")
    top=top_preferences(weights,3)
    loved_genres=[p["name"] for p in top.get("genres",[]) if p["name"] in movie["genres"]]
    if loved_genres: reasons.append(f"fits your taste for {'/'.join(loved_genres)}")
    if liked_titles:
        best=max(liked_titles,key=lambda t:INDEX.similarity(movie["id"],t[0]),default=None)
        if best and INDEX.similarity(movie["id"],best[0])>0.15:
            reasons.append(f"close to {best[1]}, which you liked")
    reasons.append(f"rated {movie['rating']}/10 · {movie['language']} · {movie['year']}")
    return "Why this fits: "+", ".join(reasons)+"."

def run_pipeline(query,weights=None,excluded_ids=None,liked_ids=None,limit=10,family_mode=False,group_profiles=None):
    started_all=time.time(); events=[]
    weights=weights or {}; excluded_ids=set(excluded_ids or []); liked_ids=liked_ids or []
    # 1 Intent
    t=time.time(); intent=parse_intent(query,family_mode=family_mode)
    if intent.get("blocked"):
        events.append(_event("Intent","Request refused by guardrail",{"reason":intent["blocked"]},t))
        return {"blocked":intent["blocked"],"intent":intent,"results":[],"trace":events,
                "latency_ms":round((time.time()-started_all)*1000,2),"provider":settings.provider,"demo_mode":settings.demo_mode}
    events.append(_event("Intent",
        f"Occasion={intent['occasion']}, moods={intent['moods'] or 'any'}, genres={intent['genres'] or 'any'}"
        +(f", like {intent['reference_title']}" if intent["reference_title"] else "")
        +(f", ≤{intent['max_runtime']} min" if intent["max_runtime"] else ""),
        {"intent":{k:v for k,v in intent.items() if k!="query"}},t))
    # 2 Taste
    t=time.time(); top=top_preferences(weights)
    events.append(_event("Taste",
        "Loaded taste profile: "+(", ".join(p["name"] for p in top["genres"][:3]) or "no strong preferences yet — using quality + query match"),
        {"top_preferences":top,"excluded":len(excluded_ids)},t))
    # 3 Retrieval
    t=time.time()
    search_text=query+" "+" ".join(intent["moods"]+intent["genres"])
    if intent.get("reference_id"):
        ref=BY_ID[intent["reference_id"]]
        search_text+=" "+" ".join(ref["genres"]+ref["moods"]+ref["themes"])+" "+ref["synopsis"]
    qv=INDEX.embed_text(search_text)
    candidates=[]
    for movie in MOVIES:
        sem=_semantic_score(movie,intent,qv)
        candidates.append((sem,movie))
    candidates.sort(key=lambda x:-x[0])
    pool=candidates[:60]
    events.append(_event("Retrieval",
        f"Hybrid TF-IDF semantic search over {len(MOVIES)} demo movies; kept top {len(pool)} candidates",
        {"catalogue_size":len(MOVIES),"pool":len(pool),
         "top_candidate":pool[0][1]["title"] if pool else None},t))
    # 4 Ranking (MMR diversity)
    t=time.time()
    scored=[]
    for sem,movie in pool:
        fit=taste_fit(weights,movie)
        quality=(movie["rating"]-5)/5  # 0..~0.9
        group_fit=None
        if group_profiles:
            fits=[taste_fit(w,movie) for w in group_profiles]
            group_fit=min(fits)*0.6+ (sum(fits)/len(fits))*0.4  # consensus: worst-off matters most
            fit=group_fit
        constraint_bonus=0.0 if constraint_violations(movie,intent,set()) else 0.12
        base=0.42*sem+0.28*((fit+1)/2)+0.18*quality+constraint_bonus
        scored.append({"movie":movie,"semantic":round(sem,4),"taste_fit":round(fit,4),
                       "quality":round(quality,4),"base_score":round(base,4)})
    scored.sort(key=lambda x:-x["base_score"])
    selected=[]; ranked=[]
    for item in scored:
        penalty=0.0
        for sel in selected:
            penalty=max(penalty,INDEX.similarity(item["movie"]["id"],sel["movie"]["id"]))
        item=dict(item); item["diversity_penalty"]=round(penalty,4)
        item["score"]=round(item["base_score"]-0.18*penalty,4)
        ranked.append(item); selected.append(item)
    ranked.sort(key=lambda x:-x["score"])
    events.append(_event("Ranking",
        "Scored semantic + taste + quality + constraints, MMR diversity penalty applied",
        {"weights":{"semantic":0.42,"taste":0.28,"quality":0.18,"constraint_bonus":0.12,"diversity":0.18}},t))
    # 5 Explainer (on provisional top list)
    t=time.time()
    liked_titles=[(i,BY_ID[i]["title"]) for i in liked_ids if i in BY_ID]
    for item in ranked:
        item["explanation"]=explain(item["movie"],intent,weights,liked_titles)
        item["match_pct"]=max(42,min(98,int(round(48+item["score"]*72))))
    events.append(_event("Explainer","Wrote grounded why-this-fits explanations from catalogue fields only",{},t))
    # 6 Critic: enforce hard constraints, swap violators
    t=time.time(); final=[]; swaps=[]
    for item in ranked:
        if len(final)>=limit: break
        violations=constraint_violations(item["movie"],intent,excluded_ids)
        if violations:
            swaps.append({"removed":item["movie"]["title"],"violations":violations})
            continue
        if any(f["movie"]["id"]==item["movie"]["id"] for f in final):
            swaps.append({"removed":item["movie"]["title"],"violations":["duplicate"]}); continue
        final.append(item)
    events.append(_event("Critic",
        f"Removed/swapped {len(swaps)} violator(s); final list satisfies all hard constraints" if swaps else "No constraint violations in final list",
        {"swaps":swaps[:10]},t))
    results=[]
    for item in final:
        m=dict(item["movie"])
        m.update({"match_pct":item["match_pct"],"explanation":item["explanation"],
                  "score_breakdown":{"semantic":item["semantic"],"taste_fit":item["taste_fit"],
                                     "quality":item["quality"],"diversity_penalty":item["diversity_penalty"],
                                     "final_score":item["score"]}})
        if group_profiles:
            m["per_person_fit"]=[round(taste_fit(w,item["movie"]),3) for w in group_profiles]
        results.append(m)
    return {"blocked":None,"intent":intent,"results":results,"trace":events,
            "candidates_considered":len(pool),"critic_swaps":len(swaps),
            "latency_ms":round((time.time()-started_all)*1000,2),
            "provider":settings.provider,"demo_mode":settings.demo_mode}

def similar_movies(movie_id,limit=8):
    out=[]
    for score,m in INDEX.similar(movie_id,limit):
        item=dict(m); item["similarity"]=round(score,4); out.append(item)
    return out
