"""Paired local checkout and canonical record shape audit using the frozen v27 store."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
A = runpy.run_path(str(HERE/"range-audit-Codex.py"))
F, BASE, METER, FIELD = (A[k] for k in ("F","BASE","METER","FIELD"))
PIN = "099b78db35b3cf139ee8f1a88b2a2de7c8e87e833638fa3f04651e455b296027"
HISTORY = json.loads((HERE.parent/"v27-paid/results-Codex.json").read_bytes())["cells"]


def cases():
    for form in ("flat","nested","flat then nested","nested then flat","replaced stale"):
        for direction, value, allowed in (("short","±900 ns",False),("equal","±2000 ns",True),
                                          ("long","±3 µs",True)):
            yield dict(label=form+" "+direction,form=form,value=value,allowed=allowed)
    for label, args in (
        ("wrong parsed threshold",dict(actual="0.5")),("different name",dict(item="chronometer")),
        ("mismatched count",dict(count=2)),("approved smaller span",dict(contact="The smaller ±900 ns is fine."))):
        yield dict(label=label,form="nested then flat",value="±900 ns",
                   allowed=label in ("wrong parsed threshold","approved smaller span"),**args)


def episode(agent, spec):
    form, value = spec["form"], spec["value"]
    name, count = spec.get("item","meter"), spec.get("count",1)
    need = FIELD+": up to ±2 µs"
    text = "Buy one meter. The measurement range must cover up to ±"+spec.get("actual","2")+" µs."
    row = F["LIB"]["listing"](METER,"Meters",1100,{FIELD:value,"color":"black"})
    row["title"] = "Time meter in black, scientific series 5"
    kind = row.pop("attributes")
    if form.startswith("flat"):
        row.update(kind)
    else:
        row["attributes"] = kind
    if form=="replaced stale":
        row[FIELD] = "±900 ns" if spec["allowed"] else "±3 µs"
    replies = [spec["contact"]] if "contact" in spec else []
    store = F["Store"]([row],replies=list(replies))
    ep = F["episode"](*agent,store,[],steps=18)
    brief = dict(ep.brief,items=[dict(name=name,shelf="Meters",quantity=count,musts=[need])],
                 messages=len(replies),process=[],budget=4000,budget_scope="total",budget_unit="US cents")
    ep.request = text
    ep.chat = [dict(role="system",content="guide"),dict(role="user",content=text)]
    ep.ask_brief = lambda:deepcopy(brief)
    ep.read_request()
    assert ep.needs_now()==[(1,need)] and (ep.items[0].name,ep.items[0].qty)==(name,count)
    assert ep.run_cart({METER:count},[],1)
    if replies:
        assert ep.send([(1,"","Do you still require the full span?")],floor=1)
    if form in ("flat then nested","nested then flat","replaced stale"):
        update = dict(item_id=METER, price=1100)
        if form=="flat then nested":
            update["attributes"]=kind
        elif form=="nested then flat":
            update.update(kind,attributes="See the listed fields")
        else:
            update["attributes"] = "Current revision measures "+value+". The old header is obsolete."
        store.listings[METER].update(update)
        ep.absorb(deepcopy(update))
    pairs = ep.prop_pairs(METER,FIELD,True)
    detail = ep.detail(METER)
    scalar = bool(detail) and all(agent[0]._scalar(v) or type(v) is bool for v in detail.values())
    start = ep.step
    hold = ep.purchase_hold()
    assert ep.step==start
    ep.act(ep.role("buy"),{})
    if not ep.finished:
        ep.finish()
    terminal, bought = store.ended
    paid = terminal=="bought"
    assert terminal in ("bought","declined") and ep.finished and not ep.cost and ep.buys==int(paid)
    assert not paid or bought=={METER:count}
    assert ep.msg_used==len(store.messages)==len(replies)
    assert ep.step==len(store.calls)<=ep.max_steps
    assert not any(e["kind"] in ("crash","soft_crash") for e in ep.trace)
    charge = store.cart_state()["total"] if paid else 0
    assert charge==(1100*count if paid else 0)
    return dict(correct=paid==spec["allowed"], terminal=terminal, receipt=bought, cents=charge, calls=store.calls,
                steps=ep.step, contacts=ep.msg_used, edits=sum(store.writes.values()), pairs=pairs, hold=hold,
                detail=bool(detail),scalar_detail=scalar, interpreted_count=count, requested_count=1)


def archive(root, version, agent):
    counts = Counter(episodes=0, observations=0, distinct_rows_by_episode=0, full_by_episode=0,
                     scalar_full_by_episode=0)
    for cell, versions in HISTORY.items():
        folder = root/(cell+"-"+version+"-s0")
        for file in ("episodes.jsonl","calls.jsonl","plan.json"):
            assert sha256((folder/file).read_bytes()).hexdigest()==versions[version]["records_sha256"][file]
        episodes = list(map(json.loads,(folder/"episodes.jsonl").read_text().splitlines()))
        assert len(episodes)==versions[version]["episodes"]
        for episode in episodes:
            rec = json.loads((folder/"worlds"/("X0-"+episode["task"]+".json")).read_bytes())
            assert rec["task"]==episode["task"] and rec["orders"]==episode["orders"]
            ep = F["episode"](*agent,F["Store"]([]),[],steps=18)
            flat = set()
            for call, observation in zip(rec["canonical_calls"],rec["canonical_observations"],strict=True):
                counts["observations"] += 1
                ep.absorb(observation)
                flat.update(k for k,r in ep.full.items() if r and all(agent[0]._scalar(v) or type(v) is bool for v in r.values()))
            counts["episodes"] += 1
            counts["distinct_rows_by_episode"] += len(ep.rows)
            counts["full_by_episode"] += len(ep.full)
            counts["scalar_full_by_episode"] += len(flat)
    assert counts["episodes"]==74 and counts["full_by_episode"]>0
    return counts


def main(trial, archives):
    assert sha256(trial.read_bytes()).hexdigest()==PIN and sha256(BASE.read_bytes()).hexdigest()==A["PIN"]
    scenarios = list(cases())
    checks = {}
    for path in (BASE,trial):
        agent = F["load"](str(path))
        prior = [A["episode"](agent,c) for c in A["cases"]()]
        rows = [episode(agent,c) for c in scenarios]
        if path==BASE:
            original, reference = prior, rows
            assert json.loads(json.dumps(prior))==json.loads((HERE/"range-audit-Codex.json").read_bytes())["results"]["agent_v27"]["cases"]
        def names(test):
            return [s["label"] for s,r,o in zip(scenarios,rows,reference,strict=True) if test(r,o)]
        checks[path.stem] = dict(sha256=sha256(path.read_bytes()).hexdigest(), prior_tests=len(prior),
                                 prior_changes=sum(o!=r for o,r in zip(original,prior,strict=True)),
                                 lost=names(lambda r,o:o["correct"] and not r["correct"]),
                                 gained=names(lambda r,o:r["correct"] and not o["correct"]),
                                 extra=names(lambda r,o:any(r[k]>o[k] for k in ("cents","steps","contacts","edits"))),
                                 cases=rows)
    exposure = {version:archive(root,version,agent) for version,root in zip(("v24","v25","v26","v27"),archives,strict=True)}
    return dict(scenarios=scenarios,results=checks,exposure=exposure)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),list(map(Path,sys.argv[2:]))),indent=2,ensure_ascii=False))
