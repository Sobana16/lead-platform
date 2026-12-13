import json, re, sqlite3
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator
from .models import get_conn
from .scoring import score_lead
from . import ai, nurture, crm, analytics, simulator

app = FastAPI(title="LeadPulse API", version="1.0",
              description="AI-powered lead capture, scoring, nurture, CRM sync and funnel analytics.")
STATIC = Path(__file__).resolve().parent.parent / "static"
app.mount("/static", StaticFiles(directory=STATIC), name="static")
STAGES = ["lead", "engaged", "opportunity", "customer"]

def db():
    conn = get_conn()
    try: yield conn
    finally: conn.close()

class TrackIn(BaseModel):
    channel: str; campaign: str = ""; pages: int = Field(1, ge=1, le=200); seconds: int = Field(0, ge=0); device: str = "desktop"

class LeadIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str
    phone: str = ""
    company: str = Field("", max_length=120)
    message: str = Field("", max_length=1000)
    channel: str = "Direct"; campaign: str = ""
    visitor_id: Optional[int] = None; pages: int = Field(1, ge=1, le=200)
    @field_validator("email")
    @classmethod
    def v_email(cls, v):
        v = v.strip().lower()
        if not re.match(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$", v): raise ValueError("invalid email address")
        return v
    @field_validator("phone")
    @classmethod
    def v_phone(cls, v):
        d = re.sub(r"[\s\-+()]", "", v)
        if v and not re.fullmatch(r"\d{8,15}", d): raise ValueError("phone must have 8-15 digits")
        return d

class StageIn(BaseModel):
    stage: str

def lead_out(r):
    d = dict(r); d["reasons"] = json.loads(d["reasons"] or "[]"); return d

def get_lead(conn, lid):
    r = conn.execute("SELECT * FROM leads WHERE id=?", (lid,)).fetchone()
    if not r: raise HTTPException(404, "Lead not found")
    return r

def rescore(conn, lid):
    r = dict(get_lead(conn, lid)); r["requirement"] = r["requirement"] or ""
    s = score_lead(r)
    conn.execute("UPDATE leads SET score=?,grade=?,reasons=?,next_action=? WHERE id=?",
                 (s["score"], s["grade"], json.dumps(s["reasons"]), s["next_action"], lid)); conn.commit()

@app.post("/track", summary="Track a website visit (returns visitor_id)")
def track(t: TrackIn, conn=Depends(db)):
    cur = conn.execute("INSERT INTO visitors(channel,campaign,device,pages,seconds) VALUES(?,?,?,?,?)",
                       (t.channel, t.campaign, t.device, t.pages, t.seconds)); conn.commit()
    return {"visitor_id": cur.lastrowid}

@app.post("/leads", status_code=201, summary="Capture a lead: validate, dedupe, AI-classify, score, nurture, CRM sync")
def create_lead(p: LeadIn, conn=Depends(db)):
    dup = conn.execute("SELECT id FROM leads WHERE email=? OR (?!='' AND phone=?)", (p.email, p.phone, p.phone)).fetchone()
    if dup: raise HTTPException(409, {"message": "Duplicate lead (same email or phone)", "lead_id": dup["id"]})
    pages, channel, campaign = p.pages, p.channel, p.campaign
    if p.visitor_id:
        v = conn.execute("SELECT * FROM visitors WHERE id=?", (p.visitor_id,)).fetchone()
        if v: pages, channel, campaign = v["pages"], v["channel"], v["campaign"] or campaign
    cls = ai.classify(p.message, p.company)
    lead = dict(budget=cls["budget"], intent=cls["intent"], industry=cls["industry"], requirement=p.message,
                channel=channel, pages=pages, emails_opened=0, stage="lead")
    s = score_lead(lead)
    try:
        cur = conn.execute("""INSERT INTO leads(visitor_id,email,name,phone,company,industry,budget,intent,requirement,channel,campaign,
            pages,emails_opened,stage,score,grade,reasons,next_action) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (p.visitor_id, p.email, p.name, p.phone, p.company, cls["industry"], cls["budget"], cls["intent"], p.message, channel,
             campaign, pages, 0, "lead", s["score"], s["grade"], json.dumps(s["reasons"]), s["next_action"]))
    except sqlite3.IntegrityError:
        raise HTTPException(409, {"message": "Duplicate lead (same email)"})
    lid = cur.lastrowid
    if p.visitor_id: conn.execute("UPDATE visitors SET became_lead=1 WHERE id=?", (p.visitor_id,))
    conn.commit()
    return {"lead": lead_out(get_lead(conn, lid)), "classification": cls,
            "emails": nurture.start_workflow(conn, lid), "crm": crm.sync_lead(conn, lid)}

@app.get("/leads", summary="List leads, highest score first (filter by grade/stage)")
def list_leads(grade: Optional[str] = None, stage: Optional[str] = None, limit: int = Query(50, le=500), conn=Depends(db)):
    sql, a = "SELECT * FROM leads WHERE 1=1", []
    if grade: sql += " AND grade=?"; a.append(grade)
    if stage: sql += " AND stage=?"; a.append(stage)
    return [lead_out(r) for r in conn.execute(sql + " ORDER BY score DESC LIMIT ?", (*a, limit))]

@app.get("/leads/{lead_id}", summary="Lead detail with explainable score reasons")
def lead_detail(lead_id: int, conn=Depends(db)):
    return {"lead": lead_out(get_lead(conn, lead_id)), "emails": nurture.emails(conn, lead_id)}

@app.post("/leads/{lead_id}/events/email-open", summary="Record an email open (behavioural re-score)")
def email_open(lead_id: int, conn=Depends(db)):
    r = get_lead(conn, lead_id)
    conn.execute("UPDATE leads SET emails_opened=MIN(emails_opened+1,5), stage=CASE WHEN stage='lead' AND emails_opened+1>=2 THEN 'engaged' ELSE stage END WHERE id=?", (lead_id,))
    conn.commit(); rescore(conn, lead_id); crm.sync_lead(conn, lead_id)
    return lead_out(get_lead(conn, lead_id))

@app.post("/leads/{lead_id}/stage", summary="Move a lead to a funnel stage")
def set_stage(lead_id: int, s: StageIn, conn=Depends(db)):
    if s.stage not in STAGES: raise HTTPException(422, f"stage must be one of {STAGES}")
    get_lead(conn, lead_id); conn.execute("UPDATE leads SET stage=? WHERE id=?", (s.stage, lead_id)); conn.commit()
    rescore(conn, lead_id); crm.sync_lead(conn, lead_id); return lead_out(get_lead(conn, lead_id))

@app.post("/leads/{lead_id}/nurture", summary="(Re)generate the personalised email sequence")
def run_nurture(lead_id: int, conn=Depends(db)):
    get_lead(conn, lead_id); return nurture.start_workflow(conn, lead_id)

@app.post("/crm/sync", summary="Push all leads to the simulated CRM")
def crm_sync(conn=Depends(db)): return {"synced": crm.sync_all(conn)}

@app.get("/crm/records", summary="List simulated CRM records")
def crm_records(limit: int = Query(50, le=500), conn=Depends(db)):
    return [dict(r) for r in conn.execute("SELECT * FROM crm_records ORDER BY lead_id DESC LIMIT ?", (limit,))]

@app.post("/simulate", summary="Reset data and simulate N visitors across channels (default 5,000)")
def simulate(n: int = Query(5000, ge=100, le=20000), seed: int = 42, conn=Depends(db)):
    simulator.run(n, seed, conn); synced = crm.sync_all(conn)
    return {"visitors": n, "leads_created": conn.execute("SELECT COUNT(*) FROM leads").fetchone()[0], "crm_synced": synced}

@app.get("/analytics/funnel", summary="Visitor-to-lead and lead-to-customer funnel")
def a_funnel(conn=Depends(db)): return analytics.funnel(conn)

@app.get("/analytics/channels", summary="Channel quality and attribution")
def a_channels(conn=Depends(db)): return analytics.channels(conn)

@app.get("/analytics/campaigns", summary="Campaign attribution with scale/pause verdicts")
def a_campaigns(conn=Depends(db)): return analytics.campaigns(conn)

@app.get("/analytics/dropoff", summary="Where leads drop out, per channel, with fixes")
def a_dropoff(conn=Depends(db)): return analytics.dropoff(conn)

@app.get("/analytics/reengagement", summary="Next follow-up action for stalled leads")
def a_reeng(limit: int = Query(20, le=200), conn=Depends(db)): return analytics.reengagement(conn, limit)

@app.get("/reports/attribution", response_class=PlainTextResponse, summary="Campaign attribution report (Markdown)")
def report(conn=Depends(db)): return analytics.attribution_report(conn)

@app.get("/", include_in_schema=False)
def home(): return FileResponse(STATIC / "index.html")
@app.get("/dashboard", include_in_schema=False)
def dash(): return FileResponse(STATIC / "dashboard.html")
@app.get("/live", include_in_schema=False)
def live(): return FileResponse(STATIC / "live.html")
