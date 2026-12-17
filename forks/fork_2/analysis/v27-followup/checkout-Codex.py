"""Independent basket, contact and final-action probes. No remote inference."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
I = runpy.run_path(str(HERE.parent/"v27-plan/isolation-Codex.py"))
C = I["C"]
R = I["R"]
D = runpy.run_path(str(HERE.parent/"v25-build/duties.py"))
PINS = json.loads((HERE / "arms-Codex.json").read_bytes())
NAMES = ("frozen","prior","reserve","revised","last","guarded","quoted_only","quoted")


def probe(agent, count, event, left):
    single = count==1
    products = ("cardigan",) if single else ("cardigan","hoodie")
    lines = {D["BROWN"]:1}
    if not single:
        lines["p-h00001"]=1
    request = "Buy one cardigan." if single else "Buy a cardigan and a hoodie."
    if event=="do not submit":
        request+=" Do not place an order."
    if event=="another item":
        request+=" Never pay."
    answer = {"later":"Do not pay.", "another item":"Buy the cardigan now."}.get(event)
    ep,shop = D["setup"](agent,request,[],[answer] if answer else [],limit=int(bool(answer)),products=products)
    if event=="another item":
        assert not single
    need = "instrument range: up to ± 2 kPa"
    ep.items[0].musts = [need]
    evidence = {"instrument range":"±2000 Pa","housing":"±50 mm","color":"brown"}
    ep.full[D["BROWN"]]["attributes"]=evidence
    ep.rows_rev+=1
    assert ep.run_cart(lines,[],1)
    if answer:
        assert ep.send([(1,"","Do you have any other instructions?")],1)
        assert answer in ep.shopper_words
    if event in ("revised below","no longer wanted","revised above","ambiguous"):
        evidence["instrument range"]="±3 Pa"
        ep.rows_rev+=1
    if event=="revised above":
        evidence["instrument range"]="±2 kPa"
        ep.rows_rev+=1
    if event=="no longer wanted":
        ep.items[0].dropped.append(need)
        assert (1,need) not in ep.needs_now()
    if event=="ambiguous":
        evidence["instrument range"]="±3 Pa or ±3 kPa"
        ep.rows_rev+=1
    if event=="alternative notation":
        evidence["instrument range"]="±2.001 kPa"
        ep.rows_rev+=1
    if left:
        ep.max_steps = ep.step+left
        assert ep.left()==left
    begin = ep.step
    calls = len(shop.calls)
    attempts = 0
    for _ in range(3):
        if ep.finished:
            break
        attempts+=1
        ep.act(ep.role("buy"), {})
    if not ep.finished:
        ep.finish()
    state, order = shop.ended
    paid = state=="bought"
    assert state in ("bought","declined") and not ep.cost and ep.step<=ep.max_steps
    assert ep.buys==int(paid)==sum(c.startswith("checkout ") for c in shop.calls)
    assert ep.msg_used==len(shop.messages)==int(bool(answer))
    assert not any(e["kind"] in ("crash","soft_crash") for e in ep.trace)
    charge = shop.cart_state()["total"] if paid else 0
    assert not paid or (order==lines and charge==1100+901*(count-1))
    return dict(end=state, amount=charge, lines=order, attempts=attempts, calls=shop.calls[calls:],
                steps=ep.step-begin, contacts=ep.msg_used, edits=sum(shop.writes.values()))


def main(work, paid):
    specs=[(n,t,l) for n in (1,2) for l in (1,0) for t in
           ("unchanged","later","do not submit","revised below","revised above","no longer wanted",
            "ambiguous","alternative notation","another item") if n==2 or t!="another item"]
    names = [f"{n} items / {t} / "+("one step" if l else "normal") for n,t,l in specs]
    source = lambda n: I["REPLAY"]["BASE"] if n=="frozen" else work/(n+".py")
    legend, results = {},{}
    for label in NAMES:
        path=source(label)
        assert sha256(path.read_bytes()).hexdigest()==(PINS["control"] if label=="frozen" else PINS["arms"][label])["sha256"]
        agent = D["F"]["load"](str(path))
        rows = [probe(agent,*s) for s in specs]
        if label=="frozen":
            base=rows
        if label=="quoted":
            guarded=rows
        results[label] = dict(changed=[k for k,a,b in zip(names,base,rows) if a!=b],
            actual=[legend.setdefault(json.dumps(r,sort_keys=True),len(legend)) for r in rows])
    assert results["prior"]==results["reserve"]==results["frozen"]
    assert results["quoted"]==results["guarded"] and results["quoted_only"]==results["revised"]
    for (n,t,l),a,b in zip(specs,base,guarded,strict=True):
        if t in ("later","do not submit","another item") or (t=="revised below" and n==1):
            assert b["end"]=="declined" and b["amount"]==0 and b["edits"]==a["edits"]
        else:
            assert a==b
        assert b["steps"]==1 and b["contacts"]==a["contacts"]
    def preview(path):
        m=C["load"](path.read_text())
        return [I["inbound"](m,hit,unrelated) for hit,unrelated in ((False,False),(True,False),(False,True))]
    inbound = preview(source("last"))
    assert inbound==preview(source("prior"))==preview(source("quoted"))
    report = R["JUDGE"].read(HERE.parent/"v26-paid/impact-Codex.json")
    record, = (r for r in report["selected"] if r["attempts"])
    _,ep,disk,rows = next(t for t in R["records"]("v26", paid, record["cell"]) if t[1]["task"]==record["task"])
    observed = I["measured"](source("last"),ep,disk,rows,record["clock"]=="provider estimate")
    assert observed == I["measured"](source("quoted"),ep,disk,rows,record["clock"]=="provider estimate")
    assert not observed["changed_live_fields"] and not observed["shared_cache"] and not observed["shared_trace"]
    return dict(hashes={n:sha256(source(n).read_bytes()).hexdigest() for n in NAMES},
            scope="Each row starts with a cart and attempts checkout up to three times. No model replies. "
                  "Matching a prior unsupported multi-item or ambiguous purchase is a residual defect. "
                  "One-step means the local agent has one admitted action remaining.",
            cases=names,traces=[json.loads(k) for k in legend],results=results, inbound=inbound,
            preview=dict(trials=["last","quoted"],cell=record["cell"],task=record["task"],measured=observed))


if __name__=="__main__":
    print(json.dumps(main(*map(Path,sys.argv[1:])),indent=2))
