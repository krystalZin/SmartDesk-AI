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

def list_tickets():
    with connect() as c: return [dict(r) for r in c.execute('SELECT * FROM tickets ORDER BY id DESC')]

def create_ticket(description, cloud=False):
    if not isinstance(description,str) or not 5<=len(description.strip())<=1500: raise ValueError('Describe the issue in 5–1500 characters.')
    description=description.strip(); r=recommend(description,cloud); status='Escalated' if r['requires_review'] else 'Open'
    with connect() as c:
        cur=c.execute('INSERT INTO tickets(description,category,priority,team,status,recommendation,source,mode,created) VALUES(?,?,?,?,?,?,?,?,?)',(description,r['category'],r['priority'],r['team'],status,r['recommendation'],r['source'],r['mode'],now())); return dict(c.execute('SELECT * FROM tickets WHERE id=?',(cur.lastrowid,)).fetchone())

def update_ticket(ticket_id,status,resolution=None):
    if status not in STATUSES: raise ValueError('Invalid status.')
    if status=='Resolved' and resolution not in ('Self-service','Agent assisted'): raise ValueError('Select a resolution type.')
    with connect() as c:
        old=c.execute('SELECT * FROM tickets WHERE id=?',(ticket_id,)).fetchone()
        if not old: raise ValueError('Ticket not found.')
        if resolution=='Self-service' and (old['priority']=='High' or not old['source']): raise ValueError('This ticket needs specialist review.')
        stamp=(old['resolved'] or now()) if status=='Resolved' else None
        c.execute('UPDATE tickets SET status=?,resolved=?,resolution=? WHERE id=?',(status,stamp,resolution if stamp else None,ticket_id)); return dict(c.execute('SELECT * FROM tickets WHERE id=?',(ticket_id,)).fetchone())

class Handler(BaseHTTPRequestHandler):
    def respond(self,status,obj):
        body=json.dumps(obj).encode(); self.send_response(status); self.send_header('Content-Type','application/json'); self.send_header('Cache-Control','no-store'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        path=urlparse(self.path).path
        if path=='/api/tickets': return self.respond(200,list_tickets())
        if path=='/api/knowledge': return self.respond(200,KB)
        if path=='/api/evaluation':
            correct = sum(triage(message)['category']==expected for message,expected in CASES)
            return self.respond(200,dict(correct=correct,total=len(CASES)))
        if path=='/api/config': return self.respond(200,{'cloud':configured()})
        files={'/':('index.html','text/html'),'/app.js':('app.js','text/javascript'),'/style.css':('style.css','text/css')}
        if path not in files: return self.respond(404,{'error':'Not found'})
        filename,ctype=files[path]; body=(ROOT/'static'/filename).read_bytes(); self.send_response(200); self.send_header('Content-Type',ctype+'; charset=utf-8'); self.send_header('Content-Length',str(len(body))); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'"); self.end_headers(); self.wfile.write(body)
    def do_POST(self):
        try:
            if self.headers.get('Content-Type','').split(';')[0]!='application/json': return self.respond(415,{'error':'JSON required'})
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=12000: return self.respond(400,{'error':'Invalid request size'})
            data=json.loads(self.rfile.read(n)); path=urlparse(self.path).path
            if not isinstance(data,dict): raise ValueError('JSON object required.')
            if path=='/api/tickets': return self.respond(201,create_ticket(data.get('description'),data.get('cloud') is True))
            if path.startswith('/api/tickets/') and path.endswith('/status'):
                return self.respond(200,update_ticket(int(path.split('/')[3]),data.get('status'),data.get('resolution')))
            return self.respond(404,{'error':'Not found'})
        except (ValueError,TypeError,KeyError): return self.respond(400,{'error':'Invalid request or status. Check the input and try again.'})
        except Exception as e:
            print(type(e).__name__,file=sys.stderr); return self.respond(500,{'error':'Unable to complete request'})

def load_config(path=ROOT / '.env'):
    """Read only SmartDesk settings, without running shell commands."""
    if not path.is_file():
        return
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        name, _, value = line.partition('=')
        name = name.strip()
        if name not in ('WATSONX_URL', 'WATSONX_PROJECT_ID', 'WATSONX_API_KEY', 'WATSONX_MODEL_ID'):
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] in ("'", '"') and value[-1] == value[0]:
            value = value[1:-1]
        os.environ.setdefault(name, value)

if __name__=='__main__':
    load_config()
    p=argparse.ArgumentParser(); p.add_argument('--port',type=int,default=8000); args=p.parse_args(); init(); print(f'SmartDesk AI: http://127.0.0.1:{args.port}',flush=True); ThreadingHTTPServer(('127.0.0.1',args.port),Handler).serve_forever()
