"""Simulates 5,000 visitors across channels/campaigns and stores scored leads."""
import random, json
from .models import get_conn, reset
from .scoring import score_lead

# share = traffic share, lead_rate = visitor->lead, quality = avg lead quality
CHANNELS = {
 "Google Ads":   dict(share=.25, lead_rate=.09,  quality=.60, campaigns={"Search-Brand": 1.2, "Search-Generic": .8}),
 "LinkedIn Ads": dict(share=.12, lead_rate=.06,  quality=.80, campaigns={"ABM-Enterprise": 1.3, "Thought-Leadership": .7}),
 "Organic SEO":  dict(share=.22, lead_rate=.07,  quality=.65, campaigns={"Blog-Guides": 1.1, "Pricing-Page": .9}),
 "Email":        dict(share=.10, lead_rate=.15,  quality=.75, campaigns={"Newsletter": .9, "Webinar-Invite": 1.1}),
 "Instagram":    dict(share=.18, lead_rate=.02,  quality=.25, campaigns={"Reels-Giveaway": .6, "Influencer": 1.4}),
 "Facebook Ads": dict(share=.13, lead_rate=.025, quality=.30, campaigns={"Retarget-Cart": 1.5, "Broad-Awareness": .5}),
}
INDUSTRIES = ["SaaS", "Finance", "Healthcare", "E-commerce", "Education", "Retail", "Manufacturing"]
REQS = ["Need CRM automation for sales team", "Looking for lead scoring solution",
        "Want to reduce churn", "Exploring options", "Just curious", "Need analytics dashboard ASAP"]
clip = lambda x: max(0.0, min(1.0, x))

def tier(q, labels):
    return labels[min(len(labels) - 1, int(clip(q) * len(labels)))]

def run(n=5000, seed=42, conn=None):
    rnd = random.Random(seed)
    conn = conn or get_conn(); reset(conn)
    names = list(CHANNELS); weights = [CHANNELS[c]["share"] for c in names]
    for vid in range(1, n + 1):
        ch = rnd.choices(names, weights)[0]; cfg = CHANNELS[ch]
        camp, mult = rnd.choice(list(cfg["campaigns"].items()))
        pages = 1 + int(rnd.expovariate(1 / 3)); secs = int(rnd.expovariate(1 / 90))
        p_lead = cfg["lead_rate"] * mult * (0.6 + 0.1 * min(pages, 8))
        is_lead = rnd.random() < p_lead
        conn.execute("INSERT INTO visitors VALUES(?,?,?,?,?,?,?)",
                     (vid, ch, camp, rnd.choice(["mobile", "desktop"]), pages, secs, int(is_lead)))
        if not is_lead: continue
        q = clip(rnd.gauss(cfg["quality"] * (0.9 + 0.2 * mult / 1.5), 0.15))   # hidden "true" quality
        lead = dict(
            budget=tier(q + rnd.gauss(0, .1), ["<1k", "1k-5k", "5k-20k", "20k+"]),
            intent=tier(q + rnd.gauss(0, .1), ["browsing", "researching", "evaluating", "ready_to_buy"]),
            industry=rnd.choice(INDUSTRIES), requirement=rnd.choice(REQS),
            channel=ch, campaign=camp, pages=pages,
            emails_opened=sum(rnd.random() < .2 + .5 * q for _ in range(5)))
        # funnel outcome driven by hidden quality (scoring never sees q -> honest validation)
        stage = "lead"
        if rnd.random() < .25 + .6 * q:
            stage = "engaged"
            if rnd.random() < .2 + .6 * q:
                stage = "opportunity"
                if rnd.random() < .3 + .5 * q: stage = "customer"
        lead["stage"] = stage
        s = score_lead(lead)
        conn.execute("""INSERT INTO leads(visitor_id,email,name,industry,budget,intent,requirement,channel,
            campaign,pages,emails_opened,stage,score,grade,reasons,next_action) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (vid, f"lead{vid}@example.com", f"Lead {vid}", lead["industry"], lead["budget"], lead["intent"],
             lead["requirement"], ch, camp, pages, lead["emails_opened"], stage,
             s["score"], s["grade"], json.dumps(s["reasons"]), s["next_action"]))
    conn.commit(); return conn
