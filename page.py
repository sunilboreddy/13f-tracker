"""Write app/data.json, the figures the live page reads, from data/flows.json. Run after build.py."""
import json,re,unicodedata
from pathlib import Path
ROOT=Path(__file__).parent; D=json.loads((ROOT/"data"/"flows.json").read_text()); Q=D["quarters"][1:][-12:]   # the page shows the latest three years
man=json.loads((ROOT/"manifest.json").read_text())
firms=sorted(D["firms"],key=lambda f:f["group"]!="core")          # stable: core first, then systematic
pairs=lambda L:list(zip(L[::2],L[1::2])); use={}
ix=lambda i:use.setdefault(i,len(use))
def slug(n): return re.sub(r"[^a-z0-9]+","-",unicodedata.normalize("NFKD",n).encode("ascii","ignore").decode().lower()).strip("-") or "x"
flow,net,count,new,rest,was,own,total=[],[],[],[],[],[],[],[]
for q in Q:
    j=D["quarters"].index(q)
    a,n,c,l,o,w,h,t=[],[],[],[],[],[],[],[]
    for f in firms:
        P=pairs(D["flows"][q][f["id"]]); B=dict(zip((i for i,_ in P),D["before"][q][f["id"]])); H=pairs(D["holdings"][q][f["id"]])
        n.append(round(sum(v for _,v in P),1)); c.append(len(P))
        keep=P if f["group"]=="core" else [p for p in P if p[1]>0][:12]+[p for p in P if p[1]<0][:12]   # systematic: largest moves only
        w.append([B[i] for i,_ in keep]); t.append([len(H),f["value"][j]])
        h.append([y for i,v in (H if f["group"]=="core" else H[:25]) for y in(ix(i),v)])
        a.append([y for i,v in keep for y in(ix(i),v)]); l.append([y for i,v in pairs(D["listed"][q][f["id"]]) for y in(ix(i),v)])
        o.append([f[x][j] if x in f else 0 for x in("calls","puts","own")])
    flow.append(a); net.append(n); count.append(c); new.append(l); rest.append(o); was.append(w); own.append(h); total.append(t)
stocks,taken=[],{}
for i in sorted(use,key=use.get):
    n,s=D["stocks"][i]; g=slug(n); taken[g]=taken.get(g,0)+1
    stocks.append([n,s,g if taken[g]==1 else f"{g}-{taken[g]}"])
out=dict(updated=max(m["filed"] for m in man),quarters=Q,sectors=D["sectors"],
    firms=[dict(id=f["id"],name=f["name"].replace("Duquesne Family Office","Duquesne"),core=f["group"]=="core",since=f.get("since")) for f in firms],
    stocks=stocks,flow=flow,net=net,count=count,new=new,rest=rest,was=was,own=own,total=total)
p=ROOT/"app"/"data.json"
p.write_text("{\n"+",\n".join(f"{json.dumps(k)}:{json.dumps(v,separators=(',',':'),ensure_ascii=False)}" for k,v in out.items())+"\n}\n")
print(f"{len(firms)} firms, {len(stocks)} stocks, {Q[0]} to {Q[-1]}, {p.stat().st_size//1024} KB")
