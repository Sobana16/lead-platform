"""Regenerates reports/campaign_attribution_report.md and docs/API_DOCS.md from the running code."""
import pathlib
from app.models import get_conn
from app import simulator, crm, analytics
from app.main import app
root = pathlib.Path(__file__).parent
conn = simulator.run(5000, 42, get_conn()); crm.sync_all(conn)
(root / "reports").mkdir(exist_ok=True); (root / "docs").mkdir(exist_ok=True)
(root / "reports/campaign_attribution_report.md").write_text(analytics.attribution_report(conn), encoding="utf-8")
L = ["# API Documentation", "", "Interactive docs: run the server and open `/docs` (Swagger) or `/redoc`.", "",
     "| Method | Path | Purpose |", "|---|---|---|"]
for path, ops in app.openapi()["paths"].items():
    for m, o in ops.items(): L.append(f"| {m.upper()} | `{path}` | {o.get('summary', '')} |")
L += ["", "## Example: capture a lead", "", "```bash", "curl -X POST http://127.0.0.1:8000/leads -H 'Content-Type: application/json' -d '{",
      '  "name": "Priya Nair", "email": "priya@acme.com", "phone": "+91 98765 43210", "company": "Acme Health",',
      '  "message": "We run a hospital chain and need a CRM demo asap, budget ₹5 lakh",',
      '  "channel": "LinkedIn Ads", "campaign": "ABM-Enterprise"}\'', "```", "",
      "Response (201) contains `lead` (score, grade, `reasons`), `classification` (with `evidence`), `emails` (nurture sequence) and `crm` record.",
      "Errors: `422` validation failed, `409` duplicate (same email or phone), `404` lead not found.", "",
      "## Scoring (explainable)", "", "Score = budget (0-25) + intent (0-25) + pages viewed (0-10) + emails opened (0-10) + channel quality (0-14) + industry fit (3 or 8) + clear requirement (0 or 7). Hot ≥ 75, Warm ≥ 50, else Cold. Every score returns its `reasons` list.",
      "", "## AI behaviour", "", "Set `ANTHROPIC_API_KEY` to let an LLM refine classification and write email bodies. Without it, the rule-based fallback is used and each result states its `method` and `evidence`."]
(root / "docs/API_DOCS.md").write_text("\n".join(L), encoding="utf-8"); print("reports generated")
