# API Documentation

Interactive docs: run the server and open `/docs` (Swagger) or `/redoc`.

| Method | Path | Purpose |
|---|---|---|
| POST | `/track` | Track a website visit (returns visitor_id) |
| POST | `/leads` | Capture a lead: validate, dedupe, AI-classify, score, nurture, CRM sync |
| GET | `/leads` | List leads, highest score first (filter by grade/stage) |
| GET | `/leads/{lead_id}` | Lead detail with explainable score reasons |
| POST | `/leads/{lead_id}/events/email-open` | Record an email open (behavioural re-score) |
| POST | `/leads/{lead_id}/stage` | Move a lead to a funnel stage |
| POST | `/leads/{lead_id}/nurture` | (Re)generate the personalised email sequence |
| POST | `/crm/sync` | Push all leads to the simulated CRM |
| GET | `/crm/records` | List simulated CRM records |
| POST | `/simulate` | Reset data and simulate N visitors across channels (default 5,000) |
| GET | `/analytics/funnel` | Visitor-to-lead and lead-to-customer funnel |
| GET | `/analytics/channels` | Channel quality and attribution |
| GET | `/analytics/campaigns` | Campaign attribution with scale/pause verdicts |
| GET | `/analytics/dropoff` | Where leads drop out, per channel, with fixes |
| GET | `/analytics/reengagement` | Next follow-up action for stalled leads |
| GET | `/reports/attribution` | Campaign attribution report (Markdown) |

## Example: capture a lead

```bash
curl -X POST http://127.0.0.1:8000/leads -H 'Content-Type: application/json' -d '{
  "name": "Priya Nair", "email": "priya@acme.com", "phone": "+91 98765 43210", "company": "Acme Health",
  "message": "We run a hospital chain and need a CRM demo asap, budget ₹5 lakh",
  "channel": "LinkedIn Ads", "campaign": "ABM-Enterprise"}'
```

Response (201) contains `lead` (score, grade, `reasons`), `classification` (with `evidence`), `emails` (nurture sequence) and `crm` record.
Errors: `422` validation failed, `409` duplicate (same email or phone), `404` lead not found.

## Scoring (explainable)

Score = budget (0-25) + intent (0-25) + pages viewed (0-10) + emails opened (0-10) + channel quality (0-14) + industry fit (3 or 8) + clear requirement (0 or 7). Hot ≥ 75, Warm ≥ 50, else Cold. Every score returns its `reasons` list.

## AI behaviour

Set `ANTHROPIC_API_KEY` to let an LLM refine classification and write email bodies. Without it, the rule-based fallback is used and each result states its `method` and `evidence`.