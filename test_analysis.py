import math
from analysis_engine import *

def check(a,b,tol=1e-7):assert math.isclose(a,b,abs_tol=tol,rel_tol=tol),(a,b)

d=reference(); assert len(d)==160; assert d.group.value_counts().to_dict()==dict(zip(GROUPS,[32,30,30,30,38])); assert d[Q].isin(range(1,6)).all().all(); assert list(d.columns)==['group','year',*Q]
assert np.allclose(d[Q].mean(),[3.6125,3.7,3.525,4.1125,3.84375,3.2375,3.0875,3.15,3.28125])
r=dashboard(d); s=r['descriptive']['All students'];check(s['overall']['mean'],3.505555556);check(s['overall']['sd'],.7705867029);check(s['short']['mean'],3.7375);check(s['long']['mean'],3.3296875);check(r['paired']['All students']['t'],6.083356784);check(r['anova']['f'],2.796020788);check(r['anova']['p'],.028087704);check(r['regressions']['All students']['r2'],.97836903)
for g,expected in zip(GROUPS,[.982307,.977139,.986691,.979267,.987117]):check(r['regressions'][g]['r2'],expected,1e-6)
a=assessment([3,3,3,3,4,4,4,4,4],GROUPS[1],d);check(a['domain'],3.5);check(a['index'],62.5);assert a['classification']=='Under Stress';assert assessment([3]*9,GROUPS[0],d)['classification']=='Stress-Free';assert all(0<=x['domain']['percentile']<=100 for x in a['comparisons'].values()); print('All reference, inference and assessment tests passed.')
