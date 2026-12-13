"""Simulated CRM connector: upserts leads into crm_records, assigns owners, maps stages to CRM status."""
import datetime
OWNERS = ["Asha", "Ravi", "Meena", "Karthik"]
STATUS = {"lead": "New", "engaged": "Working", "opportunity": "Opportunity", "customer": "Closed Won"}

def sync_lead(conn, lead_id):
    r = conn.execute("SELECT id, stage, grade FROM leads WHERE id=?", (lead_id,)).fetchone()
    status = STATUS[r["stage"]]; now = datetime.datetime.utcnow().isoformat(timespec="seconds")
    conn.execute("""INSERT INTO crm_records(lead_id,crm_id,owner,status,synced_at) VALUES(?,?,?,?,?)
        ON CONFLICT(lead_id) DO UPDATE SET status=excluded.status, synced_at=excluded.synced_at""",
        (lead_id, f"CRM-{lead_id:06d}", OWNERS[lead_id % len(OWNERS)], status, now))
    conn.commit()
    return dict(conn.execute("SELECT * FROM crm_records WHERE lead_id=?", (lead_id,)).fetchone())

def sync_all(conn):
    ids = [r[0] for r in conn.execute("SELECT id FROM leads")]
    for i in ids: sync_lead(conn, i)
    return len(ids)
