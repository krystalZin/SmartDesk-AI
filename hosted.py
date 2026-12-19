"""Public WSGI demo. Only the current request is processed on the server."""
import json
import threading
import time
from pathlib import Path

from engine import configured, recommend, triage

ROOT = Path(__file__).resolve().parent
LOCK = threading.Lock()
attempts = []
# Only fixed, fictional examples may be shared across visitors.
examples = {'My VPN connection fails after a password change.',
            'Outlook crashes when I open it.'}
cache = {}


def guidance(message, cloud):
    local = triage(message)
    if not cloud or local['requires_review'] or not configured():
        return local
    now = time.monotonic()
    with LOCK:
        if message in cache and now - cache[message][0] < 86400:
            return dict(cache[message][1], mode='IBM watsonx.ai (cached example draft)')
        attempts[:] = [stamp for stamp in attempts if now - stamp < 86400]
        if len(attempts) >= 6 or (attempts and now - attempts[-1] < 15):
            return dict(local, mode='Local retrieval (AI demo limit reached)')
        attempts.append(now)
    result = recommend(message, True)
    if message in examples and result['mode'] == 'IBM watsonx.ai (draft)':
        with LOCK:
            cache[message] = now, result.copy()
    return result


def assets():
    html = (ROOT/'docs/index.html').read_text()
    page, script = html.split('<script>')
    script, end = script.split('</script>')
    page = page.replace('DEMO v1.0','WATSONX.AI DEMO')
    page = page.replace('maxlength="1500"', 'maxlength="250"')
    page = page.replace('<input type="checkbox" hidden disabled id="cloud"><p class="muted">This demo uses keyword matching. No live IBM calls. Refresh to reset your tickets.</p>',
                        '<label class="cloud"><input type="checkbox" id="cloud" disabled>Use IBM watsonx.ai for eligible requests</label><p class="muted" id="ai-info">Checking AI availability…</p>')
    script = script.replace("return {cloud:false};", """{
      const config=await fetch('/api/config').then(r=>r.json());
      $('ai-info').textContent=config.cloud
        ? 'Try VPN connection with AI checked. Eligible issues and the matched article go to IBM. Examples may reuse a saved draft. Refresh to clear your session.'
        : 'AI is offline. Article guidance is available. Refresh to clear your session.';
      return config;
    }""")
    script = script.replace('...route(s),id:', '''...await getGuidance(s,body.cloud),id:''')
    script += """
async function getGuidance(description,cloud){
  if(!cloud)return route(description);
  const response=await fetch('/api/guidance',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({description})});
  if(!response.ok)return {...route(description),mode:'Local retrieval (server unavailable)'};
  const result=await response.json();
  return {...result,description,status:result.requires_review?'Escalated':'Open'};
}
"""
    return {'/':('text/html',page+'<script src="/demo.js" defer></script>'+end),
            '/demo.js':('text/javascript',script)}


FILES = assets()


def application(env, start):
    def reply(data, status='200 OK', mime='application/json'):
        body = (json.dumps(data) if mime=='application/json' else data).encode()
        start(status, [('Content-Type',mime+'; charset=utf-8'),('Content-Length',str(len(body))),
                       ('Cache-Control','no-store'),('X-Content-Type-Options','nosniff'),
                       ('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")])
        return [body]

    path = env['PATH_INFO']
    if env['REQUEST_METHOD'] in ('GET','HEAD'):
        if path in FILES:
            mime, content = FILES[path]
            return reply(content, mime=mime)
        if path == '/health':
            return reply({'ready':True})
        if path == '/api/config':
            return reply({'cloud':configured()})
    if env['REQUEST_METHOD']=='POST' and path=='/api/guidance':
        try:
            size = int(env.get('CONTENT_LENGTH') or 0)
            if not 0 < size <= 2048 or env.get('CONTENT_TYPE','').split(';')[0]!='application/json':
                raise ValueError
            data = json.loads(env['wsgi.input'].read(size))
            message = data['description'].strip()
            if not 5 <= len(message) <= 250:
                raise ValueError
        except (ValueError, KeyError, AttributeError, TypeError, RecursionError):
            return reply({'error':'Invalid request'},'400 Bad Request')
        return reply(guidance(message, True))
    return reply({'error':'Not found'},'404 Not Found')
