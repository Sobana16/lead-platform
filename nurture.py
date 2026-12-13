"""Automated email nurture workflow with personalised content (simulated sending)."""
from .ai import llm

SEQ = {  # grade -> [(day offset, subject template)]
 "Hot":  [(0, "Let’s talk this week, {first}"), (1, "A tailored proposal for your {industry} team"), (3, "Can we lock in a time, {first}?")],
 "Warm": [(0, "{first}, a short guide for {industry} teams"), (2, "How teams like yours use lead scoring"), (5, "Ready for a 15-minute demo?")],
 "Cold": [(0, "Welcome, {first}"), (7, "Resources you may find useful"), (21, "Still interested, {first}?")]}
BODY = {
 "Hot": ["Hi {first}, thanks for reaching out about “{req}”. I’d like to book a 20-minute call this week. Reply with a time that suits you.",
         "Hi {first}, I’ve put together a proposal based on what you told us ({req}). Happy to walk you through it.",
         "Hi {first}, just checking in. We can hold a slot for you this week if you’d like to move forward."],
 "Warm": ["Hi {first}, thanks for your interest. Here is a short guide on how {industry} teams approach this: “{req}”.",
          "Hi {first}, a quick case study from a company similar to yours that solved the same problem.",
          "Hi {first}, would a 15-minute demo help you decide? Pick any slot that works."],
 "Cold": ["Hi {first}, welcome! We’ll share a few useful resources over the next weeks.",
          "Hi {first}, here are our most-read articles for {industry} teams.",
          "Hi {first}, are you still exploring this? Reply and tell us what you need."]}

def build(lead, step, day):
    first = (lead["name"] or "there").split()[0]; req = (lead["requirement"] or "your enquiry")[:80]
    ctx = dict(first=first, industry=lead["industry"], req=req)
    subject = SEQ[lead["grade"]][step][1].format(**ctx)
    body = BODY[lead["grade"]][step].format(**ctx); method = "template"
    ai = llm(f"Write a friendly 3-sentence sales email body (no subject) to {first} from the {lead['industry']} industry "
             f"({lead['grade']} lead, intent {lead['intent']}) who wrote: '{req}'. Day {day} of a nurture sequence.", 200)
    if ai: body, method = ai.strip(), "llm"
    return subject, body, method

def start_workflow(conn, lead_id):
    lead = dict(conn.execute("SELECT * FROM leads WHERE id=?", (lead_id,)).fetchone())
    conn.execute("DELETE FROM emails WHERE lead_id=?", (lead_id,))
    for i, (day, _) in enumerate(SEQ[lead["grade"]]):
        subj, body, m = build(lead, i, day)
        conn.execute("INSERT INTO emails(lead_id,step,day,subject,body,status,method) VALUES(?,?,?,?,?,?,?)",
                     (lead_id, i + 1, day, subj, body, "sent" if day == 0 else "scheduled", m))
    conn.commit(); return emails(conn, lead_id)

def emails(conn, lead_id):
    return [dict(r) for r in conn.execute("SELECT * FROM emails WHERE lead_id=? ORDER BY step", (lead_id,))]
