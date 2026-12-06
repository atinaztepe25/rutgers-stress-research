"""Run: python server.py. Production: deploy behind HTTPS; mount a persistent DATA_DIR."""
import json, os, sqlite3, threading, mimetypes
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
import pandas as pd
from analysis_engine import *

DATA=Path(os.environ.get('DATA_DIR',ROOT/'data')); DATA.mkdir(parents=True,exist_ok=True)
DB=DATA/'responses.sqlite3'; LOCK=threading.Lock(); BASE=reference()
with sqlite3.connect(DB) as c:
    c.execute('CREATE TABLE IF NOT EXISTS responses (id INTEGER PRIMARY KEY, academic_group TEXT NOT NULL, year TEXT NOT NULL, answers TEXT NOT NULL)')

def live():
    with sqlite3.connect(DB) as c:
        rows=c.execute('SELECT academic_group,year,answers FROM responses').fetchall()
    extra=pd.DataFrame([[g,y,*json.loads(a)] for g,y,a in rows],columns=['group','year',*Q]); return pd.concat([BASE,extra],ignore_index=True)

# cache immutable reference calculations
BASE_DASH=dashboard(BASE)

def safe(obj):
    if isinstance(obj,dict):return {k:safe(v) for k,v in obj.items()}
    if isinstance(obj,list):return [safe(v) for v in obj]
    if isinstance(obj,float) and not np.isfinite(obj):return None
    return obj

class Handler(BaseHTTPRequestHandler):
    def respond(self,data,status=200):
        raw=json.dumps(safe(data),allow_nan=False).encode(); self.send_response(status); self.send_header('Content-Type','application/json'); self.send_header('Cache-Control','no-store'); self.send_header('Content-Length',str(len(raw))); self.end_headers();self.wfile.write(raw)
    def do_GET(self):
        u=urlparse(self.path)
        if u.path=='/api/config': return self.respond(dict(groups=GROUPS,schools=SCHOOLS,years=YEARS,questions=QUESTIONS,labels=LABELS,referenceCount=len(BASE)))
        if u.path=='/api/dashboard':
            return self.respond(dashboard(live()) if parse_qs(u.query).get('mode')==['live'] else BASE_DASH)
        files={'/':'index.html','/index.html':'index.html','/style.css':'style.css','/app.js':'app.js','/plotly.min.js':'plotly.min.js'}
        if u.path not in files: return self.respond({'error':'Not found'},404)
        f=ROOT/'static'/files[u.path]; raw=f.read_bytes();self.send_response(200); self.send_header('Content-Type',mimetypes.guess_type(str(f))[0] or 'application/octet-stream'); self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
    def do_POST(self):
        if self.path!='/api/submit':return self.respond({'error':'Not found'},404)
        try:
            size=int(self.headers.get('Content-Length','0')); assert 0<size<=10000
            body=json.loads(self.rfile.read(size)); a=body['answers']; g=body['group']; y=body['year']; assert isinstance(a,list) and len(a)==9 and all(type(v) is int and 1<=v<=5 for v in a); assert g in GROUPS and y in YEARS; assert body.get('consent') is True
        except (ValueError,KeyError,TypeError,AssertionError):return self.respond({'error':'Please complete all nine questions, background and consent.'},400)
        with LOCK:
            with sqlite3.connect(DB) as c: c.execute('INSERT INTO responses (academic_group,year,answers) VALUES (?,?,?)',(g,y,json.dumps(a)))
        return self.respond(assessment(a,g,BASE))

if __name__=='__main__':
    port=int(os.getenv('PORT','8501')); print(f'Rutgers stress research app: http://localhost:{port}',flush=True); ThreadingHTTPServer(('0.0.0.0',port),Handler).serve_forever()
