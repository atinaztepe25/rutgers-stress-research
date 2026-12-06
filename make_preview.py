"""Generate a portable offline demo from aggregate reference statistics only."""
from analysis_engine import *
import json

def build():
    raw=reference(); d=score(raw); ds=dashboard(raw)
    config=dict(groups=GROUPS,schools=SCHOOLS,years=YEARS,questions=QUESTIONS,labels=LABELS,referenceCount=len(raw))
    sets={'All students':d,**{g:d[d.group==g] for g in GROUPS},**{'school:'+s:d[d.school==s] for s in ['SOE','RBS','SAS']}}
    refs={name:dict(n=len(v),items=[float(v[q].mean()) for q in Q],scores={k:distribution(v[k]) for k in ['overall','domain','short','long']},means={k:float(v[k].mean()) for k in ['overall','domain','short','long']}) for name,v in sets.items()}
    mock='window.OFFLINE_PREVIEW=true;\nconst PREVIEW_CONFIG='+json.dumps(config,ensure_ascii=False)+';\nconst PREVIEW_DASH='+json.dumps(ds,ensure_ascii=False)+';\nconst PREVIEW_REFS='+json.dumps(refs,ensure_ascii=False)+';\n'
    mock+=r'''
window.fetch=async function(path,opts={}){
  function response(data,ok=true){return {ok,json:async()=>data}}
  if(path==='/api/config')return response(PREVIEW_CONFIG);
  if(path.startsWith('/api/dashboard'))return response(PREVIEW_DASH);
  if(path==='/api/submit'){
    const {answers:a,group,consent}=JSON.parse(opts.body);
    if(!consent||!PREVIEW_CONFIG.groups.includes(group)||!Array.isArray(a)||a.length!==9||a.some(v=>!Number.isInteger(v)||v<1||v>5))return response({error:'Please complete the form.'},false);
    const mean=x=>x.reduce((s,v)=>s+v,0)/x.length, short=mean(a.slice(0,4)),long=mean(a.slice(4,8)),overall=mean(a),domain=mean(a.slice(0,8));
    const values={overall,domain,short,long},school=PREVIEW_CONFIG.schools[group];
    function compare(key){const r=PREVIEW_REFS[key],ans={n:r.n,items:r.items};for(const k of Object.keys(values)){const x=values[k];ans[k]={mean:r.means[k],percentile:100*r.scores[k].reduce((s,v)=>s+v.count*(Math.abs(v.score-x)<1e-7?.5:v.score<x?1:0),0)/r.n};}return ans;}
    return response({answers:a,group,school,short,long,overall,domain,index:25*(domain-1),classification:domain>3?'Under Stress':'Stress-Free',threshold:3,dominant:short>long?'Academic stress':long>short?'Career-related stress':'Balanced',comparative:a[8],comparisons:{'Your academic group':compare(group),'Your school':compare('school:'+school),'All students':compare('All students')},groups:Object.fromEntries(PREVIEW_CONFIG.groups.map(g=>[g,compare(g)]))});
  }
  return response({error:'Offline demonstration only.'},false);
};
'''
    st=ROOT/'static'
    def script(text):return '<script>'+text.replace('</script','<\\/script')+'</script>'
    html=(st/'index.html').read_text().replace('<link rel="stylesheet" href="/style.css">','<style>'+(st/'style.css').read_text()+'</style>').replace('<script defer src="/plotly.min.js"></script><script defer src="/app.js"></script>','').replace('<body>','<body><div class="preview-banner">OFFLINE PREVIEW · Real reference statistics · Test responses are not saved · Run the full application for live data collection</div>').replace('</body>',script(mock)+script((st/'plotly.min.js').read_text())+script((st/'app.js').read_text())+'</body>')
    (ROOT.parent/'Rutgers_Stress_Website_Preview.html').write_text(html,encoding='utf-8')
if __name__=='__main__':build()
