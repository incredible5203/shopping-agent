"""Reproduce the original public dialogue rows and the earlier merchant panel."""
from pathlib import Path
import sys
import json
import subprocess
sys.path.insert(0,str(Path(__file__).resolve().parent))
import review as v

def child(script):
    return json.loads(subprocess.check_output([sys.executable,"-IB","-"],input=script.encode()))

def public():
    md=v.committed(v.V74,"analysis/v74-plan/replay.md")
    assert v.digest(md)=="dbeed5b624f043b0b1e2bd68eabbb9713c3015c836010d602da7b1dbfe2cb7ff"
    live=md.decode().split("### live74\n\n```python\n",1)[1]
    code=live.split("ids74={}",1)[0]+"""
root=b74.parents[1]
paths74={"V":root/"agent_v73.py","AB":root/"agent_v74.py"}
def code74(k):return paths74[k].read_text()
""" +live[live.index("source74=rec74"):live.index("result={}")]+"""
results={}
for key in paths74:
    a=make(key)
    results[key]={item+'/'+k:episode(a,item,k) for item in ('stool','desk tray','bookcase') for k in cases}
print(json.dumps(results))
"""
    actual=child(code)
    ref=json.loads(v.committed(v.V74,"analysis/v74-plan/out/live74.json"))["arms"]
    assert actual["V"]==ref["V"]["rows"]
    assert actual["AB"]=={**actual["V"],**ref["AB"]["rows"]}
    assert len(actual["AB"])==60
    return {k:ref[k]["stats"] for k in actual}

def merchant():
    md=v.committed(v.V74,"analysis/v74-build/pay.md").decode()
    code=md.split("<<'PY'\n",1)[1].split("\nPY\n",1)[0]
    code=code.replace("source=root/'agent.py',dist=root/'dist/agent.py'",
                      "source=root/'agent_v74.py',dist=root/'agent_v74.py'")
    got=child(code)
    assert got==json.loads(v.committed(v.V74,"analysis/v74-build/out/pay-fresh.json"))
    return {k:r for k,r in got["arms"]["source"].items() if k not in ("rows","cached")}

if __name__=="__main__":
    v.sources()
    print("Release panels",public(),merchant())
