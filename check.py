"""Stop an update that needs a person to look at it. Run after build.py; exits with an error and says why."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).parent; J=lambda p:json.loads((ROOT/p).read_text())
D,C,ov=J("data/flows.json"),J("data/checks.json"),J("overrides.json"); core={f["id"] for f in D["firms"] if f["group"]=="core"}; q=D["quarters"][-1]; bad=[]
for f in D["firms"]:
    if not f["value"][-1]: bad.append(f"{f['name']} has no holdings for {q}.")
for f in D["firms"]:
    for a,v in zip(D["quarters"][1:],f["value"][1:]):
        L=D["holdings"][a][f["id"]]
        if abs(sum(L[1::2])-v)>max(1,.05*len(L)): bad.append(f"{f['name']} {a}: listed holdings add up to ${sum(L[1::2]):,.0f}M, not ${v:,}M.")
for c in C["filings"]:
    if not c["linesMatch"]: bad.append(f"{c['firm']} {c['period']}: the filing says it has a different number of lines than were read ({c['acc']}).")
    if abs(c["difference"])>max(1e4,1e-4*c["stated"]): bad.append(f"{c['firm']} {c['period']}: holdings differ from the stated total by ${c['difference']:,} ({c['acc']}).")
# A split that was missed looks like a large trade. Ones confirmed as real trades go in "checkedTrades" in overrides.json.
ok={tuple(x) for x in ov["checkedTrades"]}
for a,f,n,r1,r2,v in C["possibleMissedSplits"]:
    if a==q and f in core and (a,f,n) not in ok: bad.append(f"{f} and {n}: shares changed {r2}x while the price changed {1/r1:.2f}x. A stock split, or a real trade of ${v:,}M?")
S={i for i,(_,s) in enumerate(D["stocks"]) if D["sectors"][s]=="Not assigned"}
for f in core:
    L=D["flows"][q][f]
    for i,v in zip(L[::2],L[1::2]):
        if i in S and abs(v)>=100: bad.append(f"{f}: {D['stocks'][i][0]} (${v:,.0f}M) has no sector.")
if bad: print("This update needs a look before it goes out:\n- "+"\n- ".join(bad)); sys.exit(1)
print(f"All checks passed for {q}.")
