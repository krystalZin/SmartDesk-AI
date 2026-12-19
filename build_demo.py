"""Build an offline demo from a fresh synthetic database only."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json,re
import app,engine,evaluate

def build():
    root=Path(__file__).resolve().parent
    static=root/'static'
    old=app.DB
    try:
        with TemporaryDirectory() as d:
            app.DB=Path(d)/'sample.db'
            app.init()
            rows=app.list_tickets()
            assert all(t['sample'] for t in rows)
    finally:
        app.DB=old
    data=json.dumps(dict(records=rows,kb=engine.KB,ignored=sorted(engine.STOP),cases=evaluate.CASES)).replace('<',r'\u003c')
    js=(static/'app.js').read_text()
    js=js[:js.index('async function api')]+js[js.index('function notice'):]
    js=js.replace("'Local demo'","'Browser demo v1.0'")
    html=(static/'index.html').read_text()
    html=html.replace('<link rel="stylesheet" href="/style.css">','<style>'+(static/'style.css').read_text()+'</style>')
    html=re.sub('<label class="cloud">.*?</label>','<input type="checkbox" hidden disabled id="cloud"><p class="muted">This demo uses keyword matching. No live IBM calls. Refresh to reset your tickets.</p>',html)
    html=html.replace('DEMO WORKSPACE','DEMO v1.0')
    script='const {records,kb,ignored,cases}='+data+';\n'+(root/'portfolio.js').read_text()+js
    html=html.replace('<script src="/app.js" defer></script>','<script>'+script+'</script>')
    assert 'fetch(' not in html and 'src="/' not in html
    (root/'docs').mkdir(exist_ok=True)
    (root/'docs/index.html').write_text(html)

if __name__=='__main__':
    build()
