"""Run in this directory. Requires numpy and matplotlib."""
import csv
import numpy as np
import matplotlib.pyplot as plt
from concentration import exact

rng = np.random.default_rng(271226)
rows = []
draws = 10000


def summarize(name, n, target, values, weights, method):
    weights = np.asarray(weights)
    weights = weights / weights.sum()
    for label, x in [('raw', values), ('adjusted', (n*values-1)/(n-1) if n>1 else None)]:
        if x is None:
            continue
        mean = weights @ x
        var = weights @ (x-mean)**2
        rows.append(dict(scenario=name, n=n, estimator=label, method=method,
                         target=target, mean=mean, bias=mean-target, variance=var,
                         rmse=np.sqrt(var+(mean-target)**2), maximum=weights @ (x==1),
                         negative=weights @ (x < -1e-12)))


def raw(x, n):
    return (3*(x*x).sum(axis=1)-n*n)/(2*n*n)


for n in range(1,61):
    for name, p in [('equal',[1/3]*3), ('moderate',[.6,.2,.2]), ('strong',[.8,.1,.1])]:
        w, v = zip(*exact(n,p))
        summarize(name,n,round((3*np.dot(p,p)-1)/2,12),np.array([x[0] for x in v]),w,'exact')
    # Repeated pairs of edges share a recipient. Marginal distribution stays uniform.
    x = 2*rng.multinomial(n//2,[1/3]*3,draws)+rng.multinomial(n%2,[1/3]*3,draws)
    summarize('paired',n,0,raw(x,n),np.ones(draws),'MC')
    # Uniform sample from a finite, unequal pool of eligible targets.
    x = rng.multivariate_hypergeometric([54,36,18],n,size=draws)
    summarize('opportunity',n,1/12,raw(x,n),np.ones(draws),'MC')
    # Equal recipient distribution with differential retention (1,1,0.5).
    x = rng.multinomial(n,[.4,.4,.2],draws)
    summarize('selection',n,0,raw(x,n),np.ones(draws),'MC')

with open('sensitivity.csv','w',newline='') as f:
    out = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
    out.writeheader()
    out.writerows(rows)

# Reference interval coverage under a fully specified uniform iid null.
with open('coverage.csv','w',newline='') as f:
    out = csv.writer(f,lineterminator='\n')
    out.writerow(['n','null_upper95','iid_coverage','paired_coverage'])
    for n in range(1,61):
        w,x = zip(*sorted(exact(n,[1/3]*3),key=lambda z:z[1][0]))
        upper=x[np.searchsorted(np.cumsum(w),.95)][0]
        y = 2*rng.multinomial(n//2,[1/3]*3,draws)+rng.multinomial(n%2,[1/3]*3,draws)
        out.writerow([n,upper,sum(a for a,b in zip(w,x) if b[0]<=upper),np.mean(raw(y,n)<=upper)])

fig,axes=plt.subplots(2,2,figsize=(10,7),layout='constrained')
for ax,(title,metric,names,estimators) in zip(axes.flat,[
    ('A   Equal uptake','mean',['equal'],['raw','adjusted']),
    ('B   Bias by distribution','bias',['equal','moderate','strong'],['raw']),
    ('C   Error under equal uptake','rmse',['equal'],['raw','adjusted']),
    ('D   Sensitivity of raw bias','bias',['paired','opportunity','selection'],['raw'])]):
    for i,(s,e) in enumerate((s,e) for s in names for e in estimators):
        data=[r for r in rows if r['scenario']==s and r['estimator']==e]
        ax.plot([r['n'] for r in data],[r[metric] for r in data],
                color=['#124866','#c85823','#008374'][i],ls=['-','--',':'][i],
                lw=2,label=e if len(names)==1 else s)
    ax.set(title=title,xlabel='Accepted edges',ylabel=metric.upper(),xscale='log')
    ax.set_xticks([1,3,6,10,20,60],['1','3','6','10','20','60'])
    ax.grid(alpha=.2)
    ax.legend(frameon=False)
plt.rcParams['svg.fonttype']='none'
for ext in ('svg','png'):
    fig.savefig('sensitivity.'+ext,dpi=180)
