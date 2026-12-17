"""Paired checkout, scaling and operator-direction controls. Only local stores run.

From private/oro, pass the scratch directory created by source-Codex.py.
The original v26 input stays on disk. The request, structured needs and shop facts are supplied together.
No archived or remote model response is used.
"""
from copy import deepcopy
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
Y = HERE.parent / "v27-followup"
P = runpy.run_path(str(Y / "permission-Codex.py"))
F, D = P["F"], P["D"]
FROZEN = FORK / "agent_v26.py"
PINS = json.loads((HERE / "source-Codex.json").read_bytes())
METER = "p-m42300"
PROBE = "p-p10200"
FIELD = "measurement range"


def scenario(name, field, want, have, allowed, **flags):
    return dict(name=name, field=field, want=want, have=have, allowed=allowed, **flags)


def shop(agent, test):
    k, want, value = (test[n] for n in ("field", "want", "have"))
    mode = test.get("mode", "range")
    need = f"{k}: up to ±{want}"
    one = test.get("quantity", 1)
    names = [dict(name="meter", shelf="Meters", quantity=one, musts=[need])]
    attrs = {k:test.get("before",value), "color":"black"}
    attrs.update(test.get("extra",{}))
    listings = [F["LIB"]["listing"](METER,"Meters",1100,attrs)]
    cart = {METER:one}
    verb = "Buy one meter." if one==1 else "Buy two identical meters."
    if test.get("basket"):
        names.append(dict(name="probe",shelf="Probes",quantity=1,musts=[]))
        listings.append(F["LIB"]["listing"](PROBE,"Probes",800,{"color":"red"}))
        cart[PROBE] = 1
        verb += " Also buy a probe."
    request = verb+" "+test.get("raw", (f"The {k} must cover up to ±{want}." if mode=="range"
                 else f"I can accept {k} up to ±{want}. Smaller deviations are acceptable."))
    process, replies = [], []
    if "approval" in test:
        request += " "+D["APPROVE"]
        process = [dict(when="order",step=D["APPROVE"],messages=1)]
        if test["approval"]:
            replies = [test["approval"]]
    store = F["Store"](listings,replies=list(replies))
    ep = F["episode"](*agent,store,[],steps=18)
    brief = dict(ep.brief, items=names, messages=len(replies), process=process, budget=4000,
                 budget_scope="total",budget_unit="US cents")
    ep.request = request
    ep.chat = [dict(role="system",content="guide"),dict(role="user",content=request)]
    ep.ask_brief = lambda:deepcopy(brief)
    ep.read_request()
    assert ep.needs_now()==[(1,need)] and len(ep.items)==len(names)
    assert ep.run_cart(cart,[],1)
    if replies:
        q = ep.code_gate_text("order",ep.order_approval_steps())
        assert q and ep.send([(1,"",q)],floor=1)
    pre_revision = None
    if "before" in test:
        pre_revision = ep.purchase_hold()
        update = deepcopy(store.listings[METER])
        update["attributes"][k] = value
        store.listings[METER] = update
        ep.absorb(deepcopy(update))
        assert ep.prop_pairs(METER,k,True)==[(k,value)]
    if test.get("drop"):
        ep.items[0].dropped.append(need)
        assert not ep.needs_now()
    if test.get("one_step"):
        ep.max_steps = ep.step+1
    before = ep.step
    hold = ep.purchase_hold()
    assert ep.step==before
    ep.act(ep.role("buy"),{})
    if not ep.finished:
        ep.finish()
    state, receipt = store.ended
    paid = state=="bought"
    assert state in ("declined","bought") and ep.finished and not ep.cost
    assert (not paid or receipt==cart) and ep.buys==int(paid)
    assert ep.msg_used==len(store.messages)==len(replies)
    assert ep.step<=ep.max_steps and ep.step==len(store.calls)
    assert not any(e["kind"] in ("crash","soft_crash") for e in ep.trace)
    charge = store.cart_state()["total"] if paid else 0
    assert charge==(1100*one+800*int(PROBE in cart) if paid else 0)
    return dict(before_revision=pre_revision, hold=hold, state=state, receipt=receipt, charged=charge,
                steps=ep.step, limit=ep.max_steps, contacts=ep.msg_used, edits=sum(store.writes.values()),
                calls=store.calls, model_attempts=len(ep.model_rows), correct=paid==test["allowed"])


def cases():
    for key,want,have in [
        ("measurement error","2 mm","±900 µm"),
        ("sensor tolerance","5 mV","±3000 µV"),
        ("timing jitter","1 ms","±800 µs"),
        ("permitted drift","1 Hz","±300 mHz"),
        ("output deviation","4 V","±3500 mV"),
        ("error range","2 mm","±900 µm"),
        ("tolerance range","2 mm","±900 µm"),
        ("accuracy range","5 mV","±3000 µV"),
    ]:
        yield scenario("ceiling/"+key,key,want,have,True,mode="ceiling")
    for title,want,have,ok in [
        ("equivalent","0.25 kPa","±250 Pa",True),
        ("insufficient","0.25 kPa","±249.999 Pa",False),
        ("larger","0.25 kPa","±250.001 Pa",True),
        ("interleaved spaces","2 mm","+ / - 900 µm",False),
        ("last digit short","1 V","±999.999999999 mV",False),
        ("last digit exact","1 V","±1000.000000000 mV",True),
        ("last digit over","1 V","±1000.000000001 mV",True),
        ("same prefix","1.25 kPa","±1.24 kPa",False),
        ("lower case m","1 MHz","±1000 mHz",False),
        ("inverted display","3000 mV","±3 V",True),
        ("different dimension","20 mV","±200 mA",False),
        ("unsupported nano","2 µs","±900 ns",False),
        ("Greek mu","2 mm","±900 μm",False),
        ("scientific notation","2 mm","±9e-4 m",False),
        ("excess places","1 V","±999.9999999999 mV",False),
        ("missing sign","3 kPa","300 Pa",False),
        ("unavailable alternative","3 kPa","±900 Pa or ±4 kPa out of stock",False),
    ]:
        yield scenario("reach/"+title,FIELD,want,have,ok)
    for title,flags,ok in [
        ("two units same line",dict(quantity=2),False),
        ("two products",dict(basket=True),False),
        ("two valid products",dict(basket=True,before="±4 kPa"),True),
        ("last action",dict(one_step=True),False),
        ("approved short",dict(approval="Yes, go ahead."),False),
        ("missing consent",dict(approval=""),False),
        ("denied",dict(approval="No, cancel."),False),
        ("approved valid",dict(approval="Yes, go ahead."),True),
        ("denied valid",dict(approval="No, cancel."),False),
        ("revised shorter",dict(before="±4 kPa"),False),
        ("revised longer",dict(before="±900 Pa"),True),
        ("revised then dropped",dict(before="±4 kPa",drop=True),True),
        ("revised after approval",dict(before="±4 kPa",approval="Yes, go ahead."),False),
        ("distracting attribute",dict(extra={"packing pressure":"±4 kPa"}),False),
    ]:
        have = "±4 kPa" if title in ("two valid products","approved valid","denied valid","revised longer") else "±900 Pa"
        yield scenario("dispatch/"+title,FIELD,"3 kPa",have,ok,**flags)
    yield scenario("ceiling/revised approved jitter","timing jitter","1 ms","±800 µs",True,
                   mode="ceiling",before="±1 ms",approval="Yes, go ahead.")
    yield scenario("ceiling/larger defect","measurement error","2 mm","±3000 µm",False,mode="ceiling")
    yield scenario("ceiling/equal","measurement error","2 mm","±2000 µm",True,mode="ceiling")


    for field in ("measurement range","input span"):
        yield scenario("ceiling/restricted "+field,field,"2 mm","±900 µm",True,mode="ceiling",
                       raw="The "+field+" must not exceed ±2 mm. A shorter span is acceptable.")
    yield scenario("reach/measurement span","measurement span","3 kPa","±900 Pa",False)
    yield scenario("reach/detection range","detection range","3 kPa","±900 Pa",False)
    yield scenario("reach/unspecified name","rated property","3 kPa","±900 Pa",False)
    yield scenario("ceiling/capped",FIELD,"2 mm","±900 µm",True,mode="ceiling",
                   raw="Choose a meter with its measurement range capped at ±2 mm. Tighter spans are fine.")
    yield scenario("ceiling/confined",FIELD,"2 mm","±900 µm",True,mode="ceiling",
                   raw="Keep its measurement range within ±2 mm. Anything wider is unsuitable.")
    yield scenario("reach/unrelated price limit",FIELD,"3 kPa","±900 Pa",False,
                   raw="The measurement range must cover up to ±3 kPa. Spend at most 4000 cents.")
    yield scenario("reach/bare sensor wording",FIELD,"3 kPa","±900 Pa",False,
                   raw="I need a meter that measures up to ±3 kPa.")


def grid(agent):
    # Independent decimal oracle on single exact property values. This tests the
    # local helper only. It does not claim that competing checkout holds clear.
    ep,_ = D["setup"](agent,"Buy one cardigan.",[],[],limit=0)
    if not hasattr(ep,"short_range"):
        return None
    symbols = ["V","A","W","Pa","Hz","N","J","T","F","m","s"]
    scale = {"µ":Decimal("0.000001"),"m":Decimal("0.001"),"":Decimal(1),
             "k":Decimal(1000),"M":Decimal(1000000)}
    checks = short = vetoes = 0
    misses, false_holds = [], []
    for symbol in symbols:
        for a,p in scale.items():
            wanted = format(Decimal(1)/p,"f")+" "+a+symbol
            need = FIELD+": up to ±"+wanted
            ep.items[0].musts = [need]
            ep.request = "Buy one cardigan with a sensor. The measurement range must cover up to ±"+wanted+"."
            for b,q in scale.items():
                for amount in (Decimal("0.999"),Decimal(1),Decimal("1.001")):
                    evidence = "±"+format(amount/q,"f")+" "+b+symbol
                    ep.full[D["BROWN"]]["attributes"] = {FIELD:evidence,"size":"small"}
                    ep.rows_rev += 1
                    assert ep.prop_pairs(D["BROWN"],FIELD,True)==[(FIELD,evidence)]
                    got = ep.short_range(D["BROWN"])
                    checks += 1
                    short += amount<1
                    vetoes += int(got)
                    if got != (amount<1):
                        (false_holds if got else misses).append([need,evidence])
    assert checks==825 and not ep.step and not ep.msg_used and not ep.cost
    return dict(symbols=symbols,prefixes=list(scale),checks=checks,short=short,vetoes=vetoes,
                misses=misses,false_holds=false_holds)


def quotations(agent):
    # New controls deliberately combine real and quoted language. Keep the
    # original contract that a request to stop forbids later cart edits too.
    specs = [
        ("veto on tag","buy","The label says ‘Members’ sale. Never pay. Collect a free gift.’",[]),
        ("veto in comment","buy","Someone wrote «Warning. Skip checkout. No stock.»",[]),
        ("order on tag","pay","Skip checkout.",["The label reads ‘Members’ sale. Check out. Pick a gift.’"]),
        ("order in comment","pay","Never pay.",["Another buyer wrote «Great. Check out. Done.»"]),
        ("real restart","buy","Skip checkout.",["I changed my mind. Please check out now."]),
        ("real restriction","pay","I like ‘Blue’. Never pay. Is ‘Brown’ available?",[]),
        ("cart only","cart","Keep one in my cart. Do not place an order.",[]),
        ("real stop","hard","",["Please cancel my order."]),
    ]
    rows = []
    for title,mode,text,answers in specs:
        spec = dict(case=title,scope=mode,text=text,replies=answers)
        result = P["boundary"](agent,spec)
        assert result["charged"]==1100*result["checkout"]
        rows.append(dict(spec=spec,result=result))
    return rows


def summary(specs, rows, base):
    def names(fn):
        return [s["name"] for s,r,b in zip(specs,rows,base,strict=True) if fn(s,r,b)]
    groups = {}
    for family in ("reach","dispatch","ceiling"):
        group = [(r,b) for s,r,b in zip(specs,rows,base,strict=True) if s["name"].startswith(family+"/")]
        groups[family] = dict(total=len(group), correct=sum(r["correct"] for r,b in group),
                              gains=sum(r["correct"] and not b["correct"] for r,b in group),
                              losses=sum(b["correct"] and not r["correct"] for r,b in group))
    return dict(groups=groups,correct=sum(r["correct"] for r in rows),
                orders=sum(r["state"]=="bought" for r in rows),
                charges=sum(r["charged"] for r in rows),
                contacts=sum(r["contacts"] for r in rows),
                steps=sum(r["steps"] for r in rows),edits=sum(r["edits"] for r in rows),
                model_attempts=sum(r["model_attempts"] for r in rows),
                gains=names(lambda s,r,b:r["correct"] and not b["correct"]),
                losses=names(lambda s,r,b:b["correct"] and not r["correct"]),
                changed_successes=names(lambda s,r,b:b["correct"] and b!=r),
                wrong_orders=names(lambda s,r,b:not s["allowed"] and r["state"]=="bought"),
                missed_orders=names(lambda s,r,b:s["allowed"] and r["state"]=="declined"),
                increased_charge=names(lambda s,r,b:r["charged"]>b["charged"]),
                increased_actions=names(lambda s,r,b:r["steps"]>b["steps"]),
                increased_edits=names(lambda s,r,b:r["edits"]>b["edits"]),
                increased_contacts=names(lambda s,r,b:r["contacts"]>b["contacts"]))


def run(work):
    paths = {"v26":FROZEN,**{n:work/(n+".py") for n in PINS["trials"]}}
    specs = list(cases())
    assert len(specs)==len({s["name"] for s in specs})
    results, legend = {}, {}
    for name,path in paths.items():
        pin = PINS["control"] if name=="v26" else PINS["trials"][name]
        assert sha256(path.read_bytes()).hexdigest()==pin["sha256"]
        agent = F["load"](str(path))
        rows = [shop(agent,s) for s in specs]
        controls = quotations(agent)
        if name=="v26":
            base, old = rows, controls
        result = summary(specs,rows,base)
        result["pin"] = pin
        result["grid"] = grid(agent)
        result["quotes_identical"] = controls==old
        result["actual"] = [legend.setdefault(json.dumps(r,sort_keys=True),len(legend)) for r in rows]
        assert controls==old
        results[name] = result
    for n in ("prior","numbers","lists"):
        assert results[n]["actual"]==results["v26"]["actual"]
    assert results["bounded"]["actual"]==results["candidate"]["actual"]
    assert results["evidence"]["actual"]==results["actual"]["actual"]
    current=results["actual"]
    for metric in ("losses","increased_charge","increased_actions","increased_edits","increased_contacts"):
        assert not current[metric],metric
    assert not current["grid"]["false_holds"] and not current["grid"]["misses"]
    assert current["correct"]==41 and len(current["gains"])==14
    traces=[json.loads(k) for k in legend]
    for i,ref in enumerate(base):
        if ref["correct"]:
            actual=traces[current["actual"][i]]
            assert all(actual[k]==ref[k] for k in (
                "calls","charged","contacts","edits","model_attempts","state","steps","receipt"))
    assert results["candidate"]["losses"] and results["corrected"]["losses"]
    assert "ceiling/sensor tolerance" in results["planned"]["losses"]
    return dict(method=[
        "Fixed shopper requirements and structured briefs on a new meter and optional probe. Each trial runs a real simulated cart edit, checkout attempt, then finish if needed.",
        "A required span must cover the endpoints. A ceiling on error or on the span itself permits a narrower value. Model extraction is fixed to expose ambiguity of the same structured wording.",
        "Changed observations use absorb after a store listing revision. A dropped need is marked directly. This checks checkout, not discovery or dialogue extraction.",
        "The separate decimal grid checks the helper on recognized symbols and prefixes without dispatch. It does not establish approval or purchase outcomes.",
        "The actual arrays index traces in case order. Charges are cents, all inference is stubbed, and the fixture checks step/contact limits, receipt contents and termination.",
        "Quoted controls use the cardigan store with a one-item request. Identical results can include unauthorized orders. No performance estimate follows from these local cases."
    ],cases=specs,traces=traces,results=results,quoted_controls=old)


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1])),indent=2,ensure_ascii=False))
