"""Taste profile: weighted preferences learned from picks + feedback."""
from __future__ import annotations
import copy
from .catalog import BY_ID
CATEGORIES=["genres","moods","themes","languages","eras"]
def empty_profile():
    return {c:{} for c in CATEGORIES}
def era_of(year): return f"{(year//10)*10}s"
def _bump(weights,cat,key,delta):
    weights.setdefault(cat,{})
    weights[cat][key]=round(max(-3.0,min(3.0,weights[cat].get(key,0.0)+delta)),3)
def apply_movie(weights,movie,delta):
    w=copy.deepcopy(weights) if weights else empty_profile()
    for c in CATEGORIES: w.setdefault(c,{})
    for g in movie["genres"]: _bump(w,"genres",g,delta)
    for m in movie["moods"]: _bump(w,"moods",m,delta*0.8)
    for t in movie["themes"]: _bump(w,"themes",t,delta*0.5)
    _bump(w,"languages",movie["language"],delta*0.6)
    _bump(w,"eras",era_of(movie["year"]),delta*0.4)
    return w
ACTION_DELTAS={"like":1.0,"dislike":-1.0,"watched":0.25,"watchlist":0.5,"unwatchlist":-0.5,"pick":1.2}
def apply_feedback(weights,movie_id,action):
    movie=BY_ID.get(movie_id)
    if not movie: return weights
    return apply_movie(weights,movie,ACTION_DELTAS.get(action,0.0))
def profile_from_picks(pick_ids,genres=None,moods=None):
    w=empty_profile()
    for pid in pick_ids or []:
        if pid in BY_ID: w=apply_movie(w,BY_ID[pid],ACTION_DELTAS["pick"])
    for g in genres or []: _bump(w,"genres",g,1.0)
    for m in moods or []: _bump(w,"moods",m,1.0)
    return w
def taste_fit(weights,movie):
    """Normalised -1..1 fit of a movie to the profile."""
    if not weights or not any(weights.get(c) for c in CATEGORIES): return 0.0
    total=0.0; possible=0.0
    def add(cat,keys,scale):
        nonlocal total,possible
        for k in keys:
            v=weights.get(cat,{}).get(k,0.0)
            total+=v*scale; possible+=3.0*scale
    add("genres",movie["genres"],1.0); add("moods",movie["moods"],0.8)
    add("themes",movie["themes"],0.5); add("languages",[movie["language"]],0.6)
    add("eras",[era_of(movie["year"])],0.4)
    return round(total/possible,4) if possible else 0.0
def top_preferences(weights,n=5):
    out={}
    for c in CATEGORIES:
        items=sorted((weights or {}).get(c,{}).items(),key=lambda x:-x[1])
        out[c]=[{"name":k,"weight":v} for k,v in items[:n] if v>0]
    return out
PERSONAS={
 "action-fan":{"name":"Arjun — action fan","picks":["mad-max-fury-road","john-wick","kgf-chapter-2","vikram"],"genres":["Action","Thriller"],"moods":["adrenaline"]},
 "romantic":{"name":"Priya — romantic","picks":["96","prem"] if False else ["96","premam","the-notebook","la-la-land"],"genres":["Romance","Drama"],"moods":["romantic","emotional"]},
 "cinephile":{"name":"Kavya — cinephile","picks":["parasite","drive-my-car","a-separation","masaan"],"genres":["Drama"],"moods":["thoughtful","quiet"]},
 "family-viewer":{"name":"Ravi — family viewer","picks":["coco","toy-story","dangal","taare-zameen-par"],"genres":["Family","Animation"],"moods":["warm"]},
 "comedy-lover":{"name":"Sneha — comedy lover","picks":["3-idiots","stree","premalu","the-grand-budapest-hotel"],"genres":["Comedy"],"moods":["funny"]},
}
def persona_profile(pid):
    p=PERSONAS[pid]
    return profile_from_picks(p["picks"],p["genres"],p["moods"])
