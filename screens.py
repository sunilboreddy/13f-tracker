"""Copy the latest figures from data/flows.json into the three prototype screens. Re-run after build.py."""
import json,re
from pathlib import Path
ROOT=Path(__file__).parent; D=json.loads((ROOT/"data"/"flows.json").read_text()); Q=D["quarters"][1:]
core=[f for f in D["firms"] if f["group"]=="core"]; firms=core+[f for f in D["firms"] if f["group"]!="core"]; nc=len(core); names=lambda q:f"Q{int(q[5:7])//3} {q[:4]}"
use={}
def ix(i): return use.setdefault(i,len(use))
def pairs(L): return list(zip(L[::2],L[1::2]))
flow,net,count,new,rest=[],[],[],[],[]
for q in Q:
    a,n,c,l,o=[],[],[],[],[]
    for k,f in enumerate(firms):
        P=pairs(D["flows"][q][f["id"]]); n.append(round(sum(v for _,v in P))); c.append(len(P)); up=[p for p in P if p[1]>0]; dn=[p for p in P if p[1]<0]
        keep=P if k<nc else up[:12]+dn[:12]                       # systematic funds: only their largest moves are listed
        a.append([y for i,v in keep for y in(ix(i),v)]); l.append([y for i,v in pairs(D["listed"][q][f["id"]]) for y in(ix(i),v)])
        j=D["quarters"].index(q); o.append([f[x][j] if x in f else 0 for x in("calls","puts","own")])
    flow.append(a); net.append(n); count.append(c); new.append(l); rest.append(o)
order=sorted(use,key=use.get); js=lambda x:json.dumps(x,separators=(",",":"),ensure_ascii=False).replace("</","<\\/")
SECT=[[sum(v for f in core for i,v in pairs(D["flows"][q][f["id"]]) if D["stocks"][i][1]==s) for q in Q] for s in range(len(D["sectors"]))]
used=[s for s in range(len(D["sectors"])) if any(SECT[s])]
short=[f["name"].replace("Duquesne Family Office","Duquesne") for f in firms]
buy=[[round(sum(v for _,v in pairs(D["flows"][Q[-1]][f["id"]]) if v*g>0)*g) for g in(1,-1)] for f in core]
blocks={"Main.dc.html":dict(FIRMS=short,CORE_N=nc,SECTORS=D["sectors"],STOCKS=[D["stocks"][i] for i in order],Q=[names(q) for q in Q],FLOW=flow,NET=net,COUNT=count,NEW=new,REST=rest),
 "Firms.dc.html":dict(FIRMS=short[:nc],TRADES=buy,QUARTER=names(Q[-1])),
 "Timeline.dc.html":dict(SECTORS=[D["sectors"][s] for s in used],SECT=[[round(v) for v in SECT[s]] for s in used],Q=[names(q) for q in Q])}
for n,b in blocks.items():
    p=ROOT/"prototype"/n; s=p.read_text(); t="/*data*/\n"+"\n".join(f"const {k}={js(v)};" for k,v in b.items())+"\n/*end data*/"
    s,k=re.subn(r"/\*data\*/.*?/\*end data\*/",lambda m:t,s,flags=re.S); assert k==1,n; p.write_text(s); print(n,len(s)//1024,"KB")
