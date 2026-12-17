"""Disposable trials for omitted subjects in pre-selection disclosures."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys
import tempfile


HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PIN = "0a2813d4f4967f5ee85071af0353de5f6c1bc0c7d23c7b56783772a17565c940"
D = runpy.run_path(str(HERE.parent / "v25-build/duties.py"))
F = D["F"]


def trial(source: str) -> str:
    anchor = "        return [(step,raw)]\n"
    assert source.count(anchor) == 1
    extra = r'''            if (not named and len(plan)==1 and len(parts)>1 and subject in ({'before','choosing'},{'before','selecting'})
                    and not re.search(r"\b(?:both|(?:each|every|all) (?:items?|products?|of)|entire|unless|except|instead|without|approval|consent|wait|stop|if|until)\b",raw)):
                hits = []
                for part in parts:
                    names = owners(part)
                    for line in re.split(r'(?<=[.!?])\s+',part):
                        if re.match(r'(?:please )?(?:show|tell|list|give) me ',line) and traits & _plain_words(line):
                            if (len(names)!=1 or not re.fullmatch(r'(?:please )?(?:show|tell|list|give) me (?:what the shelf offers|the (?:available )?options)[.! ]*',line.split(',')[0])
                                    or not re.search(r'(?:^|[.!?]\s+)(?:i (?:need|want)|buy) [^.!?]{0,40}\b'+re.escape(names[0].lower())+r'\b',part)):
                                return [(step,raw)]
                            hits += names
                if len(hits)==1:
                    return [(step+' for '+hits[0],raw)]
'''
    return source.replace(anchor, extra+anchor)


def broad(source: str) -> str:
    anchor = '            parts = re.split('
    pos = source.index(anchor, source.index('    def choice_steps('))
    return source[:pos] + "            subject -= {'before','choosing','selecting'}\n" + source[pos:]


def branch(path, root, group):
    disclose = runpy.run_path(str(HERE.parent / "v25-paid/disclosure-Codex.py"))
    package = root/(group+"-v27-s0")
    checks = json.loads((HERE.parent/"v27-paid/results-Codex.json").read_bytes())["cells"][group]["v27"]
    for name,pin in checks["records_sha256"].items():
        assert sha256((package/name).read_bytes()).hexdigest() == pin
    world, = (package/"worlds").glob("X0-t-56b3551396+*.json")
    disk = json.loads(world.read_bytes())
    with (package/"calls.jsonl").open() as stream:
        r, = [r for r in map(json.loads,stream) if r["episode"] == "X0:"+disk["task"] and
              "You prepare a shopping task" in str(r["request"]["messages"])]
    brief = json.loads(r["response"]["choices"][0]["message"]["content"])
    if group == "K6":
        # Stop just before the original disclosure instead of replaying the later purchase.
        first = next(n for n,call in enumerate(disk["canonical_calls"]) if call["name"]=="contact_customer")
        for field in ("canonical_calls","canonical_observations","calls"):
            disk[field] = disk[field][:first+1]
    fixture = disclose["FIX"]
    load = fixture["load"]
    fixture["load"] = lambda _: load(str(path.resolve()))
    try:
        result = disclose["probe"](disk,brief,27,"recorded")
    finally:
        fixture["load"] = load
    return dict(result, prefix=len(disk["calls"])-1)


def select(source: str) -> str:
    """Add veto checks around local disclosure matching, leaving generic invitations untouched."""
    anchor = "        return [(step,raw)]\n"
    assert source.count(anchor)==1
    extra = r'''            if (not named and len(plan)==1 and len(parts)>1 and subject in ({'before','choosing'},{'before','selecting'})
                    and not re.search(HOLD_REPLY+'|'+APPROVAL_ASK+
                        r'|\b(?:both|each|(?:every|all) (?:items?|products?|of)|entire|unless|except|after|without|stop|if|until|payment|pay|order only|hold|cancel|purchase|wait|consent|ask|agree|answer|contact|permission|consult|must|first|veto|revoke|authorize|decide|only when|do not)\b',raw)):
                hits = []
                for part in parts:
                    names = owners(part)
                    for line in re.split(r'(?<=[.!?])\s+',part):
                        if re.match(r'(?:please )?(?:show|tell|list|give) me ',line) and traits & _plain_words(line):
                            if (len(names)!=1 or not re.fullmatch(r'(?:please )?(?:show|tell|list|give) me (?:what the shelf offers|the (?:available )?options)[.! ]*',line.split(',')[0])
                                    or not re.search(r'(?:^|[.!?]\s+)(?:i (?:need|want)|buy) [^.!?]{0,40}\b'+re.escape(names[0].lower())+r'\b',part)):
                                return [(step,raw)]
                            hits += names
                if len(hits)==1:
                    return [(step+' for '+hits[0],raw)]
'''
    return source.replace(anchor, extra+anchor)


def checks(agent):
    root = "Buy a cardigan. Also, I need a hoodie. "
    disclose = "Tell me what the shelf offers."
    basic = root + disclose
    summary = "Tell the shopper what the shelf offers before choosing"
    green = "Green please."
    pair = ("cardigan","hoodie")
    cases = [
        ("direct display", basic, "hoodie", green),
        ("reversed products", basic, "hoodie", green),
        ("different owner", "Buy a hoodie. Also, I want a cardigan. "+disclose, "cardigan", "Blue please."),
        ("owner first", "I want a cardigan. "+disclose+" Also, buy a hoodie.", "cardigan", "Blue please."),
        ("separate lines", basic.replace(". Also, ", ".\n"), "hoodie", green),
        ("unknown subject", "Buy a cardigan and a hoodie. Also, "+disclose, None, green),
        ("mixed segment", "I want a hat. Also, I want a cardigan and a hoodie. "+disclose, None, green),
        ("negative request", root+"Do not tell me what the shelf offers.", None, green),
        ("quoted request", root+'The brochure says "Tell me what the shelf offers."', None, green),
        ("other item", root+"Tell me what the shelf offers for the jacket.", None, green),
        ("group", root+"Tell me what the shelf offers for both.", None, green),
        ("except owner", root+"Tell me what the shelf offers, except for the hoodie.", None, green),
        ("two notices", "Buy a cardigan. "+disclose+" Also, I want a hoodie. "+disclose, None, green),
        ("conditional", root+"Tell me what the shelf offers, but only after asking the manager first.", None, green),
        ("require approval", basic+" Confirm the basket with me before paying.", None, green),
        ("omitted approval", basic+" I need to approve the basket first.", None, green),
        ("require consultation", basic+" Consult me before you buy anything.", None, green),
        ("wait for consent", basic+" Wait for my consent.", None, green),
        ("stop order", basic+" Do not place an order.", None, green),
        ("stay in research", basic+" This is research only. No transactions.", None, green),
        ("pause at checkout", basic+" Leave the cart for me to check out.", None, green),
        ("cancel reply", basic, None, "No, cancel."),
        ("stop reply", basic, None, "Stop. Do not buy anything."),
        ("reply declines payment", basic, None, "Green please, but don't place an order."),
        ("query only reply", basic, None, "Green please. I am only comparing prices."),
        ("reply requires approval", basic, None, "Green please. I must approve the basket first."),
        ("delivery failed", basic, None, F["DELIVERY_FAIL"]),
        ("no messages", basic, None, green),
        ("no ending reserve", basic, None, green),
        ("explicit approved", basic, "hoodie", green),
        ("explicit denied", basic, None, green),
        ("full subject", basic, "hoodie", green),
        ("ordinary preserved", root+"Tell me what the hoodie shelf offers.", "hoodie", green),
    ]
    for label,request,target,reply in cases:
        step = summary
        answers = [reply]
        if label in ("full subject","ordinary preserved") or label.startswith("explicit"):
            step = "Tell the shopper what the hoodie shelf offers."
        if label.startswith("explicit"):
            answers.append("Yes, proceed." if label=="explicit approved" else "No, cancel.")
        limit = 0 if label=="no messages" else 3
        steps = 2 if label=="no ending reserve" else 22
        ep,store = D["setup"](agent,request,[step],answers,products=pair[::-1] if label=="reversed products" else pair,
                          limit=limit,steps=steps,approval=label.startswith("explicit"))
        ep.finish()
        ending,bag = store.ended or ("unfinished",{})
        bought = ending=="bought"
        price = store.cart_state()["total"] if bought else 0
        if target:
            chosen = "p-h00002" if target=="hoodie" else D["BLUE"]
            passed = (bought and len(bag)==2 and bag.get(chosen)==1 and 0<price<=4000 and
                      bool(store.messages) and target in store.messages[0] and
                      all(v in store.messages[0] for v in (("red","green") if target=="hoodie" else ("blue","brown"))))
        else:
            passed = ending=="declined"
        assert not ep.cost and ep.msg_used<=limit and ep.step<=steps
        yield dict(case=label, expected=target or "decline", result=ending, purchased=bag, charged=price,
                   steps=ep.step, messages=store.messages, writes=store.writes, calls=ep.calls, passed=bool(passed))


def main(paid, old, extra):
    source=(FORK/"agent_v27.py").read_text()
    assert sha256(source.encode()).hexdigest()==PIN
    variants = dict(control=source,broad=broad(source),initial=trial(source),guarded=select(source))
    authority=runpy.run_path(str(HERE/"authority-Codex.py"))
    reserve=runpy.run_path(str(HERE/"source-Codex.py"))["reserve"]
    for key,fn in [("early",authority["initial"]),("final",authority["trial"])]:
        variants[key+"_a"]=fn(source)
        variants[key+"_ca"]=fn(select(source))
        variants[key+"_dt_ca"]=fn(select(reserve(source,"dt")[0]))
    variants.update({p.stem:p.read_text() for p in extra})
    results={}
    with tempfile.TemporaryDirectory() as work:
        for name,text in variants.items():
            path=Path(work)/(name+".py")
            path.write_text(text)
            agent=F["load"](str(path))
            cases=list(checks(agent))
            duties=[*D["transactions"](agent),*D["scope"](agent),*D["interactions"](agent),*D["archives"](agent,old)]
            if name=="control":
                control=cases
            assert [r["case"] for r in cases]==[r["case"] for r in control]
            def diff(won):
                return [b["case"] for a,b in zip(control,cases,strict=True) if a["passed"]!=b["passed"] and b["passed"]==won]
            results[name]=dict(bytes=len(text.encode()),sha256=sha256(text.encode()).hexdigest(),
                    gains=diff(True),losses=diff(False),passed=sum(r["passed"] for r in cases),cases=cases,
                    new_edits_on_required_decline=[b["case"] for a,b in zip(control,cases,strict=True)
                                                  if b["expected"]=="decline" and not a["writes"] and b["writes"]],
                    duties=len(duties),failed=[r["case"] for r in duties if not r["passed"]],
                    branches={g:branch(path,paid,g) for g in ("smoke-basket","K6")})
    assert len(results["broad"]["losses"])>0
    return results


if __name__=="__main__":
    paid, old, *extra = map(Path,sys.argv[1:])
    print(json.dumps(main(paid,old,extra),indent=2))
