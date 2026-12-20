"""Reconstruct the archived decisions by individual key. Preserve overlapping outcomes."""
from pathlib import Path
from collections import Counter,defaultdict
from hashlib import sha256
import sys,json,runpy,subprocess
from functools import lru_cache
if hasattr(runpy,"_get_code_from_file"):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
F=Path("forks/fork_2")
A=F/"analysis"
D=A/"v71-plan"
V=A/"v71-build"
S=runpy.run_path(str(D/"stores-Codex.py"))
B=S["B"]
M=runpy.run_path(str(A/"v69-plan/panels-Codex.py"))
T=runpy.run_path(str(D/"map-Codex.py"))
arm="hcwnasbt"
pin="0067c1f38141960d75552f1e3da5e55f25518b79df624bbe13180fd40ecfd33f"
@lru_cache(None)
def read(name,folder=D):return json.loads((folder/(name+"-Codex.json")).read_bytes())
@lru_cache(None)
def stores():
    data={}
    for k,item in read("stores")["shops"].items():
        data[k]=S["original"](k)|item[arm]["changes"]
        assert B["H"](data[k])==item[arm]["digest"]
    assert sum(map(len,data.values()))==6309
    for name,d in (("mills",D),("mosaic",V)):
        m=read(name,d)["programs"]
        data[name]=m["u70"]["changes"]|m[arm]["changes"]
        assert B["H"](data[name])==m[arm]["digest"]
    return data
@lru_cache(None)
def dialogs():
    out={}
    for tag,db in (("",read("rights")),("easel/",read("orders",V))):
        for k,r in db.items():
            rows=r["u70"]["changes"]|r[arm]["changes"]
            assert M["digest"](rows)==r[arm]["digest"]
            out[tag+k]=rows
    return out
def describe(rows):
    by=Counter()
    errors=defaultdict(list)
    for k,v in sorted(rows.items()):
        by["+".join(sorted(v["errors"])) or "clean"]+=1
        for e in v["errors"]:errors[e].append(k)
    return dict(cases=len(rows),clean=by["clean"],overlap=by,counts={k:len(v)for k,v in errors.items()},errors=errors)
def source():
    git=lambda *a:subprocess.check_output(["git","--no-optional-locks",*a])
    commit=git("log","-1","--format=%H","--",str(F/"agent_v71.py")).decode().strip()
    src=(F/"agent_v71.py").read_bytes()
    assert len(src)==899949 and sha256(src).hexdigest()==pin
    meta=json.loads((F/"agent_v71.json").read_bytes())
    assert meta["artifact"]==dict(bytes=len(src),sha256=pin)
    for n in ("agent.py","dist/agent.py"):
        assert git("show",commit+":"+str(F/n))==git("show",meta["build_commit"]+":"+str(F/n))==src
        if "--working" in sys.argv:assert (F/n).read_bytes()==src
    files=[D,V,F/"agent_v71.py",F/"agent_v71.json",F/"dist/gate-v71.json",F/"update-plan-agent-v71-Codex-2026-12-20.md",
        F/"freeze-agent-v71-Codex-2026-12-20.md",F/"build-log-agent-v71-Codex.md"]
    hashes={line.split("\t")[1]:line.split()[2] for line in git("ls-tree","-r",commit,"--",*files).decode().splitlines()}
    assert git("hash-object","--",*hashes).decode().splitlines()==list(hashes.values())
    T["FIELDS"].update("cart_seen_at terminal payment_receipt current_review stock_seen checkout_stock_confirmed gate_msgs checkout_quote_start checkout_quote_checked asked ask_keep print_turn deferred_orders retry_terms".split())
    T["FOCUS"].update("turns answer_turn decline_now quiet carry_out run_calls context active_review send held_cart cart_revision order_question checkout_quote_cart checkout_note_stock checkout_stock_available take_note known_quotes claim_note refusal_stands review_requirement note_cart record_spending recover_order approval_hold decline_hold".split())
    return dict(freeze=commit,files=hashes,sha256=pin,**T["mapping"](src))
if __name__=="__main__":
    print(json.dumps(dict(source=source(),stores={k:describe(v)for k,v in stores().items()},
        fixed={k:describe(v)for k,v in dialogs().items()},first=describe(read("own")["u70"]["rows"]),follow=describe(read("follow")[arm])),sort_keys=True))
