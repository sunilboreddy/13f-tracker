"""Turn the downloaded filings into data/flows.json. See README.md for the method."""
import json
from pathlib import Path
import xml.etree.ElementTree as ET
ROOT=Path(__file__).parent
def tag(e): return e.tag.rsplit("}",1)[-1]
def text(root,name): return next(((e.text or "").strip() for e in root.iter() if tag(e)==name),"")
def load_rows():
    """Every holding line of every filing in force, in dollars, plus one check record per filing."""
    man=sorted(json.loads((ROOT/"manifest.json").read_text()),key=lambda m:(m["firm"],m["cik"],m["period"],m["filed"],m["acc"]))
    filings=[]
    for m in man:
        p=ET.parse(ROOT/"raw"/m["acc"]/"primary.xml").getroot(); t=ET.parse(ROOT/"raw"/m["acc"]/"table.xml").getroot(); L=[]
        for e in t:
            if tag(e)!="infoTable": continue
            d={tag(c):(c.text or "").strip() for c in e.iter()}
            L.append(dict(firm=m["firm"],cik=m["cik"],period=m["period"],name=" ".join(d["nameOfIssuer"].upper().split()),title=d["titleOfClass"].upper(),
              cusip=d["cusip"].upper().zfill(9),value=float(d["value"]),shares=float(d["sshPrnamt"]),unit=d["sshPrnamtType"].upper(),option=d.get("putCall","").upper()))
        # Dollars or thousands: since 2023 the SEC asks for dollars, but some filers still use thousands.
        # The median price per share gives it away (cents instead of tens of dollars).
        px=sorted(r["value"]/r["shares"] for r in L if r["unit"]=="SH" and not r["option"] and r["shares"])
        filings.append(dict(m,amendment=text(p,"amendmentType").upper(),report=text(p,"reportType"),stated=float(text(p,"tableValueTotal")),
          entries=int(text(p,"tableEntryTotal")),sum=sum(r["value"] for r in L),lines=len(L),median=px[len(px)//2] if px else None,rows=L))
    # a filer's unit is judged over all its filings, so one penny-stock amendment cannot flip it
    for k in {(f["firm"],f["cik"]) for f in filings}:
        fs=[f for f in filings if (f["firm"],f["cik"])==k]; md=sorted(f["median"] for f in fs if f["median"]); u=1000 if md[len(md)//2]<1 else 1
        for f in fs:
            f["unit"]=u
            for r in f["rows"]: r["value"]*=u
    live={}
    for f in filings:
        k=(f["firm"],f["cik"],f["period"])
        if f["amendment"] in("","RESTATEMENT"): live[k]=[f]          # a restatement replaces what came before
        elif f["amendment"]=="NEW HOLDINGS": live[k].append(f)       # new holdings add to it
        else: raise ValueError(f"unknown amendment type {f['amendment']}")
    used={f["acc"] for v in live.values() for f in v}
    checks=[{k:v for k,v in f.items() if k!="rows"}|{"used":f["acc"] in used} for f in filings]
    return [r for v in live.values() for f in v for r in f["rows"]],checks

SECTORS=["Technology","Communications & media","Consumer","Healthcare","Financials & property","Industrials & materials","Energy & utilities","Index funds (ETFs)","Not assigned"]
def sic_sector(s):
    """Broad sector from the SEC's industry code. Known misfits are corrected in overrides.json."""
    if not s: return "Not assigned"
    n=int(s); T,C,K,H,B,I,E,F,N=SECTORS
    for a,b,x in [(1000,1099,I),(1220,1389,E),(1400,1499,I),(1520,1531,K),(1600,1799,I),(2000,2399,K),(2400,2499,I),(2500,2599,K),(2700,2799,C),
        (2833,2836,H),(2840,2844,K),(2800,2899,I),(2900,2999,E),(3000,3021,K),(3089,3089,I),(3100,3199,K),(3200,3499,I),(3559,3559,T),(3570,3579,T),(3500,3629,I),
        (3630,3659,K),(3660,3679,T),(3690,3699,I),(3711,3716,K),(3720,3819,I),(3826,3826,H),(3827,3827,T),(3820,3829,I),(3840,3859,H),(3940,3949,K),(3990,3999,I),
        (4400,4400,K),(4000,4599,I),(4600,4699,E),(4700,4799,I),(4800,4899,C),(4900,4999,E),(5045,5045,T),(5013,5013,K),(5122,5122,H),(5140,5149,K),(5000,5199,I),
        (5200,5999,K),(6324,6324,H),(6221,6221,F),(6000,6799,B),(7011,7011,K),(7310,7319,C),(7320,7329,B),(7340,7359,I),(7370,7379,T),(7381,7381,I),(7510,7519,K),
        (7800,7999,C),(8000,8099,H),(8200,8299,K),(8731,8731,H),(8742,8742,I)]:
        if a<=n<=b: return x
    return N
SMALL={"and","of","the","for","de"}; KEEP={"US","USA","ETF","AI","TV","IT","II","III","PNC","CSX","SPDR","MSCI","KKR","NVR","CDW","XPO","KBR","SLM","HP","NXP","FMC","BWX","LPL","MKS","MGM","TKO","AES","TTM","FTAI","GDS","SS&C"}
LONG=dict(HLDGS="Holdings",HLDG="Holding",HLDNGS="Holdings",INTL="International",FINL="Financial",GRP="Group",SYS="Systems",MKTS="Markets",AMER="America",NATL="National",SVCS="Services",MGMT="Management",MATLS="Materials",RES="Resources",LABS="Labs",ENTMT="Entertainment",TR="Trust",PWR="Power",AIRLS="Airlines",INDS="Industries",TECHNOLOGIE="Technologies",PHARMACEUTICA="Pharmaceuticals",SOLUTIO="Solutions")
def tidy(n):
    w=[x for x in n.replace(",","").split() if x.strip(".") not in {"INC","CORP","CO","LTD","PLC","NEW","DEL","CORPORATION","COMPANY","LIMITED","SA","NV","N","V","S","A","LP","L","P","I","IN","CORPORATI","HLDGS","HLDG","HLDNGS"}] or n.split()
    return " ".join(x if x in KEEP else LONG.get(x,x.capitalize()) for x in w)
def main():
    rows,checks=load_rows(); firms=json.loads((ROOT/"firms.json").read_text()); core=[f["id"] for f in firms if f["group"]=="core"]
    ov=json.loads((ROOT/"overrides.json").read_text()); co=json.loads((ROOT/"data"/"companies.json").read_text())
    Q=sorted({r["period"] for r in rows}); have={(r["firm"],r["period"]) for r in rows}; since={f["id"]:min((q for q in Q if (f["id"],q) in have),default="") for f in firms}
    gaps=[(f["id"],q) for f in firms for q in Q if (f["id"],q) not in have and q>=since[f["id"]]]   # a firm may start later than the others
    if gaps: raise SystemExit(f"missing quarters: {gaps}")        # a gap would read as selling everything, then buying it back
    own={(f,c) for f,l in ov["own"].items() for c in l}
    pos,px,apart,stated={},{},{},{}                                # shares, prices, options etc., total value
    for r in rows:
        k=(r["firm"],r["period"]); a=apart.setdefault(k,dict(calls=0,puts=0,notes=0,warrants=0,own=0))
        kind="calls" if r["option"]=="CALL" else "puts" if r["option"]=="PUT" else "notes" if r["unit"]=="PRN" else "warrants" if "W EXP" in r["title"] else "own" if (r["firm"],r["cusip"]) in own else None
        if kind: a[kind]+=r["value"]
        elif r["shares"]:
            p=pos.setdefault(k,{}); s,v=p.get(r["cusip"],(0,0)); p[r["cusip"]]=(s+r["shares"],v+r["value"])
    for (f,q),p in pos.items():
        for c,(s,v) in p.items(): px.setdefault((c,q),{})[f]=v/s
    def median(c,q,among):
        v=sorted(x for f,x in px.get((c,q),{}).items() if f in among); n=len(v)
        return (v[(n-1)//2]+v[n//2])/2 if v else None
    rename={a["old"]:(a["new"],a["quarter"]) for a in ov["adjustments"] if a["kind"]=="rename"}
    first={}
    for r in rows: first[r["cusip"]]=min(first.get(r["cusip"],"9"),r["period"])
    def newly_listed(c,q):
        if c in ov["listed"]: return ov["listed"][c]==q
        if c in ov["notListed"] or first[c]!=q: return False
        a=Q[Q.index(q)-1]; return any(a<d<=q for d in co[c].get("listed",[]))
    def stock(c):
        c=rename.get(c,(c,))[0]; x=co[c]; t=x.get("ticker"); s=ov["sectorByCusip"].get(c) or ov["sectorByTicker"].get(t) or sic_sector(x.get("sic"))
        key=x["cik"] if x.get("cik") and s!=SECTORS[7] and c not in ov["separate"] else c     # share classes of one company count as one stock; each fund stays separate
        return key,ov["nameByCusip"].get(c) or ov["nameByTicker"].get(t) or tidy(x["name"]),s
    flows,listed,est,odd,weight,before=[],[],[],[],{},{}
    for a,q in zip(Q,Q[1:]):
        adj=[x for x in ov["adjustments"] if x["quarter"]==q]; mult={x["old"]:(x["new"],x["ratio"]) for x in adj if x["kind"]!="spinoff"}
        for f in(x["id"] for x in firms):
            if a<since[f]: continue                                # nothing earlier to compare its first filing with
            cur={}
            for c,(s,_) in pos[f,q].items():                       # a few filers keep using an old CUSIP after the change
                n=rename[c][0] if c in rename and rename[c][1]<=q else c; cur[n]=cur.get(n,0)+s
                if n!=c: px.setdefault((n,q),{}).setdefault(f,px[c,q][f])
            prev,ppx={},{}
            for c,(s,v) in pos[f,a].items():
                if c in rename and rename[c][1]<=a: c=rename[c][0]
                n,k=mult.get(c,(c,1)); prev[n]=prev.get(n,0)+s*k; ppx[n]=v/s/k
            for x in adj:
                if x["kind"]!="spinoff": continue
                n=x["new"]; got,also=(sum(d.get(o,0) for o in x["old"])*x["ratio"] for d in({c:s for c,(s,_) in pos[f,a].items()},cur))
                if got:
                    if cur.get(n,0)>got: got=min(cur[n],max(got,also))   # bought more of the parent before the hand-out
                    prev[n]=prev.get(n,0)+got
            for c in sorted(set(cur)|set(prev)):
                d=cur.get(c,0)-prev.get(c,0)
                if abs(d)<max(1,1e-6*prev.get(c,0)): continue
                p=px.get((c,q),{}).get(f) or median(c,q,core) or median(c,q,[x["id"] for x in firms]); e=p is None
                if e: p=ppx.get(c) or 0                            # sold out and nobody else holds it: last quarter's price
                k,n,s=stock(c); v=d*p; w=weight.setdefault(k,{}); w[n,s]=w.get((n,s),0)+abs(v)
                if c in cur and c not in prev and f in core and newly_listed(c,q): listed.append((q,f,k,v)); continue
                flows.append((q,f,k,v))
                before[q,f,k]=before.get((q,f,k),0)+prev.get(c,0)*p     # what it held before, at the same price: tells new from added
                if e: est.append((q,f,n,v))
                if c in cur and c in prev and c in ppx and prev[c]:
                    r1,r2=ppx[c]/p,cur[c]/prev[c]
                    for m in(1.5,2,3,4,5,6,8,10,15,20,25,50):
                        for g in(m,1/m):
                            if abs(r1/g-1)<.12 and abs(r2/g-1)<.02 and abs(v)>5e6: odd.append((q,f,n,round(r1,2),round(r2,3),round(v/1e6)))
    holds={}
    for (f,q),p in pos.items():
        for c,(s,v) in p.items():
            k,n,x=stock(c); holds[q,f,k]=holds.get((q,f,k),0)+v; w=weight.setdefault(k,{}); w[n,x]=w.get((n,x),0)+v*1e-9
    seen={k:max(sorted(w),key=w.get) for k,w in weight.items()}   # a company is named after its most traded share class
    def total(L):
        d={}
        for q,f,k,v in L: d[q,f,k]=d.get((q,f,k),0)+v
        return d
    flows,listed=total(flows),total(listed); keys=sorted({k for _,_,k in [*flows,*listed,*holds]},key=lambda k:(seen[k][0],str(k))); ix={k:i for i,k in enumerate(keys)}
    out=dict(quarters=Q,sectors=SECTORS,firms=[dict(id=f["id"],name=f["name"],group=f["group"],
        value=[round(sum(v for _,v in pos.get((f["id"],q),{}).values())/1e6) for q in Q],**({"since":since[f["id"]]} if since[f["id"]]>Q[0] else {}),
        **{k:[round(apart.get((f["id"],q),{}).get(k,0)/1e6) for q in Q] for k in("calls","puts","notes","warrants","own") if any(apart.get((f["id"],q),{}).get(k) for q in Q)}) for f in firms],
        stocks=[[seen[k][0],SECTORS.index(seen[k][1])] for k in keys],
        # flows and listed: quarter -> firm -> [stock number, $ millions, ...]
        **{n:{q:{f["id"]:[y for (a,b,k),v in sorted(L.items(),key=lambda t:-abs(t[1])) if a==q and b==f["id"] and abs(v)>=5e4 for y in(ix[k],round(v/1e6,1))] for f in firms} for q in Q[1:]} for n,L in(("flows",flows),("listed",listed))},
        # before: what each line in flows was worth before the change, at the same price ($ millions, same order). 0 means a new position.
        before={q:{f["id"]:[round(before.get((q,f["id"],k),0)/1e6,1) for (a,b,k),v in sorted(flows.items(),key=lambda t:-abs(t[1])) if a==q and b==f["id"] and abs(v)>=5e4] for f in firms} for q in Q[1:]},
        # holdings: quarter -> firm -> [stock number, $ millions, ...], largest first
        holdings={q:{f["id"]:[y for (a,b,k),v in sorted(holds.items(),key=lambda t:-t[1]) if a==q and b==f["id"] for y in(ix[k],round(v/1e6,1))] for f in firms} for q in Q[1:]})
    (ROOT/"data"/"flows.json").write_text(json.dumps(out,separators=(",",":"),ensure_ascii=False))
    chk=dict(filings=[dict(firm=c["firm"],cik=c["cik"],period=c["period"],form=c["form"],amendment=c["amendment"],acc=c["acc"],used=c["used"],unit=c["unit"],lines=c["lines"],
        linesMatch=c["lines"]==c["entries"],sum=round(c["sum"]*c["unit"]),stated=round(c["stated"]*c["unit"]),difference=round((c["sum"]-c["stated"])*c["unit"])) for c in checks],
        estimatedPrice=[dict(quarter=q,firm=f,stock=n,flow=round(v/1e6,1)) for q,f,n,v in sorted(est,key=lambda t:-abs(t[3])) if f in core and abs(v)>1e6],
        possibleMissedSplits=odd)
    (ROOT/"data"/"checks.json").write_text(json.dumps(chk,indent=1))
    bad=[c for c in chk["filings"] if c["difference"]]
    print(f"{len(checks)} filings, {sum(c['used'] for c in checks)} in force; {len(checks)-len(bad)} add up exactly; largest gap ${max([abs(c['difference']) for c in bad],default=0):,}; line counts match: {all(c['linesMatch'] for c in chk['filings'])}")
    print("possible missed splits:",odd or "none"); q=Q[-1]
    na=sum(abs(v) for (a,f,k),v in flows.items() if f in core and seen[k][1]=="Not assigned"); al=sum(abs(v) for (a,f,k),v in flows.items() if f in core)
    print(f"no sector: {na/al:.1%} of core flow; estimated price: {sum(abs(v) for _,f,_,v in est if f in core)/al:.1%}, latest quarter ${sum(abs(v) for a,f,_,v in est if f in core and a==q)/1e6:,.0f}M")
if __name__=="__main__": main()
