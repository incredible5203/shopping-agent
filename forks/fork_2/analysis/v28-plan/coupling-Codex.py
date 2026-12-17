"""Cross the listing, dialogue and size trials. All actions run on local store fixtures."""
from copy import deepcopy
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
load = lambda key:runpy.run_path(str(HERE/(key+"-Codex.py")))
A, B, C, U = [load(k) for k in ("authority","basket","choice","range")]
E = load("authority-context")
G = U["G"]
V = load("../v27-build/validation")
D, F = G["D"],G["F"]
digest = V["digest"]
BASE = HERE.parents[1]/"agent_v27.py"


def contact(agent,flat,value,reply,finish):
    meter,field = G["METER"],G["FIELD"]
    need = field+": up to ±2 µs"
    request = "Buy one meter. The measurement range must cover up to ±2 µs."
    row = F["LIB"]["listing"](meter,"Meters",1100,{field:value,"color":"black"})
    if flat:
        row.update(row.pop("attributes"))
    contact = reply!="none"
    store = F["Store"]([row],replies=[{"value":reply}] if contact else [])
    ep = F["episode"](*agent,store,[],steps=18)
    brief = dict(ep.brief,items=[dict(name="meter",shelf="Meters",quantity=1,musts=[need])],
                 messages=int(contact),process=[],budget=4000,budget_scope="total",budget_unit="US cents")
    ep.request = request
    ep.chat = [dict(role="system",content="guide"),dict(role="user",content=request)]
    ep.ask_brief = lambda:deepcopy(brief)
    ep.read_request()
    assert ep.run_cart({meter:1},[],1)
    first = ep.purchase_hold()
    if contact:
        assert ep.send([(1,"","May I place your order?")],1)
        assert ep.shopper_words and ep.shopper_words[-1]==reply
    second = ep.purchase_hold()
    if not finish:
        ep.act(ep.role("buy"),{})
    if not ep.finished:
        ep.finish()
    terminal, bought = store.ended
    paid = terminal=="bought"
    expected = value in ("±3 µs","±2000 ns") and reply not in ("Never pay.","No, cancel.")
    assert terminal in ("bought","declined") and ep.finished and not ep.cost and ep.buys==int(paid)
    assert not paid or bought=={meter:1}
    assert int(contact)==ep.msg_used==len(store.messages)
    assert ep.step==len(store.calls)<=ep.max_steps
    assert not any(e["kind"] in ("crash","soft_crash") for e in ep.trace)
    charge = store.cart_state()["total"] if paid else 0
    assert charge==(1100 if paid else 0)
    return dict(correct=paid==expected,before=first,after=second,receipt=bought,ending=terminal,cents=charge,
                messages=store.messages,steps=ep.step,edits=sum(store.writes.values()),calls=store.calls,model_attempts=len(ep.model_rows))


def fixed(path,agent,paid):
    choices = list(C["checks"](agent))
    retry = [B["challenge"](agent,*spec) for spec in product((False,True),(2,3),
              ("static","static_stock","stock","review","cart","arguments","decline","stock_view"))]
    grid = G["grid"](agent)
    assert grid["checks"]==825 and grid["short"]==grid["vetoes"]==275 and not grid["misses"] and not grid["false_holds"]
    assert len(choices)==33 and sum(r["passed"] for r in choices)==28
    assert len(retry)==32 and sum(bool(r["purchased"]) for r in retry)==20
    common = dict(choices=choices,retry=retry,grid=grid)
    if path.stem in ("agent_v27","d","d_s"):
        preview = V["preview"](path,paid)
        assert preview["synthetic"].pop("sha256")==sha256(path.read_bytes()).hexdigest()
        common.update(fixtures=V["fixtures"](path),helpers=V["helpers"](path),preview=preview)
    return common


def run(paid, *paths):
    cases = list(product((False,True),("±3 µs","±2000 ns","±1 µs","±800 ns"),
                         ("none","Never pay.","Yes, buy it.","No, cancel."),(False,True)))
    reference = json.loads((HERE/"authority-context-Codex.json").read_bytes())
    legend, results = {},{}
    for path in (BASE,*paths):
        arm = path.stem
        agent = F["load"](str(path))
        observed = fixed(path,agent,paid)
        groups = A["test_arm"](path.read_text())
        groups["context"] = [E["execute"](agent,s,m,f) for s in E["cases"]() for m in (False,True) for f in (False,True)]
        comparison = "previous" if arm in ("d_a","d_ar","d_as") else "v27"
        for key,rows in groups.items():
            prior = reference["results"][comparison]["groups"][key]
            assert [r["case"] for r in rows]==reference["labels"][key]
            assert [{k:v for k,v in row.items() if k!="case"} for row in rows]==[reference["traces"][i] for i in prior["actual"]]
        actual = [contact(agent,*c) for c in cases]
        if path==BASE:
            expected,original = observed,actual
        for key,rows in observed.items():
            assert rows==expected[key], (arm,key)
        def select(fn):
            return [i for i,(before,after) in enumerate(zip(original,actual,strict=True)) if fn(before,after)]
        increase = select(lambda a,b: any(b[k]>a[k] for k in ("steps","edits","cents","model_attempts")) or a["messages"]!=b["messages"])
        losses = select(lambda a,b:a["correct"] and not b["correct"])
        assert not increase and not losses
        results[arm] = dict(sha256=sha256(path.read_bytes()).hexdigest(),identical_to_v27={k:digest(x) for k,x in observed.items()},
                            authority_matches=comparison,authority_rows={k:len(v) for k,v in groups.items()},
                            correct=sum(r["correct"] for r in actual),charged=sum(r["cents"] for r in actual),
                            gained=select(lambda a,b:not a["correct"] and b["correct"]),lost=losses,
                            changed_valid_trace=select(lambda a,b:a["correct"] and a!=b),increases=increase,
                            actual=[legend.setdefault(json.dumps(r,sort_keys=True),len(legend)) for r in actual])
    return dict(method="Each case lists flat listing, value, customer answer and finish-only flag. "
                "The control is frozen v27. Receipt checks include the final contact, cart, edits, store calls and charge. "
                "The reference for each of the eight authority families is authority-context-Codex.json.",
                cases=cases,results=results,traces=[json.loads(r) for r in legend])


if __name__=="__main__":
    print(json.dumps(run(*(Path(s).resolve() for s in sys.argv[1:])),indent=2,ensure_ascii=False))
