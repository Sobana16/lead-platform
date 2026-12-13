"""Funnel analytics, campaign attribution, drop-off detection and re-engagement recommendations."""
STAGES = ["lead", "engaged", "opportunity", "customer"]
DROP_FIX = {"lead": "Leads never engage: test new subject lines and add a WhatsApp/SMS nudge.",
            "engaged": "Engaged but no opportunity: offer a demo slot and send a relevant case study.",
            "opportunity": "Opportunities lost late: send a tailored proposal, trial extension or limited-time offer."}

def funnel(conn):
    q = lambda s: conn.execute(s).fetchone()[0]
    v = q("SELECT COUNT(*) FROM visitors"); cnt = {s: q("SELECT COUNT(*) FROM leads WHERE stage=?" .replace("?", f"'{s}'")) for s in STAGES}
    reached = {s: sum(cnt[x] for x in STAGES[i:]) for i, s in enumerate(STAGES)}
    names = ["visitors"] + STAGES; vals = [v] + [reached[s] for s in STAGES]; steps = []
    for i in range(1, 5):
        p, n = vals[i - 1], vals[i]
        steps.append({"from": names[i - 1], "to": names[i], "count": n, "conversion_pct": round(100 * n / p, 1) if p else 0,
                      "dropoff_pct": round(100 - 100 * n / p, 1) if p else 0})
    leak = max(steps[1:], key=lambda s: s["dropoff_pct"])
    return {"visitors": v, **reached, "steps": steps, "biggest_leak_after_capture": leak["from"] + " -> " + leak["to"],
            "visitor_to_lead_pct": steps[0]["conversion_pct"], "lead_to_customer_pct": round(100 * reached["customer"] / reached["lead"], 1) if reached["lead"] else 0}

def _agg(conn, key_sql, label):
    vis = {r[0]: r[1] for r in conn.execute(f"SELECT {key_sql}, COUNT(*) FROM visitors GROUP BY 1")}
    rows = {r[0]: r for r in conn.execute(f"SELECT {key_sql}, COUNT(*), SUM(stage='customer'), AVG(score) FROM leads GROUP BY 1")}
    out = []
    for k in set(vis) | set(rows):
        r = rows.get(k); v = vis.get(k, 0); l = r[1] if r else 0; c = int(r[2] or 0) if r else 0
        out.append({label: k, "visitors": v, "leads": l, "customers": c, "avg_score": round(r[3], 1) if r else 0,
                    "visitor_to_lead_pct": round(100 * l / v, 2) if v else 0, "lead_to_customer_pct": round(100 * c / l, 1) if l else 0})
    return out

def channels(conn):
    out = _agg(conn, "channel", "channel")
    for o in out:
        cost = o["visitors"] * COST_PER_VISITOR.get(o["channel"], 0)
        o["est_spend"] = round(cost); o["cost_per_customer"] = round(cost / o["customers"]) if o["customers"] else None
    return sorted(out, key=lambda x: -x["avg_score"])

COST_PER_VISITOR = {"Google Ads": 38, "LinkedIn Ads": 95, "Organic SEO": 8, "Email": 5, "Instagram": 22, "Facebook Ads": 18}

def campaigns(conn):
    vis = {(r[0], r[1]): r[2] for r in conn.execute("SELECT channel, campaign, COUNT(*) FROM visitors GROUP BY 1,2")}
    les = {(r[0], r[1]): r for r in conn.execute("SELECT channel, campaign, COUNT(*), SUM(stage='customer') FROM leads GROUP BY 1,2")}
    tv = sum(vis.values()); tc = sum(int(r[3] or 0) for r in les.values()); overall = tc / tv if tv else 0; out = []
    for k in set(vis) | set(les):
        v = vis.get(k, 0); l = les[k][2] if k in les else 0; c = int(les[k][3] or 0) if k in les else 0
        ratio = (c / v) / overall if v and overall else 0
        verdict = ("Not enough data" if v < 150 else "Scale" if ratio >= 1.3 else "Pause or rework" if ratio < .5 else "Fix" if ratio < .8 else "Maintain")
        out.append({"channel": k[0], "campaign": k[1] or "(none)", "visitors": v, "leads": l, "customers": c,
                    "visitor_to_lead_pct": round(100 * l / v, 2) if v else 0, "customers_per_1000_visitors": round(1000 * c / v, 1) if v else 0,
                    "traffic_but_fails_to_convert": v >= 150 and ratio < .5, "verdict": verdict,
                    "basis": f"{round(ratio, 2)}x the overall customer rate per visitor"})
    return sorted(out, key=lambda x: -x["visitors"])

def dropoff(conn):
    res = []
    for ch in [r[0] for r in conn.execute("SELECT DISTINCT channel FROM leads")]:
        c = {s: conn.execute("SELECT COUNT(*) FROM leads WHERE channel=? AND stage=?", (ch, s)).fetchone()[0] for s in STAGES}
        tot = sum(c.values()); worst = max(["lead", "engaged", "opportunity"], key=lambda s: c[s])
        res.append({"channel": ch, "leads": tot, "stalls_at": worst, "stalled_pct": round(100 * c[worst] / tot, 1) if tot else 0,
                    "recommendation": DROP_FIX[worst]})
    return {"funnel": funnel(conn), "by_channel": sorted(res, key=lambda x: -x["stalled_pct"])}

def reengagement(conn, limit=20):
    out = []
    for r in conn.execute("SELECT id,name,stage,score,grade,emails_opened,channel FROM leads WHERE stage!='customer' AND grade!='Cold' ORDER BY score DESC LIMIT ?", (limit,)):
        if r["stage"] == "lead" and r["emails_opened"] == 0: a = "No email opens: resend with a new subject line plus a WhatsApp nudge"
        elif r["stage"] == "lead": a = "Opened but silent: send a case study and ask one clear question"
        elif r["stage"] == "engaged": a = "Offer a demo slot within 48 hours"
        else: a = "Send proposal follow-up with a limited-time offer"
        out.append({"lead_id": r["id"], "name": r["name"], "channel": r["channel"], "action": a,
                    "basis": f"stage={r['stage']}, score={r['score']} ({r['grade']}), emails_opened={r['emails_opened']}"})
    return out

def attribution_report(conn):
    f, ch, cp = funnel(conn), channels(conn), campaigns(conn)
    best = max(ch, key=lambda x: x["avg_score"]); bad = [c for c in cp if c["traffic_but_fails_to_convert"]]
    L = ["# Campaign Attribution Report", "", f"Data set: **{f['visitors']:,} visitors**, **{f['lead']:,} leads**, **{f['customer']:,} customers** (simulated).", "",
         "## 1. Executive summary", "",
         f"- Best lead quality: **{best['channel']}** (average score {best['avg_score']}).",
         f"- Overall visitor-to-lead conversion is {f['visitor_to_lead_pct']}%; lead-to-customer is {f['lead_to_customer_pct']}%.",
         f"- Biggest leak after lead capture: **{f['biggest_leak_after_capture']}**."]
    L += [f"- Traffic without results: **{c['campaign']}** ({c['channel']}): {c['visitors']} visitors, {c['customers']} customers." for c in bad]
    L += ["", "## 2. Channel attribution", "", "| Channel | Visitors | Leads | Visitor→Lead | Customers | Lead→Customer | Avg score | Est. spend (₹) | Cost per customer (₹) |", "|---|---|---|---|---|---|---|---|---|"]
    L += [f"| {c['channel']} | {c['visitors']} | {c['leads']} | {c['visitor_to_lead_pct']}% | {c['customers']} | {c['lead_to_customer_pct']}% | {c['avg_score']} | {c['est_spend']:,} | {c['cost_per_customer'] if c['cost_per_customer'] else '-'} |" for c in ch]
    L += ["", "## 3. Campaign attribution", "", "| Campaign | Channel | Visitors | Leads | Customers | Per 1,000 visitors | Verdict | Basis |", "|---|---|---|---|---|---|---|---|"]
    L += [f"| {c['campaign']} | {c['channel']} | {c['visitors']} | {c['leads']} | {c['customers']} | {c['customers_per_1000_visitors']} | **{c['verdict']}** | {c['basis']} |" for c in cp]
    L += ["", "## 4. Funnel", "", "| Step | Count | Conversion | Drop-off |", "|---|---|---|---|"]
    L += [f"| {s['from']} → {s['to']} | {s['count']} | {s['conversion_pct']}% | {s['dropoff_pct']}% |" for s in f["steps"]]
    L += ["", "## 5. Recommended actions", ""]
    L += [f"- **Pause or rework {c['campaign']}** ({c['channel']}): no meaningful customers for the traffic it brings." for c in bad]
    L += [f"- **Scale {c['campaign']}** ({c['channel']}): {c['basis']}." for c in cp if c["verdict"] == "Scale"]
    L += ["- Re-engage stalled leads using `/analytics/reengagement`; each recommendation lists its basis.", "",
          "## 6. Method and assumptions", "",
          "- Verdict compares a campaign's customers per visitor with the overall rate (Scale ≥1.3x, Fix <0.8x, Pause <0.5x, needs ≥150 visitors).",
          "- Lead scores are explainable (budget, intent, engagement, channel, industry, requirement); see `app/scoring.py`.",
          "- Spend is an assumed cost per visitor per channel and is illustrative, not real billing data."]
    return "\n".join(L)
