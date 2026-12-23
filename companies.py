"""Look up each company in the filings on SEC EDGAR: its industry code (SIC) and when it was first
listed. Writes data/companies.json. Needs SEC_CONTACT, like fetch.py. Only new CUSIPs are looked up,
so re-runs after a new quarter are quick. Hand corrections live in overrides.json, not here."""
import collections,json,re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import fetch
from build import load_rows
ROOT=Path(__file__).parent; OUT=ROOT/"data"/"companies.json"
ABBR=dict(HLDGS="HOLDINGS",HLDG="HOLDING",HLDNGS="HOLDINGS",INTL="INTERNATIONAL",FINL="FINANCIAL",GRP="GROUP",SYS="SYSTEMS",
 PHARMACEUTICAL="PHARMACEUTICALS",MKTS="MARKETS",AMER="AMERICA",NATL="NATIONAL",SVCS="SERVICES",SVC="SERVICE",CTLS="CONTROLS",
 MGMT="MANAGEMENT",MATLS="MATERIALS",RES="RESOURCES",LABS="LABORATORIES",LAB="LABORATORIES",ENTMT="ENTERTAINMENT",
 COMMUNICATIONS="COMMUNICATION",PPTY="PROPERTY",TR="TRUST",ELEC="ELECTRIC",PWR="POWER",GEN="GENERAL",CHEM="CHEMICAL",
 PETE="PETROLEUM",INDS="INDUSTRIES",INDL="INDUSTRIAL",MTRS="MOTORS",AIRLS="AIRLINES",STL="STEEL",PRODS="PRODUCTS",
 RY="RAILWAY",CMNTYS="COMMUNITIES",MTN="MOUNTAIN",DEV="DEVELOPMENT",ED="EDISON",CONS="CONSOLIDATED",WTR="WATER",WKS="WORKS")
DROP=set("""INC CORP CORPORATION CO COMPANY LTD LIMITED PLC LP LLC NV SA AG SE THE DEL NEW COM ADR CL A B C N V S P L OF AND MASS NY DE IN
 HOLDINGS HOLDING GROUP INCORPORATED CORPORATI TRUST MD CALIF PA ORD CMN CV AB SPONSORED TECHN""".split())
def norm(s):
    s=re.sub(r"/.*?/|/.*$|\\.*","",s.upper().replace("&"," ").replace(".COM"," ").replace("'",""))
    s=re.sub(r"[^A-Z0-9 ]","",s.replace(".","").replace("-"," ").replace(","," "))
    return " ".join(w for w in(ABBR.get(w,w) for w in s.split()) if w not in DROP)
def matcher():
    exact,pre={},collections.defaultdict(list)
    for r in json.loads(fetch.get("https://www.sec.gov/files/company_tickers.json")).values():
        k=norm(r["title"]); v=(r["cik_str"],r["ticker"]); exact.setdefault(k,v); j=k.replace(" ",""); pre[j[:9]].append((j,v))
    def match(name):
        k=norm(name); j=k.replace(" ","")
        if k in exact: return exact[k]
        c={v[0]:v for x,v in pre[j[:9]] if len(j)>=5 and(x.startswith(j) or j.startswith(x))}
        return next(iter(c.values())) if len(c)==1 else None      # ambiguous names stay unmatched
    return match
def profile(cik):
    try: d=json.loads(fetch.get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json"))
    except RuntimeError: return {}
    # 8-A12B registers a class of shares on an exchange; 424B4 is the prospectus of a share sale (IPO)
    r=d["filings"]["recent"]; f=list(zip(r["form"],r["filingDate"]))
    lst=sorted({b for a,b in f if a in("8-A12B","8-A12B/A")}); ipo=sorted({b for a,b in f if a in("424B4","424B1")})
    return dict(sic=d.get("sic") or "",sicName=d.get("sicDescription") or "",listed=lst,prospectus=ipo,firstFiling=min((b for _,b in f),default=""),older=bool(d["filings"]["files"]))
if __name__=="__main__":
    core={f["id"] for f in json.loads((ROOT/"firms.json").read_text()) if f["group"]=="core"}
    names={}
    for r in sorted(load_rows()[0],key=lambda r:r["period"]):
        if r["unit"]=="SH": names[r["cusip"]]=(r["name"],r["title"],names.get(r["cusip"],(0,0,False))[2] or r["firm"] in core)
    old=json.loads(OUT.read_text()) if OUT.exists() else {}
    match=matcher(); out=dict(old)
    for c,(n,t,k) in names.items():
        if c in old and old[c].get("cik"): continue
        m=match(n); out[c]=dict(name=n,title=t,**(dict(cik=m[0],ticker=m[1]) if m else {}))
    # the systematic firms hold ~2,000 further names that never enter the totals: name them, skip the lookup
    need=sorted({out[c]["cik"] for c,(_,_,k) in names.items() if k and out[c].get("cik") and "sic" not in out[c]})
    print(len(names),"CUSIPs;",len(need),"companies to look up",flush=True)
    with ThreadPoolExecutor(6) as p: prof=dict(zip(need,p.map(profile,need)))
    for c in out.values():
        if c.get("cik") in prof: c.update(prof[c["cik"]])
    OUT.parent.mkdir(exist_ok=True); OUT.write_text(json.dumps(dict(sorted(out.items())),indent=0))
