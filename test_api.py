import os, tempfile
os.environ["LEADS_DB"] = os.path.join(tempfile.mkdtemp(), "test.db")
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app import ai
from app.scoring import score_lead

c = TestClient(app)
GOOD = {"name": "Priya Nair", "email": "priya@acme.com", "phone": "+91 98765 43210", "company": "Acme Health",
        "message": "We run a hospital chain and need a CRM demo asap, budget ₹5 lakh", "channel": "LinkedIn Ads", "campaign": "ABM-Enterprise"}

def test_form_validation_rejects_bad_email_and_phone():
    assert c.post("/leads", json={**GOOD, "email": "not-an-email"}).status_code == 422
    assert c.post("/leads", json={**GOOD, "email": "a@b.com", "phone": "12"}).status_code == 422
    assert c.post("/leads", json={**GOOD, "name": "X", "email": "a@b.com"}).status_code == 422

def test_capture_classify_score_and_duplicate_detection():
    r = c.post("/leads", json=GOOD); assert r.status_code == 201
    d = r.json(); lead = d["lead"]
    assert d["classification"]["industry"] == "Healthcare" and d["classification"]["intent"] == "ready_to_buy"
    assert d["classification"]["budget"] == "20k+" and lead["grade"] == "Hot"
    assert lead["channel"] == "LinkedIn Ads"            # source tracking
    assert len(d["emails"]) == 3 and d["emails"][0]["status"] == "sent"
    assert d["crm"]["crm_id"].startswith("CRM-")
    dup = c.post("/leads", json={**GOOD, "email": "PRIYA@acme.com"}); assert dup.status_code == 409
    dup2 = c.post("/leads", json={**GOOD, "email": "other@acme.com"}); assert dup2.status_code == 409   # same phone

def test_score_is_explainable_and_sums():
    lead = {"budget": "20k+", "intent": "evaluating", "pages": 4, "emails_opened": 2, "channel": "Email",
            "industry": "SaaS", "requirement": "Need lead scoring for sales", "stage": "lead"}
    s = score_lead(lead)
    assert s["score"] == sum(int(x.split()[0]) for x in s["reasons"]) == 25 + 19 + 4 + 4 + 12 + 8 + 7
    assert all(r.startswith("+") for r in s["reasons"])

def test_behavioural_rescoring_on_email_open():
    r = c.post("/leads", json={"name": "Ravi K", "email": "ravi@shop.in", "message": "just looking", "channel": "Instagram"}).json()["lead"]
    before = r["score"]
    c.post(f"/leads/{r['id']}/events/email-open"); out = c.post(f"/leads/{r['id']}/events/email-open").json()
    assert out["score"] == before + 4 and out["stage"] == "engaged"

def test_budget_parser_and_fallback_classifier():
    assert ai.parse_budget("budget is $800") == "<1k" and ai.parse_budget("around 3k") == "1k-5k"
    assert ai.parse_budget("₹3 lakh") == "20k+" and ai.parse_budget("no number here") is None
    assert ai.classify("just curious")["intent"] == "browsing"

def test_stage_change_updates_crm():
    lid = c.post("/leads", json={"name": "Meena S", "email": "m@x.org", "message": "need pricing"}).json()["lead"]["id"]
    assert c.post(f"/leads/{lid}/stage", json={"stage": "customer"}).status_code == 200
    rec = [r for r in c.get("/crm/records?limit=500").json() if r["lead_id"] == lid][0]
    assert rec["status"] == "Closed Won"
    assert c.post(f"/leads/{lid}/stage", json={"stage": "bogus"}).status_code == 422

@pytest.fixture(scope="module")
def sim():
    r = c.post("/simulate?n=5000&seed=42"); assert r.status_code == 200; return r.json()

def test_simulation_5000_visitors(sim):
    assert sim["visitors"] == 5000 and sim["leads_created"] > 200 and sim["crm_synced"] == sim["leads_created"]

def test_funnel_and_dropoff(sim):
    f = c.get("/analytics/funnel").json()
    assert f["visitors"] == 5000 and f["lead"] >= f["engaged"] >= f["opportunity"] >= f["customer"] > 0
    assert f["biggest_leak_after_capture"] and c.get("/analytics/dropoff").json()["by_channel"]

def test_which_channels_and_campaigns(sim):
    ch = c.get("/analytics/channels").json()
    assert ch[0]["channel"] in ("LinkedIn Ads", "Email") and ch[-1]["channel"] in ("Instagram", "Facebook Ads")
    bad = [x["campaign"] for x in c.get("/analytics/campaigns").json() if x["traffic_but_fails_to_convert"]]
    assert "Reels-Giveaway" in bad and "Broad-Awareness" in bad

def test_hot_leads_convert_better_than_cold(sim):
    rate = lambda g: (lambda L: sum(x["stage"] == "customer" for x in L) / max(len(L), 1))(c.get(f"/leads?grade={g}&limit=500").json())
    assert rate("Hot") > rate("Warm") > rate("Cold")

def test_reengagement_has_basis_and_report(sim):
    r = c.get("/analytics/reengagement").json(); assert r and all(x["basis"] and x["action"] for x in r)
    assert "Campaign Attribution Report" in c.get("/reports/attribution").text
