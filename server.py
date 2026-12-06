"""HTTPS hosting via Render; Supabase credentials are server-side only."""
import json, os, threading, mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, urlencode
from urllib.request import Request, urlopen
import pandas as pd
from analysis_engine import *

BASE=reference(); BASE_DASH=dashboard(BASE); LOCK=threading.Lock()
URL=os.getenv('SUPABASE_URL','').rstrip('/')
KEY=os.getenv('SUPABASE_SECRET_KEY','') or os.getenv('SUPABASE_SERVICE_ROLE_KEY','')
SCHOOL_NAMES={'SOE':'School of Engineering (SOE)','RBS':'Rutgers Business School (RBS)','SAS':'School of Arts and Sciences (SAS)','SEBS':'School of Environmental and Biological Sciences (SEBS)'}

def configured(): return bool(URL and KEY)

def db(method,query='',data=None):
    if not configured(): raise RuntimeError('Database not configured')
    headers={'apikey':KEY,'Content-Type':'application/json','Prefer':'return=minimal'}
    if not KEY.startswith('sb_secret_'): headers['Authorization']='Bearer '+KEY
    req=Request(URL+'/rest/v1/survey_responses'+query, data=json.dumps(data).encode() if data is not None else None,method=method,headers=headers)
    with urlopen(req,timeout=20) as r:
        raw=r.read(); return json.loads(raw) if raw else None

def live():
    if not configured(): return BASE.copy()
    rows=[]; last=0
    while True:
        page=db('GET','?'+urlencode({'select':'id,school,academic_year,'+','.join(Q),'id':'gt.'+str(last),'order':'id.asc','limit':500}))
        if not page: break
        rows.extend(page); last=page[-1]['id']
    extra=pd.DataFrame([[r['school'],r['academic_year'],*[r[q] for q in Q]] for r in rows],columns=['group','year',*Q]); return pd.concat([BASE,extra],ignore_index=True) if rows else BASE.copy()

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
        if u.path=='/api/config': return self.respond(dict(groups=SCHOOL_GROUPS,schools=SCHOOLS,schoolNames=SCHOOL_NAMES,years=YEARS,questions=QUESTIONS,labels=LABELS,referenceCount=len(BASE),storageReady=configured()))
        if u.path=='/api/dashboard':
            try: return self.respond(dashboard(live(),by_school=True) if parse_qs(u.query).get('mode')==['live'] else BASE_DASH)
            except Exception: return self.respond({'error':'Could not load the live database. Please try again later.'},503)
        files={'/':'index.html','/index.html':'index.html','/style.css':'style.css','/app.js':'app.js','/plotly.min.js':'plotly.min.js'}
        if u.path not in files: return self.respond({'error':'Not found'},404)
        f=ROOT/'static'/files[u.path]
        if not f.is_file(): return self.respond({'error':'Not found'},404)
        raw=f.read_bytes(); self.send_response(200); self.send_header('Content-Type',mimetypes.guess_type(str(f))[0] or 'application/octet-stream'); self.send_header('Cache-Control','no-cache'); self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
    def do_POST(self):
        if self.path!='/api/submit':return self.respond({'error':'Not found'},404)
        try:
            size=int(self.headers.get('Content-Length','0')); assert 0<size<=10000
            body=json.loads(self.rfile.read(size)); a=body['answers']; g=body['group']; y=body['year']; major=body['major'].strip(); assert isinstance(a,list) and len(a)==9 and all(type(v) is int and 1<=v<=5 for v in a); assert g in SCHOOL_GROUPS and y in YEARS and 0<len(major)<=150; assert body.get('consent') is True
        except (ValueError,KeyError,TypeError,AttributeError,AssertionError):return self.respond({'error':'Please complete all nine questions, school, major, standing and consent.'},400)
        if not configured(): return self.respond({'error':'Survey storage is not configured yet. No response was saved.'},503)
        try:
            with LOCK:
                result=assessment(a,g,live())
                db('POST',data={'school':g,'major':major,'academic_year':y,**dict(zip(Q,a))})
            return self.respond(result)
        except Exception: return self.respond({'error':'The database did not confirm the submission. Please contact the research team before retrying.'},503)

if __name__=='__main__':
    port=int(os.getenv('PORT','8501')); print(f'Rutgers stress research app: http://localhost:{port}',flush=True); ThreadingHTTPServer(('0.0.0.0',port),Handler).serve_forever()
