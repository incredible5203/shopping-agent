"""Reconstruct the last observed outcome for each case and map the frozen readers and writers."""
from pathlib import Path
from functools import lru_cache
import runpy,json,sys,subprocess
from hashlib import sha256
from collections import Counter
if hasattr(runpy,"_get_code_from_file"):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
F=Path("forks/fork_2")
A=F/"analysis"
P=A/"v72-plan"
V=A/"v72-build"
G=runpy.run_path(str(P/"inventory-Codex.py"))
C=runpy.run_path(str(P/"compare-Codex.py"))
B,M,read=G["B"],G["M"],G["read"]
X="lpcdsf"
pin="028fd8658e53e8b7ee273281db3626a3780da80f5a29fadd4e35a826ca97c2a8"

@lru_cache(None)
def stores():
    data={}
    for k,entry in read("stores",P)["shops"].items():
        data[k]=C["stores"](G["stores"]()[k],entry[X])
    for name,d in (("labels",P),("aquarium",V)):
        m=read(name,d)["programs"]
        data[name]=C["stores"](m["u71"]["changes"],m[X])
    assert sum(map(len,data.values()))==7745
    return data
@lru_cache(None)
def dialogs():
    out={}
    for tag,db in (("",read("histories",P)),("drafting/",read("drafting",V)["programs"])):
        for k,r in db.items():
            base=r["u71"]["changes"] or G["dialogs"]()[k]
            out[tag+k]=C["records"](base,r[X])
    return out
@lru_cache(None)
def contacts():
    groups={}
    for name,base in (("first",read("own")["u70"]["rows"]),("two",read("follow")[G["arm"]])):
        groups[name]=C["records"](base,read("contacts",P)[name][X])
    return groups
def summary(group,shop=False):
    data={}
    for key,rows in group.items():
        by={}
        for ident,row in rows.items():
            label=ident.split("/")[2 if shop else 0]
            for err in row["errors"]:by.setdefault(err,Counter())[label]+=1
        data[key]=dict(G["describe"](rows),by=by)
    return data
def source():
    git=lambda *a:subprocess.check_output(["git","--no-optional-locks",*a])
    commit=git("log","-1","--format=%H","--",str(F/"agent_v72.py")).decode().strip()
    src=(F/"agent_v72.py").read_bytes()
    assert len(src)==899806 and sha256(src).hexdigest()==pin
    meta=json.loads((F/"agent_v72.json").read_bytes())
    assert meta["artifact"]==dict(bytes=899806,sha256=pin)
    for n in ("agent.py","dist/agent.py"):
        assert git("show",commit+":"+str(F/n))==git("show",meta["build_commit"]+":"+str(F/n))==src
        if "--working" in sys.argv:assert (F/n).read_bytes()==src
    files=[P,V,F/"agent_v72.py",F/"agent_v72.json",F/"dist/gate-v72.json",F/"update-plan-agent-v72-Codex-2026-12-20.md",
        F/"freeze-agent-v72-Codex-2026-12-20.md",F/"build-log-agent-v72-Codex.md"]
    hashes={line.split("\t")[1]:line.split()[2] for line in git("ls-tree","-r",commit,"--",*files).decode().splitlines()}
    assert git("hash-object","--",*hashes).decode().splitlines()==list(hashes.values())
    T=G["T"]
    T["FIELDS"].update(read("inventory",P)["source"]["fields"])
    T["FIELDS"].update("personal_stop reply_failed notes checkout_stock_scopes checkout_reads checkout_quote_checked payment_receipt current_review stock_seen cart_seen_at process held_call notice_veto shopper_words order_events approval_context".split())
    T["FOCUS"].update(k.split(".")[-1] for k in read("inventory",P)["source"]["definitions"])
    T["FOCUS"].update("ask_next record_spending code_gate_text interviews interview item_number numbered checkout_stock_value current_review checkout_refused code_gate refusal_stands act read_cash after_cart cart_charges positive_cart cart_revision payment_context total_steps total_agrees".split())
    return dict(freeze=commit,files=hashes,sha256=pin,**T["mapping"](src))
if __name__=="__main__":
    print(json.dumps(dict(source=source(),stores=summary(stores(),True),histories=summary(dialogs()),contacts=summary(contacts())),sort_keys=True))
