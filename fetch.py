"""Download 13F filings from SEC EDGAR for every firm in firms.json.
The SEC asks automated requests to identify themselves; the person running this
sets SEC_CONTACT. Filings already in raw/ are skipped, so re-runs fetch only new ones."""
import json,os,subprocess,sys,threading,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT=Path(__file__).parent; RAW=ROOT/"raw"; START="2023-09-30"
UA=os.environ.get("SEC_CONTACT") or sys.exit("SEC_CONTACT is not set")
lock=threading.Lock(); nxt=[0.0]
def get(url):
    for a in range(4):
        with lock:                       # about 6 requests/second (SEC limit is 10)
            t=max(time.time(),nxt[0]); nxt[0]=t+.17
        time.sleep(max(0,t-time.time()))
        r=subprocess.run(["curl","-sS","-m","60","--compressed","-w","\n%{http_code}","-A",UA,url],capture_output=True)
        b,_,c=r.stdout.rpartition(b"\n")
        if c==b"200": return b
        time.sleep(2*(a+1))
    raise RuntimeError(f"{url} -> HTTP {c.decode()}")
def filings(cik):
    d=json.loads(get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")); R=[d["filings"]["recent"]]
    R+=[json.loads(get("https://data.sec.gov/submissions/"+f["name"])) for f in d["filings"]["files"] if f["filingTo"]>=START]
    return [dict(cik=cik,form=a,period=b,filed=c,acc=e) for r in R
            for a,b,c,e in zip(r["form"],r["reportDate"],r["filingDate"],r["accessionNumber"])
            if a in("13F-HR","13F-HR/A") and b>=START]
def pull(f):
    d=RAW/f["acc"]; base=f"https://www.sec.gov/Archives/edgar/data/{f['cik']}/{f['acc'].replace('-','')}/"
    if (d/"table.xml").exists() and (d/"primary.xml").exists(): return 0
    names=[i["name"] for i in json.loads(get(base+"index.json"))["directory"]["item"]]
    x=[n for n in names if n.lower().endswith(".xml") and n!="primary_doc.xml"]
    if len(x)!=1: raise RuntimeError(f"{base}: expected one holdings table, found {x}")
    p,t=get(base+"primary_doc.xml"),get(base+x[0])
    d.mkdir(parents=True,exist_ok=True); (d/"primary.xml").write_bytes(p); (d/"table.xml").write_bytes(t); return 1
if __name__=="__main__":
    firms=json.loads((ROOT/"firms.json").read_text()); todo=[(f["id"],c) for f in firms for c in f["ciks"]]
    with ThreadPoolExecutor(6) as p:
        man=[{**x,"firm":i} for (i,_),L in zip(todo,p.map(lambda t:filings(t[1]),todo)) for x in L]
        (ROOT/"manifest.json").write_text(json.dumps(man,indent=1))
        print(len(man),"filings listed;",sum(p.map(pull,man)),"downloaded")
