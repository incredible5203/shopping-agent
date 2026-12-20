"""Recheck both the selected program and the isolated four changes after an asynchronous call-order difference."""
import sys,json,runpy,collections
from pathlib import Path
if not __debug__:raise SystemExit("Require assertions")
from hashlib import sha256
k=Path(sys.argv[1])
directory=Path(__file__).resolve().parent
key="12/0/1486/withdraw"
p=Path("forks/fork_2/analysis/v73-plan")
s=runpy.run_path(str(p/"inventory-Codex.py"))
ref=s["contacts"]()["first"][key]
d=json.loads((directory/"contactarms-first-Codex.json").read_bytes())
prior=json.loads((p/"contactarms-Codex.json").read_bytes())
assert d["two"]==prior["two"] and list(a for a in d["first"]if d["first"][a]!=prior["first"][a])==["bpqc"]
a=d["first"]["bpqc"]
assert list(a["changes"])==[key] and a["public"]==[key]
changed=a["changes"][key]
swap=json.loads(json.dumps(ref))
models=swap["public"]["model"]
assert models[:2]==["other","brief"]
models[:2]=models[:2][::-1]
assert swap==changed
assert not a["gain"] and not a["loss"] and not a["new"]
assert s["M"]["compare"](s["contacts"]()["first"],s["contacts"]()["first"]|{key:changed})==a
ans=runpy.run_path(str(p.parent/"v51-plan/answers-Codex.py"))
pins=json.loads((p/"sources-Codex.json").read_bytes())["trials"]
shop=ans["S"]
play=shop["play"]
answer=ans["CASES"]["withdraw"][0]
env=play.__globals__
env.update(CODE="p-57ad31",COST=1379,FEE=108,ASK="May I check out?",APPROVAL=answer,CAP=shop["CAP"].format(1486))
sys.argv[:]=[sys.argv[0],"--duty"]
checks={}
for arm in ("u72","bpqc","bpqcsr"):
 assert sha256((k/"arms"/(arm+".py")).read_bytes()).hexdigest()==pins[arm]["sha256"]
 agent=shop["S"]["F"]["load"](str(k/"arms"/(arm+".py")))
 counts=collections.Counter()
 for _ in range(24):
  got=json.loads(json.dumps(play(agent,12,ans["OPEN"][0],1800,answer,False)))
  assert got in [ref,swap],got
  counts["swapped" if got==swap else "original"]+=1
 checks[arm]=counts
print(json.dumps(dict(case=key,expected=ref,first_bpqc=changed,repeat=checks),indent=1,sort_keys=True))
