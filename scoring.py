"""Explainable lead scoring: 0-100, every point is traceable to a reason."""
BUDGET_PTS  = {"<1k": 2, "1k-5k": 10, "5k-20k": 18, "20k+": 25}
INTENT_PTS  = {"browsing": 2, "researching": 10, "evaluating": 19, "ready_to_buy": 25}
CHANNEL_PTS = {"LinkedIn Ads": 14, "Email": 12, "Organic SEO": 11,
               "Google Ads": 10, "Facebook Ads": 4, "Instagram": 3}   # campaign-quality prior (0-15)
TARGET_INDUSTRIES = {"SaaS", "Finance", "Healthcare", "E-commerce"}

def score_lead(lead):
    reasons, total = [], 0
    def add(pts, why):
        nonlocal total; total += pts; reasons.append(f"{pts:+d} {why}")
    add(BUDGET_PTS[lead["budget"]], f"budget {lead['budget']}")
    add(INTENT_PTS[lead["intent"]], f"buying intent '{lead['intent']}'")
    add(min(lead["pages"], 10), f"{lead['pages']} pages viewed (max 10)")
    add(lead["emails_opened"] * 2, f"{lead['emails_opened']} emails opened (2 pts each)")
    add(CHANNEL_PTS.get(lead["channel"], 6), f"source channel {lead['channel']}")
    add(8 if lead["industry"] in TARGET_INDUSTRIES else 3, f"industry {lead['industry']}")
    add(7 if len(lead.get("requirement", "")) > 10 else 0, "clear requirement stated")
    grade = "Hot" if total >= 75 else "Warm" if total >= 50 else "Cold"
    return {"score": total, "grade": grade, "reasons": reasons,
            "next_action": next_action(lead, grade)}

def next_action(lead, grade):
    if lead.get("stage") == "customer": return "Upsell / request referral"
    if grade == "Hot":  return "Sales call within 24h + tailored proposal"
    if grade == "Warm" and lead["emails_opened"] >= 2: return "Send case study + demo invite"
    if grade == "Warm": return "Re-engage: new subject line, retarget with ads"
    return "Low-touch newsletter; re-score after 30 days"
