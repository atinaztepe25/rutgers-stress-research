"""Statistical engine for IE 320. No personal identifiers enter this application."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm

ROOT=Path(__file__).resolve().parent
GROUPS=['Computer & Electrical Engineering','Finance','Industrial & Systems Engineering','Mechanical Engineering','SAS']
SHORT=['ECE','Finance','ISE','ME','SAS']
SCHOOLS=dict(zip(GROUPS,['SOE','RBS','SOE','SOE','SAS']))
SCHOOL_GROUPS=['SOE','RBS','SAS','SEBS']
SCHOOLS.update({s:s for s in SCHOOL_GROUPS})
YEARS=['Freshman','Sophomore','Junior','Senior','Prefer not to say']
Q=[f'q{i}' for i in range(1,10)]
LABELS=['Academic workload','Insufficient sleep','School–life balance','Grades & expectations','Future job stability','AI reducing opportunities','College degree ROI','AI diminishing skills','Career vs. academic stress']
QUESTIONS=[
'I feel pressured by my academic workload, such as assignments, exams, and deadlines.',
'Insufficient sleep significantly increases my stress levels as a college student.',
'I feel overwhelmed by balancing my academic responsibilities with my personal life.',
'I worry about maintaining good grades and meeting academic expectations.',
'I feel stressed about my ability to find a stable job after graduating from college.',
'I worry that advancements in artificial intelligence (AI) will reduce job opportunities in my intended career field.',
'I am concerned that my college degree may not provide enough career or financial benefits to justify the time and money invested.',
'I feel anxious that the skills I am learning in college may become less valuable due to AI and workplace automation.',
'Concerns about my future career cause me more stress than my current academic responsibilities.']

def reference():
    return pd.read_csv(ROOT/'reference.csv')

def score(df):
    df=df.copy(); df[Q]=df[Q].astype(float)
    df['short']=df[Q[:4]].mean(axis=1)
    df['long']=df[Q[4:8]].mean(axis=1)
    df['overall']=df[Q].mean(axis=1) # matches supplied report
    df['domain']=df[Q[:8]].mean(axis=1) # excludes comparative question
    df['difference']=df.short-df.long
    df['school']=df.group.map(SCHOOLS)
    return df

def summary(x):
    x=np.asarray(x,float); n=len(x)
    if not n: return dict(n=0,mean=None,sd=None,variance=None,median=None,min=None,max=None,se=None,ci=None)
    m=float(x.mean()); sd=float(x.std(ddof=1)) if n>1 else None
    se=sd/np.sqrt(n) if sd is not None else None
    margin=float(stats.t.ppf(.975,n-1)*se) if se is not None else None
    return dict(n=n,mean=m,sd=sd,variance=sd**2 if sd is not None else None,median=float(np.median(x)),min=float(x.min()),max=float(x.max()),se=se,ci=[m-margin,m+margin] if margin is not None else None)

def describe(d):
    return dict(n=len(d),overall=summary(d.overall),short=summary(d.short),long=summary(d.long),domain=summary(d.domain),items=[summary(d[q]) for q in Q],years={str(k):int(v) for k,v in d.year.value_counts().items()})

def paired(d):
    a=summary(d.difference)
    if len(d)<2: return dict(**a,t=None,p=None,df=max(0,len(d)-1),short=summary(d.short)['mean'],long=summary(d.long)['mean'])
    t=stats.ttest_rel(d.short,d.long)
    return dict(**a,t=float(t.statistic),p=float(t.pvalue),df=len(d)-1,short=float(d.short.mean()),long=float(d.long.mean()))

def one_sample(d):
    t=stats.ttest_1samp(d.overall,3)
    return dict(t=float(t.statistic),p=float(t.pvalue),df=len(d)-1,benchmark=3)

def anova(d,groups=GROUPS):
    gs=[d.loc[d.group==g,'overall'].to_numpy() for g in groups if (d.group==g).sum()>0]; n=len(d); k=len(gs); grand=d.overall.mean()
    if k<2 or n<=k: return dict.fromkeys(['ssb','ssw','sst','dfb','dfw','msb','msw','f','p','critical','eta2'])
    ssb=sum(len(a)*(a.mean()-grand)**2 for a in gs); ssw=sum(((a-a.mean())**2).sum() for a in gs); f,p=stats.f_oneway(*gs)
    return dict(ssb=float(ssb),ssw=float(ssw),sst=float(ssb+ssw),dfb=k-1,dfw=n-k,msb=float(ssb/(k-1)),msw=float(ssw/(n-k)),f=float(f),p=float(p),critical=float(stats.f.ppf(.95,k-1,n-k)),eta2=float(ssb/(ssb+ssw)) if ssb+ssw else None)

def regression(d,outcome,predictors):
    x=sm.add_constant(d[predictors],has_constant='add'); y=d[outcome]
    if len(d)<=len(predictors)+1 or np.linalg.matrix_rank(x.to_numpy())<len(predictors)+1: return None
    m=sm.OLS(y,x).fit(); ci=m.conf_int(); names={'const':'Intercept','short':'Academic stress',**dict(zip(Q,LABELS))}
    return dict(n=len(d),r2=float(m.rsquared),adjusted=float(m.rsquared_adj),f=float(m.fvalue),p=float(m.f_pvalue),rmse=float(np.sqrt(m.mse_resid)),df=float(m.df_resid),coefficients=[dict(name=names[k],key=k,b=float(m.params[k]),se=float(m.bse[k]),t=float(m.tvalues[k]),p=float(m.pvalues[k]),lo=float(ci.loc[k,0]),hi=float(ci.loc[k,1])) for k in m.params.index])

def distribution(x,scale=9):
    # Scores are discrete; aggregate counts instead of exposing individual records.
    return [dict(score=float(k),count=int(v)) for k,v in pd.Series(x).round(8).value_counts().sort_index().items()]

def dashboard(df,by_school=False):
    d=score(df); names=SCHOOL_GROUPS if by_school else GROUPS
    if by_school: d['group']=d['school']
    groups={g:d[d.group==g] for g in names}; allsets={'All students':d,**groups}; schools={s:d[d.school==s] for s in (SCHOOL_GROUPS if by_school else ['SOE','RBS','SAS'])}
    desc={k:describe(v) for k,v in allsets.items()}; school_desc={k:describe(v) for k,v in schools.items()}
    regs={k:regression(v,'overall',Q[:8]) for k,v in allsets.items()}
    valid=regression(d,'q9',Q[:8]); job=regression(d,'q5',['q6','q7','q8','short']); simple=regression(d,'long',['short'])
    # Aggregate 2D observations for scatterplot (not row-level records).
    scatter=[dict(x=float(a),y=float(b),n=int(n)) for (a,b),n in d.groupby(['short','long']).size().items()]
    return dict(n=len(d),descriptive=desc,schools=school_desc,paired={k:paired(v) for k,v in allsets.items()},benchmark=one_sample(d),anova=anova(d,names),regressions=regs,relative=valid,job=job,simple=simple,scatter=scatter,distributions={k:distribution(v.overall) for k,v in allsets.items()},likert={k:[[int((v[q]==j).sum()) for j in range(1,6)] for q in Q] for k,v in allsets.items()},groups=names,shortNames=names if by_school else SHORT,labels=LABELS)

def assessment(answers,group,df):
    a=np.asarray(answers,float); s=float(a[:4].mean()); l=float(a[4:8].mean()); overall=float(a.mean()); domain=float(a[:8].mean()); d=score(df); school=SCHOOLS[group]
    def compare(sub):
        result={}
        for k,value in [('overall',overall),('domain',domain),('short',s),('long',l)]:
            x=sub[k].to_numpy(); result[k]=dict(mean=None,percentile=None) if not len(x) else dict(mean=float(x.mean()),percentile=float(100*((x<value).sum()+.5*np.isclose(x,value).sum())/len(x)))
        return dict(n=len(sub),items=[float(sub[q].mean()) if len(sub) else None for q in Q],**result)
    if group in SCHOOL_GROUPS:
        return dict(answers=answers,group=group,school=school,short=s,long=l,overall=overall,domain=domain,index=25*(domain-1),classification='Under Stress' if domain>3 else 'Stress-Free',threshold=3,dominant='Academic stress' if s>l else 'Career-related stress' if l>s else 'Balanced',comparative=int(a[8]),comparisons={'Your school':compare(d[d.school==school]),'All students':compare(d)},groups={g:compare(d[d.school==g]) for g in SCHOOL_GROUPS})
    return dict(answers=answers,group=group,school=school,short=s,long=l,overall=overall,domain=domain,index=25*(domain-1),classification='Under Stress' if domain>3 else 'Stress-Free',threshold=3,dominant='Academic stress' if s>l else 'Career-related stress' if l>s else 'Balanced',comparative=int(a[8]),comparisons={'Your academic group':compare(d[d.group==group]),'Your school':compare(d[d.school==school]),'All students':compare(d)},groups={g:compare(d[d.group==g]) for g in GROUPS})
