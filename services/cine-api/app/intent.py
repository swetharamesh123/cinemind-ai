"""Deterministic intent parsing (zero-key mode) + guardrails."""
from __future__ import annotations
import re
from .catalog import MOVIES,find_by_title
MOODS=sorted({m for mv in MOVIES for m in mv["moods"]})
GENRES=sorted({g for mv in MOVIES for g in mv["genres"]})
LANGUAGES=sorted({mv["language"] for mv in MOVIES})
INJECTION=re.compile(r"(ignore (all|previous|your) instructions|system prompt|reveal your|jailbreak|developer mode)",re.I)
MOOD_SYNONYMS={"sad":"emotional","cry":"emotional","happy":"warm","feel-good":"warm","feel good":"warm","uplifting":"inspiring","scary":"dark","spooky":"spooky","fun":"funny","hilarious":"funny","romantic":"romantic","love story":"romantic","thrilling":"tense","suspense":"tense","mind bending":"mind-bending","mind-bending":"mind-bending","thought provoking":"thoughtful","light":"warm","relaxing":"quiet","intense":"intense","epic":"epic","nostalgic":"nostalgic","kids":"warm","children":"warm"}
def parse_intent(query:str,family_mode:bool=False)->dict:
    q=" "+query.lower().strip()+" "
    intent={"query":query,"moods":[],"genres":[],"avoid_genres":[],"avoid_moods":[],"languages":[],
            "max_runtime":None,"min_runtime":None,"min_rating":None,"era":None,"occasion":"solo",
            "reference_id":None,"reference_title":None,"family_mode":family_mode,"blocked":None}
    if INJECTION.search(query):
        intent["blocked"]="That request looks like a prompt-injection attempt, so the agent refused it."
        return intent
    # reference movie: "like X" / "similar to X"
    m=re.search(r"(?:like|similar to|in the style of)\s+([a-z0-9: \'\-]+?)(?:\s+but\b|\s+for\b|,|\.|$)",query.lower())
    if m:
        ref=find_by_title(m.group(1).strip())
        if ref: intent["reference_id"],intent["reference_title"]=ref["id"],ref["title"]
    # runtime
    m=re.search(r"(?:under|less than|max(?:imum)?|within)\s*(\d+)\s*(?:min|minutes|mins)",q)
    if m: intent["max_runtime"]=int(m.group(1))
    m=re.search(r"(?:under|less than|within)\s*(\d+(?:\.\d+)?)\s*(?:hours|hour|hrs|hr)",q)
    if m: intent["max_runtime"]=int(float(m.group(1))*60)
    if re.search(r"\b(short|shorter|quick watch|not too long)\b",q) and not intent["max_runtime"]:
        intent["max_runtime"]=120
    if re.search(r"\blong (?:movie|film|epic)\b|\bepic length\b",q): intent["min_runtime"]=150
    # rating
    m=re.search(r"(?:rated|rating)\s*(?:above|over|at least)?\s*(\d(?:\.\d)?)\s*\+?",q)
    if m: intent["min_rating"]=float(m.group(1))
    if re.search(r"\b(highly rated|best|top rated|greatest)\b",q) and not intent["min_rating"]:
        intent["min_rating"]=8.0
    # era
    m=re.search(r"\b(19\d0|20[0-2]0)s\b",q)
    if m: intent["era"]=int(m.group(1))
    if "classic" in q: intent["era"]=intent["era"] or 1970
    if re.search(r"\b(recent|latest|new movies|2023|2024)\b",q): intent["era"]=2020
    # occasion
    if re.search(r"\b(friends|group|movie night|gang)\b",q): intent["occasion"]="friends"
    elif re.search(r"\b(family|kids|children|parents)\b",q): intent["occasion"]="family"; intent["family_mode"]=True
    elif re.search(r"\b(date|partner|girlfriend|boyfriend|wife|husband)\b",q): intent["occasion"]="date"
    # avoid
    for g in GENRES:
        if re.search(rf"\b(no|not|avoid|without|hate)\s+(?:too\s+)?{re.escape(g.lower())}\b",q):
            intent["avoid_genres"].append(g)
    if re.search(r"\b(not too sad|no sad|not depressing|nothing sad)\b",q): intent["avoid_moods"].append("devastating")
    if re.search(r"\b(no horror|not scary|nothing scary)\b",q) and "Horror" not in intent["avoid_genres"]:
        intent["avoid_genres"].append("Horror")
    # genres & moods (skip avoided)
    for g in GENRES:
        if g.lower() in q and g not in intent["avoid_genres"]: intent["genres"].append(g)
    for phrase,mood in MOOD_SYNONYMS.items():
        if phrase in q and mood not in intent["moods"]: intent["moods"].append(mood)
    for mood in MOODS:
        if mood in q and mood not in intent["moods"]: intent["moods"].append(mood)
    for lang in LANGUAGES:
        if lang.lower() in q: intent["languages"].append(lang)
    if "indian" in q:
        for lang in ["Hindi","Tamil","Telugu","Malayalam","Kannada","Marathi"]:
            if lang not in intent["languages"]: intent["languages"].append(lang)
    if "bollywood" in q and "Hindi" not in intent["languages"]: intent["languages"].append("Hindi")
    if "kollywood" in q and "Tamil" not in intent["languages"]: intent["languages"].append("Tamil")
    if "tollywood" in q and "Telugu" not in intent["languages"]: intent["languages"].append("Telugu")
    if "mollywood" in q and "Malayalam" not in intent["languages"]: intent["languages"].append("Malayalam")
    if "hollywood" in q and "English" not in intent["languages"]: intent["languages"].append("English")
    return intent
