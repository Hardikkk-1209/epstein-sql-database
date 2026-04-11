"""
Epstein Files Chatbot — Backend
Rule-based keyword SQL search. Zero API keys. Zero paid services.
Run: uvicorn main:app --reload --port 8000
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import psycopg2, psycopg2.extras, os, re

app = FastAPI(title="Epstein Files API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── DB ─────────────────────────────────────────────────────────────────────────
DB = dict(
    host     = os.getenv("DB_HOST",     "localhost"),
    database = os.getenv("DB_NAME",     "epstein_files"),
    user     = os.getenv("DB_USER",     "hardikk"),
    password = os.getenv("DB_PASSWORD", ""),
    port     = int(os.getenv("DB_PORT", "5432")),
)

def conn():
    return psycopg2.connect(**DB)

def rows(sql, params=()):
    c = conn()
    cur = c.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(sql, params)
    r = [dict(x) for x in cur.fetchall()]
    cur.close(); c.close()
    return r

# ── Models ──────────────────────────────────────────────────────────────────────
class Query(BaseModel):
    message: str

# ── Keyword router ──────────────────────────────────────────────────────────────
INTENT_RULES = [
    (r'\b(flight|flew|jet|plane|aircraft|lolita express|passenger|travel|trip)\b',       'flights'),
    (r'\b(property|properties|island|mansion|ranch|estate|house|apartment|real estate)\b','properties'),
    (r'\b(money|financ|million|billion|donation|asset|wealth|payment|settlement|fund|tax)\b','financial'),
    (r'\b(document|court|case|suit|lawsuit|charge|indict|plea|conviction|verdict|npa|agreement|sentence|trial|deposition|unsealed)\b','court_docs'),
    (r'\b(timeline|when|year|date|history|event|chronolog|happenin|what happened)\b',    'timeline'),
    (r'\b(victim|survivor|abuse|assault|traffick|girl|minor|testimony|witness)\b',        'victims'),
    (r'\b(associate|who is|who was|person|people|network|connection|friend|relation)\b',  'associates'),
]

def detect_intent(msg: str):
    msg_l = msg.lower()
    scores = {}
    for pattern, handler in INTENT_RULES:
        hits = len(re.findall(pattern, msg_l))
        if hits:
            scores[handler] = scores.get(handler, 0) + hits
    return max(scores, key=scores.get) if scores else "all"

def extract_keywords(msg: str):
    stops = {'the','and','for','was','are','with','from','that','this','have',
             'has','had','what','who','how','did','does','about','tell','show',
             'give','list','find','can','you','his','her','its','not','any',
             'all','more','some','they','them','their','when','where','which',
             'been','were','would','could','should','into','than','then','but',
             'him','she','also','here','there','your','our','we','me','my','it'}
    words = re.findall(r"[a-zA-Z']+", msg.lower())
    return [w for w in words if len(w) >= 3 and w not in stops]

def build_ilike(col: str, keywords: list):
    if not keywords:
        return "TRUE", []
    conds = " OR ".join([f"{col} ILIKE %s" for _ in keywords])
    params = [f"%{k}%" for k in keywords]
    return f"({conds})", params

# ── Search functions (column names match actual DB schema) ──────────────────────

def search_associates(keywords):
    # Columns: id, name, relationship_type, description, nationality, known_since, status
    if not keywords:
        return rows("SELECT * FROM associates ORDER BY id LIMIT 10")
    cond, p = build_ilike("name || ' ' || COALESCE(description,'') || ' ' || COALESCE(relationship_type,'')", keywords)
    return rows(f"SELECT * FROM associates WHERE {cond} ORDER BY id LIMIT 15", p)

def search_victims(keywords):
    # Columns: id, identifier, nationality, approximate_age_at_time, testimony_summary, case_reference, year_reported
    if not keywords:
        return rows("SELECT * FROM victims ORDER BY id LIMIT 10")
    cond, p = build_ilike("COALESCE(identifier,'') || ' ' || COALESCE(testimony_summary,'') || ' ' || COALESCE(case_reference,'')", keywords)
    return rows(f"SELECT * FROM victims WHERE {cond} ORDER BY id LIMIT 15", p)

def search_properties(keywords):
    # Columns: id, name, location, country, acquisition_year, estimated_value_usd, description, notable_events
    if not keywords:
        return rows("SELECT * FROM properties ORDER BY id LIMIT 10")
    cond, p = build_ilike("COALESCE(name,'') || ' ' || COALESCE(description,'') || ' ' || COALESCE(location,'') || ' ' || COALESCE(notable_events,'')", keywords)
    return rows(f"SELECT * FROM properties WHERE {cond} ORDER BY id LIMIT 15", p)

def search_timeline(keywords):
    # Columns: id, event_date, title, description, category, significance_level, source_document
    if not keywords:
        return rows("SELECT * FROM timeline_events ORDER BY event_date LIMIT 15")
    cond, p = build_ilike("COALESCE(title,'') || ' ' || COALESCE(description,'')", keywords)
    return rows(f"SELECT * FROM timeline_events WHERE {cond} ORDER BY event_date LIMIT 15", p)

def search_court_docs(keywords):
    # Columns: id, document_title, filing_date, court, document_type, summary, key_findings, parties_mentioned
    if not keywords:
        return rows("SELECT * FROM court_documents ORDER BY filing_date LIMIT 10")
    cond, p = build_ilike("COALESCE(document_title,'') || ' ' || COALESCE(summary,'') || ' ' || COALESCE(key_findings,'') || ' ' || COALESCE(parties_mentioned,'')", keywords)
    return rows(f"SELECT * FROM court_documents WHERE {cond} ORDER BY filing_date LIMIT 15", p)

def search_financial(keywords):
    # Columns: id, entity_name, transaction_type, amount_usd, year, description, source
    if not keywords:
        return rows("SELECT * FROM financial_records ORDER BY amount_usd DESC LIMIT 10")
    cond, p = build_ilike("COALESCE(entity_name,'') || ' ' || COALESCE(description,'')", keywords)
    return rows(f"SELECT * FROM financial_records WHERE {cond} ORDER BY amount_usd DESC LIMIT 15", p)

def search_flights(keywords):
    # Columns: id, flight_date, origin, destination, aircraft_reg, passengers_noted, source
    if not keywords:
        return rows("SELECT * FROM flights ORDER BY flight_date LIMIT 10")
    cond, p = build_ilike("COALESCE(origin,'') || ' ' || COALESCE(destination,'') || ' ' || COALESCE(passengers_noted,'')", keywords)
    return rows(f"SELECT * FROM flights WHERE {cond} ORDER BY flight_date LIMIT 15", p)

def search_all(keywords):
    results = {}
    if associates := search_associates(keywords)[:5]:  results['associates'] = associates
    if victims    := search_victims(keywords)[:3]:     results['victims']    = victims
    if props      := search_properties(keywords)[:3]:  results['properties'] = props
    if timeline   := search_timeline(keywords)[:5]:    results['timeline']   = timeline
    if docs       := search_court_docs(keywords)[:3]:  results['court_docs'] = docs
    if financial  := search_financial(keywords)[:3]:   results['financial']  = financial
    if flights    := search_flights(keywords)[:3]:     results['flights']    = flights
    return results

# ── Formatters ──────────────────────────────────────────────────────────────────
def fmt_usd(v):
    if v is None: return "N/A"
    if v >= 1_000_000_000: return f"${v/1_000_000_000:.1f}B"
    if v >= 1_000_000:     return f"${v/1_000_000:.1f}M"
    return f"${v:,}"

def fmt_date(d):
    return str(d) if d else "Unknown"

def format_results(intent, data, keywords) -> str:
    kw_str = ", ".join(keywords) if keywords else "(all records)"

    def section(title, items, fmt_fn):
        if not items: return ""
        lines = [f"\n### {title} ({len(items)} result{'s' if len(items)>1 else ''})\n"]
        for item in items:
            lines.append(fmt_fn(item))
        return "\n".join(lines)

    def fmt_associate(r):
        status_map = {"convicted":"🔴 CONVICTED","deceased":"⚫ DECEASED",
                      "investigated":"🟡 INVESTIGATED","cleared":"🟢 CLEARED","active":"🔵 ACTIVE"}
        badge = status_map.get(r.get("status",""), r.get("status","") or "")
        return (f"**{r['name']}** {badge}\n"
                f"Type: {r.get('relationship_type','—')} | Nationality: {r.get('nationality','—')} | "
                f"Known since: {r.get('known_since','—')}\n"
                f"{r.get('description','')}\n---")

    def fmt_victim(r):
        return (f"**{r.get('identifier','Unknown')}**\n"
                f"Nationality: {r.get('nationality','—')} | Age at time: {r.get('approximate_age_at_time','—')} | "
                f"Year reported: {r.get('year_reported','—')}\n"
                f"{r.get('testimony_summary','')}\n"
                f"Case: {r.get('case_reference','—')}\n---")

    def fmt_property(r):
        return (f"**{r.get('name','Unknown')}** — {r.get('location','')}, {r.get('country','')}\n"
                f"Value: {fmt_usd(r.get('estimated_value_usd'))} | Acquired: {r.get('acquisition_year','—')}\n"
                f"{r.get('description','')}\n"
                f"Notable events: {r.get('notable_events','—')}\n---")

    def fmt_event(r):
        cat_map = {"arrest":"🚨","legal":"⚖️","financial":"💰","social":"👤",
                   "revelation":"📰","death":"💀","travel":"✈️"}
        icon = cat_map.get(r.get("category",""), "•")
        return (f"{icon} **{fmt_date(r.get('event_date'))} — {r.get('title','')}**\n"
                f"{r.get('description','')}\n"
                f"Source: {r.get('source_document','—')} | Significance: {r.get('significance_level','—')}/10\n---")

    def fmt_court(r):
        return (f"**{r.get('document_title','')}**\n"
                f"Filed: {fmt_date(r.get('filing_date'))} | Court: {r.get('court','—')} | Type: {r.get('document_type','—')}\n"
                f"Summary: {r.get('summary','')}\n"
                f"Key findings: {r.get('key_findings','')}\n"
                f"Parties: {r.get('parties_mentioned','—')}\n---")

    def fmt_financial(r):
        return (f"**{r.get('entity_name','')}** — {r.get('transaction_type','').upper()}\n"
                f"Amount: {fmt_usd(r.get('amount_usd'))} | Year: {r.get('year','—')}\n"
                f"{r.get('description','')}\n"
                f"Source: {r.get('source','—')}\n---")

    def fmt_flight(r):
        return (f"✈️ **{fmt_date(r.get('flight_date'))}** — {r.get('origin','?')} → {r.get('destination','?')}\n"
                f"Aircraft: {r.get('aircraft_reg','—')}\n"
                f"Passengers: {r.get('passengers_noted','—')}\n"
                f"Source: {r.get('source','—')}\n---")

    parts = [f"**Search:** `{kw_str}`\n"]

    if intent == "all" and isinstance(data, dict):
        if not any(data.values()):
            return "No records found matching your query. Try different keywords."
        total = sum(len(v) for v in data.values() if isinstance(v, list))
        parts.append(f"Found results across multiple tables ({total} total records).\n")
        if data.get("associates"):  parts.append(section("Associates",      data["associates"],  fmt_associate))
        if data.get("victims"):     parts.append(section("Victims",         data["victims"],     fmt_victim))
        if data.get("properties"):  parts.append(section("Properties",      data["properties"],  fmt_property))
        if data.get("timeline"):    parts.append(section("Timeline Events", data["timeline"],    fmt_event))
        if data.get("court_docs"):  parts.append(section("Court Documents", data["court_docs"],  fmt_court))
        if data.get("financial"):   parts.append(section("Financial",       data["financial"],   fmt_financial))
        if data.get("flights"):     parts.append(section("Flights",         data["flights"],     fmt_flight))
    else:
        if not data:
            return f"No records found for keywords: {kw_str}. Try broader terms."
        fmt_map = {
            "associates":  ("Associates",       fmt_associate),
            "victims":     ("Victims",          fmt_victim),
            "properties":  ("Properties",       fmt_property),
            "timeline":    ("Timeline Events",  fmt_event),
            "court_docs":  ("Court Documents",  fmt_court),
            "financial":   ("Financial Records",fmt_financial),
            "flights":     ("Flights",          fmt_flight),
        }
        title, fmt_fn = fmt_map.get(intent, ("Results", str))
        parts.append(section(title, data, fmt_fn))

    return "\n".join(parts)

# ── Routes ──────────────────────────────────────────────────────────────────────
@app.post("/query")
def query(q: Query):
    msg    = q.message.strip()
    kw     = extract_keywords(msg)
    intent = detect_intent(msg)

    dispatch = {
        "associates":  search_associates,
        "victims":     search_victims,
        "properties":  search_properties,
        "timeline":    search_timeline,
        "court_docs":  search_court_docs,
        "financial":   search_financial,
        "flights":     search_flights,
    }

    data   = dispatch[intent](kw) if intent in dispatch else search_all(kw)
    answer = format_results(intent, data, kw)
    count  = len(data) if isinstance(data, list) else sum(len(v) for v in data.values() if isinstance(v, list))
    return {"answer": answer, "intent": intent, "keywords": kw, "count": count}


@app.get("/stats")
def stats():
    tables = ["associates","victims","properties","timeline_events",
              "court_documents","financial_records","flights"]
    out = {}
    for t in tables:
        try:
            out[t] = rows(f"SELECT COUNT(*) AS n FROM {t}")[0]["n"]
        except:
            out[t] = 0
    return out


@app.get("/table/{name}")
def get_table(name: str, limit: int = 50):
    allowed = {"associates","victims","properties","timeline_events",
               "court_documents","financial_records","flights"}
    if name not in allowed:
        return {"error": "Unknown table"}
    return rows(f"SELECT * FROM {name} LIMIT %s", (limit,))


@app.get("/health")
def health():
    try:
        rows("SELECT 1")
        return {"status": "ok", "db": "connected"}
    except Exception as e:
        return {"status": "error", "db": str(e)}


# Serve frontend
import os as _os
_fe = _os.path.join(_os.path.dirname(__file__), "frontend")
if _os.path.isdir(_fe):
    app.mount("/", StaticFiles(directory=_fe, html=True), name="static")