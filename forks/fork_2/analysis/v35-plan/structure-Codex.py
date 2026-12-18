"""Verify layout, inspect the v34 authorization graph and restrict the combined source edits."""
from hashlib import sha256
from pathlib import Path
import ast, difflib, json, runpy, subprocess, sys

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v34-plan"
S=runpy.run_path(str(OLD/"structure-Codex.py"))
A,T=S["A"],S["T"]
H=lambda raw:sha256(raw).hexdigest()
BUILD="c1076dc423f045bb644b4fcd664b70d7a02ded44"


def inspect(root,manifest):
    pins=json.loads(manifest.read_bytes())
    fork=HERE.parents[1]
    ref=(fork/"agent_v34.py").read_bytes()
    record=json.loads((fork/"agent_v34.json").read_bytes())
    assert record["build_commit"]==BUILD and record["gates"]["ok"]
    assert H(ref)==pins["control"]==record["artifact"]["sha256"]
    for path in ("agent.py","dist/agent.py"):
        assert ref==subprocess.check_output(["git","show",BUILD+":forks/fork_2/"+path])
    for key,pin in pins["trials"].items():
        data=(root/(key+".py")).read_bytes()
        assert len(data)==pin["bytes"]<900000 and H(data)==pin["sha256"]
    assert ref==(root/"base.py").read_bytes()
    stage=(root/"room.py").read_bytes()
    trial=(root/"qasec.py").read_bytes()
    layout=A["inspect"](ref.decode(),stage.decode())
    assert layout["saved"]==2260 and layout["headers"]==367
    old,new=map(ast.parse,(ref,trial))
    before,left,_=T["index"](old)
    after,right,_=T["index"](new)
    assert before==after and len(before)==1282
    changed={k for k in left if S["dump"](left[k])!=S["dump"](right[k])}
    assert changed=={"Request.record_spending","Runtime.act","Interview.note_reply","Interview.offer_choices"}
    for kind in ((ast.Import,ast.ImportFrom),ast.JoinedStr):
        assert T["inventory"](old,kind)==T["inventory"](new,kind)
    S["STATE"].update(("joint_at","payment_context","term_turn","order_dialogue","msg_used","order_events",
                       "needs","heard","approved","needs_met","choice_sent","choice_conflicts","process","mandate"))
    S["FOCUS"].update(("take_heard","order_question","order_approval_steps","duty_event","reply_holds","confirm_later",
                       "note_exclusions","take_note","choice_conflict","same_instruction","approval_context","late_swap",
                       "can_order","order_proven","cart_basket","ask_next","run_count_calls","buy_holds","carry_plan",
                       "spending_unit","line_faults","held_cart","assignments_fit","payable_amount","convert_money","decline_now"))
    inventory=S["inventory"](left)
    trial_access=S["inventory"](right)["accesses"]
    assert trial_access.keys()-inventory["accesses"].keys()=={"joint_at"}
    for key in changed:right[key].body=left[key].body
    assert S["dump"](old)==S["dump"](new)
    src,dst=map(T["blocks"],(ref,trial))
    assert src.keys()==dst.keys() and {k for k in src if src[k]!=dst[k]}==changed
    l,r=stage.splitlines(True),trial.splitlines(True)
    edits=[e for e in difflib.SequenceMatcher(None,l,r,autojunk=False).get_opcodes() if e[0]!="equal"]
    delta=[]
    for _,i,j,m,n in reversed(edits):
        delta.append(dict(old=[i+1,j] if i<j else [],new=[m+1,n] if m<n else [],
                          bytes=len(b"".join(r[m:n]))-len(b"".join(l[i:j]))))
        r[m:n]=l[i:j]
    assert b"".join(r)==stage and sum(row["bytes"] for row in delta)==len(trial)-len(stage)
    return dict(control=H(ref),candidate=H(trial),layout=layout,signatures=len(before),blocks=len(src),changed=sorted(changed),
                edits=delta[::-1],baseline=inventory,joint_at=trial_access["joint_at"])


if __name__=="__main__":
    if not __debug__: raise SystemExit("Require assertions")
    print(json.dumps(inspect(*map(Path,sys.argv[1:])),indent=1,sort_keys=True))
