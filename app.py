"""SmartDesk AI: local-only proof of concept. Python 3.10+, no dependencies."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from datetime import datetime, timedelta, timezone
import sqlite3, json, os, sys, random, argparse
from urllib.parse import urlparse
from evaluate import CASES
from engine import triage, KB, recommend, configured
ROOT=Path(__file__).resolve().parent
DB=Path(os.environ.get('SMARTDESK_DB', ROOT/'data'/'smartdesk.db'))
STATUSES=('Open','In progress','Resolved','Escalated')
def now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
def connect():
    DB.parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(DB,timeout=10); c.row_factory=sqlite3.Row; return c

def init():
    with connect() as c:
        c.execute('''CREATE TABLE IF NOT EXISTS tickets(id INTEGER PRIMARY KEY, description TEXT NOT NULL, category TEXT NOT NULL, priority TEXT NOT NULL, team TEXT NOT NULL, status TEXT NOT NULL, recommendation TEXT NOT NULL, source TEXT, mode TEXT NOT NULL, created TEXT NOT NULL, resolved TEXT, resolution TEXT, sample INTEGER NOT NULL DEFAULT 0)''')
        c.execute('CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT)')
        # Repair only synthetic records generated with inconsistent routing.
        c.execute("""UPDATE tickets SET status=CASE WHEN status='Open' THEN 'Escalated' ELSE status END,
                     resolution=CASE WHEN status='Resolved' THEN 'Agent assisted' ELSE resolution END
                     WHERE sample=1 AND priority='High' AND (status='Open' OR resolution='Self-service')""")
        if c.execute("SELECT 1 FROM settings WHERE key='seeded'").fetchone(): return
        rng=random.Random(27)
        examples=['VPN connection fails from home','Forgot my password','MFA authenticator not working','Outlook crashes when opened','Suspicious phishing email','Install approved software','WiFi disconnected','Laptop is slow','Printer does not print','Shared drive permission denied']
        for i in range(120):
            desc=examples[i%len(examples)]; r=recommend(desc); created=datetime.now(timezone.utc)-timedelta(days=rng.randrange(1,15),hours=rng.randrange(12)); status=rng.choices(STATUSES,[14,12,64,10])[0]; resolved=(created+timedelta(minutes=rng.randrange(5,180))).isoformat(timespec='seconds') if status=='Resolved' else None
            resolution=rng.choice(['Self-service','Agent assisted']) if resolved else None
            if r['requires_review']:
                if status=='Open': status='Escalated'
                if resolved: resolution='Agent assisted'
            c.execute('INSERT INTO tickets(description,category,priority,team,status,recommendation,source,mode,created,resolved,resolution,sample) VALUES(?,?,?,?,?,?,?,?,?,?,?,1)',(desc,r['category'],r['priority'],r['team'],status,r['recommendation'],r['source'],r['mode'],created.isoformat(timespec='seconds'),resolved,resolution))
        c.execute("INSERT INTO settings VALUES('seeded','1')")
