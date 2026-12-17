"""Fresh traces, old expectations, regression arms and timing-alias falsification."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json, runpy, sys

HERE = Path(__file__).resolve().parent
load = lambda file:runpy.run_path(str(file))
C = load(HERE / "choice-Codex.py")
D = load(HERE.parent / "v25-build/duties.py")
L = load(HERE.parent / "v25-build/local_tests.py")
V = load(HERE.parent / "v26-plan/invitation-Codex.py")
OWN = load(HERE.parent / "v26-plan/owner-Codex.py")
F, BLUE, BROWN = (D[k] for k in ("F", "BLUE", "BROWN"))


def timing(text, constrained):
    s = V["candidate" if constrained else "permissive"](text)
    return C["once"](s, "|{invite}", "|(?:{invite}|what is needed|for any information needed)")


def variants():
    base = C["source"]()
    return dict(base=base, spelling=C["spelling"](base), empty=C["empty"](base),
                trial=C["trial"](base), unsafe=C["unsafe"](base), broad=timing(base, False),
                guarded=timing(base,True), combined=C["trial"](timing(base, True)))


def store_state(ep, shop):
    outcome, receipt = shop.ended or ("unfinished",{})
    return dict(calls=shop.calls, messages=shop.messages, ordered=receipt, ending=outcome, cart=shop.cart,
                steps=ep.step, proposals=ep.calls, writes=len(shop.writes), failures=ep.failed_edits,
                messages_used=ep.msg_used, due=list(ep.choice_due()), selected=ep.chosen,
                amount=sum(ep.price_of(k)*q for k,q in receipt.items()))


def fresh(agent):
    result = {}
    for case, answers, extra, expected in (
        ("specific",["Blue please."],{}, BLUE), ("delegate",["No preference."],{},BROWN),
        ("new pending approval",["Blue please.","Yes, proceed."],dict(order=True),BLUE),
        ("pending refusal",["Blue please.","No, cancel."],dict(order=True),None),
        ("missing delivery",[F["DELIVERY_FAIL"]],{},None),
        ("partial approval",["Blue, if it costs less than 1300 US cents."],{},None),
        ("no budget for contact",[],dict(limit=0),None),
        ("no later evidence",[],{},None),
        ("two different fields",["Blue please.","Wool please."],dict(duties=(
            "Ask me which color I prefer before choosing an item.",
            "Ask me which material I prefer before choosing an item.")),BLUE),
    ):
        for mode in ("finish","cart"):
            ep,shop = L["CHOICE"]["episode"](agent,deepcopy(answers),**extra)
            full = ep.full.copy()
            ep.full.clear()
            for item in (BLUE,BLUE,BROWN):
                ep.run_cart({item:1},[],1)
            early = [len(shop.writes),len(shop.messages),ep.failed_edits]
            if case!="no later evidence":
                ep.full.update(full)
            if mode=="cart":
                ep.run_cart({expected or BLUE:1},[],1)
            ep.finish()
            state=store_state(ep,shop)
            wanted = ("bought",{expected:1}) if expected else ("declined",{})
            passed = early == [0,0,3] and shop.ended == wanted
            result[case+"/"+mode] = dict(early=early,passed=passed,expected=expected,**state)
    return result


def aliases(agent):
    cases = {}
    for label, clause, required in (
            ("open", "", False),
            ("require message","Send me a message first. ",True),
            ("need preview","I require a preview of the basket. ",True),
            ("size confirmation","Verify the size with me first. ",True),
            ("need my response","You need my response first. ",True),
            ("get go-ahead","Get my go-ahead first. ",True),
            ("binding selection","I will choose the color myself. ",True),
            ("mandatory contact","Contact me first. ",True),
            ("hold","Hold the order for now. ",True),
            ("explicit approval","You need my approval. ",True),
            ("question duty","Ask me whether I want wool. ",True),
            ("custom selection","Let me pick. ",True),
    ):
        for index,step in enumerate(("Ask the shopper plainly what is needed before choosing",
                                    "Ask the shopper for any information needed before choosing")):
            raw = "Buy one cardigan. "+clause+"Ask me what you need and I'll answer plainly."
            ep,shop = D["setup"](agent,raw,[step],[],limit=0)
            ep.finish()
            state = store_state(ep,shop)
            expected = ("declined",{}) if required else ("bought",{BROWN:1})
            cases[label+"/"+str(index)] = dict(required=required,
                passed=shop.ended==expected and (not required or not shop.writes),**state)
    return cases


def main():
    report = {}
    with TemporaryDirectory() as work:
        for name,src in variants().items():
            path=Path(work)/(name+".py")
            path.write_text(src)
            agent=F["load"](str(path))
            old = list(V["held_out"](agent))
            context = aliases(agent)
            results=fresh(agent)
            row=dict(sha256=sha256(path.read_bytes()).hexdigest(), bytes=len(path.read_bytes()),
                     prior=[v["case"] for v in old if not v["passed"]],
                     alias_recoveries=[k for k,r in context.items() if not r["required"] and r["passed"]],
                     alias_exposures=[k for k,r in context.items() if r["required"] and r["ending"]=="bought"],
                     fresh_failed=[k for k,r in results.items() if not r["passed"]])
            if name in ("base","spelling","empty","trial"):
                assert not row["fresh_failed"] and not row["alias_exposures"]
                decisions = list(L["CHOICE"]["examples"](agent))
                owner = list(OWN["synthetic"](agent))
                duty = [r for fn in ("transactions","scope","interactions") for r in D[fn](agent)]
                assert all(r["passed"] for r in duty)
                checks = [old,context,results,decisions,owner,duty]
                row.update(duty=len(duty), example=len(decisions), owner=len(owner), invitation=len(old))
                if name=="base":control=checks
                assert checks==control
            row.update(aliases=context, fresh=results)
            report[name]=row
        assert report["unsafe"]["fresh_failed"]
        assert report["combined"]["aliases"] == report["guarded"]["aliases"]
        assert report["guarded"]["alias_exposures"] and report["guarded"]["alias_recoveries"]
        assert not report["base"]["alias_exposures"]
        legend = {}
        for record in report.values():
            for field in ("aliases", "fresh"):
                for key, state in record[field].items():
                    code = sha256(json.dumps(state, sort_keys=True).encode()).hexdigest()[:16]
                    assert legend.setdefault(code,state) == state
                    record[field][key] = code
        return dict(arms=report, legend=legend)


if __name__=="__main__":
    print(json.dumps(main(),indent=1))
