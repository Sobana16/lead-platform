"""SQLite schema + helpers (stdlib only, zero setup)."""
import sqlite3, pathlib, os
DB_PATH = pathlib.Path(os.environ.get("LEADS_DB", pathlib.Path(__file__).resolve().parent.parent / "leads.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS visitors(
  id INTEGER PRIMARY KEY, channel TEXT, campaign TEXT, device TEXT,
  pages INTEGER, seconds INTEGER, became_lead INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS leads(
  id INTEGER PRIMARY KEY, visitor_id INTEGER, email TEXT UNIQUE, name TEXT,
  industry TEXT, budget TEXT, intent TEXT, requirement TEXT,
  phone TEXT, company TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
  channel TEXT, campaign TEXT, pages INTEGER, emails_opened INTEGER,
  stage TEXT DEFAULT 'lead',            -- lead|engaged|opportunity|customer
  score INTEGER, grade TEXT, reasons TEXT, next_action TEXT);
CREATE TABLE IF NOT EXISTS emails(
  id INTEGER PRIMARY KEY, lead_id INTEGER, step INTEGER, day INTEGER,
  subject TEXT, body TEXT, status TEXT, method TEXT);
CREATE TABLE IF NOT EXISTS crm_records(
  lead_id INTEGER PRIMARY KEY, crm_id TEXT, owner TEXT, status TEXT, synced_at TEXT);
"""

def get_conn(path=None):
    conn = sqlite3.connect(path or DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn

def reset(conn):
    conn.executescript("DROP TABLE IF EXISTS leads; DROP TABLE IF EXISTS visitors; DROP TABLE IF EXISTS emails; DROP TABLE IF EXISTS crm_records;")
    conn.executescript(SCHEMA)
