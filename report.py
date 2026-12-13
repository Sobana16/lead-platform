"""Answers the 5 advanced-challenge questions from the simulated data."""
from app.simulator import run
conn = run(5000)
q = lambda sql: conn.execute(sql).fetchall()
print("== 1. Channel quality (visitors -> leads -> customers) ==")
for r in q("""SELECT v.channel, COUNT(*) vis, SUM(v.became_lead) leads,
     ROUND(100.0*SUM(v.became_lead)/COUNT(*),1) v2l,
     (SELECT COUNT(*) FROM leads l WHERE l.channel=v.channel AND stage='customer') cust,
     (SELECT ROUND(AVG(score),1) FROM leads l WHERE l.channel=v.channel) avg_score
     FROM visitors v GROUP BY v.channel ORDER BY avg_score DESC"""):
    print(f"{r['channel']:<13} vis={r['vis']:<5} leads={r['leads']:<4} v2l={r['v2l']}% customers={r['cust']:<3} avg_score={r['avg_score']}")
print("\n== 2. Campaigns with traffic but poor conversion (leads/visitor < 3%, >=150 visitors) ==")
for r in q("""SELECT v.channel, v.campaign, COUNT(*) vis, ROUND(100.0*SUM(v.became_lead)/COUNT(*),2) v2l,
     (SELECT COUNT(*) FROM leads l WHERE l.campaign=v.campaign AND stage='customer') cust
     FROM visitors v GROUP BY v.campaign HAVING vis>=150 AND v2l<3 ORDER BY vis DESC"""):
    print(f"{r['campaign']:<17}({r['channel']}) visitors={r['vis']} v2l={r['v2l']}% customers={r['cust']}")
print("\n== 3. Likeliest customers: grade vs. actual conversion (model validation) ==")
for r in q("""SELECT grade, COUNT(*) n, ROUND(100.0*SUM(stage='customer')/COUNT(*),1) rate
     FROM leads GROUP BY grade ORDER BY AVG(score) DESC"""):
    print(f"{r['grade']:<5} leads={r['n']:<4} actual customer rate={r['rate']}%")
print("Top 5 open leads:")
for r in q("SELECT name,score,channel,next_action FROM leads WHERE stage!='customer' ORDER BY score DESC LIMIT 5"):
    print(f"  {r['name']} score={r['score']} via {r['channel']} -> {r['next_action']}")
print("\n== 4. Funnel drop-off ==")
vis = q("SELECT COUNT(*) c FROM visitors")[0]["c"]
c = {s: q(f"""SELECT COUNT(*) c FROM leads WHERE stage IN ({",".join("'"+x+"'" for x in o)})""")[0]["c"]
     for s, o in [("Lead", ["lead","engaged","opportunity","customer"]), ("Engaged", ["engaged","opportunity","customer"]),
                  ("Opportunity", ["opportunity","customer"]), ("Customer", ["customer"])]}
prev, name = vis, "Visitor"; print(f"Visitor {vis}")
for s, n in c.items():
    print(f"-> {s:<12}{n:<5} ({100*n/prev:.1f}% of {name}; drop-off {100-100*n/prev:.1f}%)"); prev, name = n, s
print("\n== 5. Next follow-up actions (count by action) ==")
for r in q("SELECT next_action, COUNT(*) n FROM leads WHERE stage!='customer' GROUP BY next_action ORDER BY n DESC"):
    print(f"{r['n']:<4} {r['next_action']}")
