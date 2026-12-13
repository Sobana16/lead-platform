"""AI layer: classify lead text + personalise email. Uses an LLM when ANTHROPIC_API_KEY is set,
otherwise a transparent rule-based fallback (so the demo never breaks)."""
import os, re, json, urllib.request

INDUSTRY_KW = {
 "SaaS": ["saas", "software", "app ", "platform", "startup", "tech", "it company"],
 "Finance": ["bank", "finance", "fintech", "loan", "insurance", "invest"],
 "Healthcare": ["hospital", "clinic", "health", "pharma", "medical"],
 "E-commerce": ["ecommerce", "e-commerce", "online store", "shopify", "d2c"],
 "Education": ["school", "college", "university", "edtech", "course"],
 "Retail": ["retail", "store", "shop", "outlet"],
 "Manufacturing": ["factory", "manufactur", "plant", "industrial"]}
INTENT_KW = [
 ("ready_to_buy", ["asap", "urgent", "immediately", "buy", "purchase", "sign up", "this week", "start now", "ready to"]),
 ("evaluating", ["demo", "pricing", "quote", "compare", "proposal", "trial", "shortlist"]),
 ("researching", ["looking for", "need", "want", "exploring", "interested", "how does"])]
MULT = {"k": 1e3, "lakh": 1e5, "lakhs": 1e5, "l": 1e5, "m": 1e6, "million": 1e6, "cr": 1e7, "crore": 1e7}
TIERS = ["<1k", "1k-5k", "5k-20k", "20k+"]
INTENTS = ["browsing", "researching", "evaluating", "ready_to_buy"]

def llm(prompt, max_tokens=400):
    """Return model text or None (no key / error) -> callers fall back to rules."""
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key: return None
    body = {"model": os.environ.get("LLM_MODEL", "claude-sonnet-5-5"), "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": prompt}]}
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", json.dumps(body).encode(),
        {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r: return json.load(r)["content"][0]["text"]
    except Exception: return None

def parse_budget(text):
    t = text.lower().replace(",", "")
    m = re.search(r"(?:₹|rs\.?|inr|\$|usd)\s*(\d+(?:\.\d+)?)\s*(k|lakhs?|l|m|million|cr|crore)?\b", t) or \
        re.search(r"(\d+(?:\.\d+)?)\s*(k|lakhs?|million|crore|cr)\b", t)
    if not m: return None
    val = float(m.group(1)) * MULT.get(m.group(2) or "", 1)
    return TIERS[0] if val < 1000 else TIERS[1] if val < 5000 else TIERS[2] if val < 20000 else TIERS[3]

def classify(message, company=""):
    """-> {industry, budget, intent, budget_stated, method, evidence}"""
    text = f"{message} {company}".lower(); ev = []
    industry = "Other"
    for ind, kws in INDUSTRY_KW.items():
        hit = next((k for k in kws if k in text), None)
        if hit: industry = ind; ev.append(f"industry '{ind}' from keyword '{hit.strip()}'"); break
    intent = "browsing"
    for lvl, kws in INTENT_KW:
        hit = next((k for k in kws if k in text), None)
        if hit: intent = lvl; ev.append(f"intent '{lvl}' from keyword '{hit}'"); break
    budget = parse_budget(message); stated = budget is not None
    ev.append(f"budget tier '{budget}' parsed from text" if stated else "no budget stated, defaulted to lowest tier")
    out = {"industry": industry, "budget": budget or "<1k", "intent": intent, "budget_stated": stated, "method": "rules", "evidence": ev}
    raw = llm("Classify this sales enquiry. Reply ONLY JSON with keys industry (one of SaaS, Finance, Healthcare, "
              "E-commerce, Education, Retail, Manufacturing, Other), budget (one of <1k, 1k-5k, 5k-20k, 20k+), intent "
              f"(one of browsing, researching, evaluating, ready_to_buy).\nEnquiry: {message}\nCompany: {company}", 150)
    if raw:
        try:
            d = json.loads(raw[raw.index("{"):raw.rindex("}") + 1])
            if d.get("industry") in list(INDUSTRY_KW) + ["Other"]: out["industry"] = d["industry"]
            if d.get("budget") in TIERS and stated is False: out["budget"] = d["budget"]
            if d.get("intent") in INTENTS: out["intent"] = d["intent"]
            out["method"] = "llm"; out["evidence"].append("fields refined by LLM")
        except Exception: pass
    return out
