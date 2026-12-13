# LeadPulse: AI-Powered Lead Generation, Funnel and Conversion Intelligence Platform

Captures website visitors, qualifies leads with AI, scores them with an explainable model, nurtures them by email, syncs to a (simulated) CRM and shows funnel and campaign performance in a dashboard.

## Run it
```bash
pip install -r requirements.txt
uvicorn app.main:app --reload          # http://127.0.0.1:8000
python -m pytest -v                    # tests
python generate_reports.py             # regenerates the report and API docs
python report.py                       # console answers to the 5 advanced-challenge questions
```
Optional: `export ANTHROPIC_API_KEY=...` enables LLM classification and email writing. Without it, a rule-based fallback runs and every result shows its `method` and `evidence`.

## Demo flow (5 minutes)
1. Open `/live` and press **Simulate 5,000 visitors** (funnel, channels, campaigns, top leads, follow-ups).
2. Open `/dashboard` for the animated live simulation, Sankey flow, copilot chat and budget simulator.
3. Open `/` (try `/?utm_source=linkedin&utm_campaign=ABM-Enterprise`), submit the form and see the score and reasons.
4. Open `/docs` to try the API.

## Screenshots
| | |
|---|---|
| Landing page with UTM tracking | `screenshots/01_landing_page.png` |
| API-connected dashboard | `screenshots/02_api_dashboard.png` |
| Live simulation, Sankey, copilot, budget simulator | `screenshots/03_live_simulation_sankey.png` |
| Lead captured, AI classification and explainable score | `screenshots/04_lead_captured_ai_score.png` |

## Requirement map
| Task requirement | Where |
|---|---|
| 1 Landing page + capture | `static/index.html`, `POST /leads` |
| 2 Validation, duplicates, source tracking | `LeadIn` validators, 409 on duplicate email/phone, `/track` + UTM |
| 3 AI classification (industry, requirement, budget, intent) | `app/ai.py` |
| 4 Behavioural + campaign scoring | `app/scoring.py`, `POST /leads/{id}/events/email-open` |
| 5 Automated nurture workflow | `app/nurture.py` (Day 0 / follow-ups by grade) |
| 6 AI-personalised email | `app/nurture.py` (LLM or template) |
| 7 Funnel analytics | `GET /analytics/funnel` |
| 8 Drop-off + re-engagement | `GET /analytics/dropoff`, `/analytics/reengagement` |
| 9 CRM connector | `app/crm.py`, `/crm/sync`, `/crm/records` |
| 10 Dashboard | `static/live.html` (API), `static/dashboard.html` (simulation) |
| Advanced challenge: 5,000 visitors | `app/simulator.py`, `POST /simulate`, `report.py` |
| Explainable basis | every lead has `reasons`; every campaign verdict has `basis` |

## Deliverables
- Platform and engines: `app/`, `static/`
- Campaign attribution report: `reports/campaign_attribution_report.pdf` (same content in `.md`)
- API documentation: `docs/API_DOCS.md` (plus live Swagger at `/docs`)
- Test report: `reports/test_report.md`

## Notes and assumptions
- Visitors, leads and outcomes are simulated; channel costs are illustrative.
- `POST /simulate` resets the database. Run it before adding real leads.
- SQLite is used for zero setup; swap in Postgres for production.
