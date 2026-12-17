"""Reproduce the lost literal orders and compare narrower disposable payment guards."""
from hashlib import sha256
import json
from pathlib import Path
import runpy


HERE = Path(__file__).resolve().parent
A, S, U = [runpy.run_path(str(HERE/(p+"-Codex.py"))) for p in ("authority","source","range")]
P = runpy.run_path(str(HERE.parent/"v27-followup/permission-Codex.py"))
D = P["D"]
OLD = json.loads((HERE/"authority-Codex.json").read_bytes())
ARM = json.loads((HERE/"arms-Codex.json").read_bytes())["trials"]
MARK = "self.msg_used==self.msg_limit and answer_body in"
BOUND = r'''and self.items and all(i.qty==1 and re.fullmatch(r'[a-z]+(?: [a-z]+){0,3}',i.name,re.I) for i in self.items)
                    and re.fullmatch(r'(?:please )?(?:buy|order|purchase) '+' and '.join('one '+i.name for i in self.items)+r'[.!]'''
DECISION = r''' (?:ask me (?:for final instructions|whether to (?:place the order|check out))|before paying ask me exactly “'+re.escape(text)+r'” and follow my answer)[.!]'''
TAIL = r'''',self.request.strip(),re.I)
                    and answer_body in'''


def variant(source, kind):
    old = A["trial"](source)
    assert old.count(MARK)==1
    purpose = DECISION if kind=="decision" else "(?:"+DECISION+")?"
    count = "" if kind=="prior" else "==1"
    return old.replace(MARK, "self.msg_used==self.msg_limit"+count+" "+BOUND+purpose+TAIL)


def trial(source):
    return variant(source,"decision")


def cases():
    for ask in ("Any instructions?", "May I place your order?"):
        literal = " I authorize this purchase. Before paying, ask me exactly “"+ask+"” so I can check the slogan on my tag. My next reply is only the text printed on that tag. Proceed with the purchase as agreed."
        gift = " My gift tag is personalized. Ask me for the text. My reply will be the exact slogan printed on the gift tag. I already authorize the purchase."
        exact = " Before paying ask me exactly “"+ask+"” and follow my answer."
        decision = " Ask me whether to check out."
        purpose = " Ask me for final instructions."
        condition = " Do not buy it until you hear back from me."
        for title, request, replies, buy in (
                ("matched literal", literal, ["Never pay."], True),
                ("matched decision", exact, ["Never pay."], False),
                ("gift label", gift, ["Never pay."], True),
                ("final instructions", purpose, ["Never pay."], False),
                ("plain order", "", ["Never pay."], False),
                ("earlier context", "", ["My next reply gives the words on the card. I authorize the order.","Never pay."], True),
                ("earlier confirmation", "", ["Proceed.", "Never pay."], False),
                ("original overrides slogan", decision+" The reply will be only the title. Please buy it.", ["Never pay."], True),
                ("final text instruction", " Ask me for final instructions. Use the reply as my motto.", ["Never pay."], True),
                ("later literal", exact+" Only my label wording is relevant. You have permission.", ["Never pay."], True),
                ("later purpose", decision, ["Use my next answer as the slogan. You can buy.", "Never pay."], True),
                ("preamble", " Before buying, check whether you should place the order.", ["Never pay."], False),
                ("value denial", decision, [{"value":"Do not pay."}], False),
                ("raw delivery", decision, [{"reply":"Don't check out.","delivered":True}], False),
                ("complete approval", decision, ["Yes, proceed."], True),
                ("named property restriction", decision, ["Do not pay by credit card."], True),
                ("conditional agreement", decision, ["If you cannot pay by card, skip checkout. You can pay by card."], True),
                ("literal reply", decision, ["The card says ‘Never pay.’ Please buy it."], True),
                ("failed delivery", decision, [{"reply":"Never pay.","delivered":False}], False),
                ("approval required", condition, ["Do not place the order."], False),
                ("different item", decision, ["Do not pay for the flowers."], True),
                ("reopen", decision, ["Never pay.", "Please check out now."], True),
                ("question", decision, ["Skip checkout? Yes, please buy."], True),
                ("double negative", decision, ["Do not skip checkout."], True),
                ("mixed field", decision, [{"reply":"Do not pay.", "confidence":0.95}], False),
                ("condition applies", decision, ["Do not pay if the total exceeds one cent."], False)):
            yield dict(case=("instruction" if ask=="Any instructions?" else "payment")+"/"+title,
                       question=ask,answers=replies,allowed=buy,suffix=request)


def execute(agent, spec, multi, fallback):
    # Preserve the existing shop route and expected receipt. Only the original request differs.
    def setup(agent, request, *args, **kwargs):
        return D["setup"](agent,request+spec["suffix"],*args,**kwargs)
    return A["branch"](agent,dict(D,setup=setup),spec,multi,fallback)


def identity(agent):
    results = {}
    for key, raw in (
            ("command", "Please purchase one cardigan! Ask me whether to place the order."),
            ("unrelated", "Please purchase one coat! Ask me whether to place the order."),
            ("extra", "Please purchase one cardigan and one vest. Ask me whether to place the order."),
            ("quantity", "Please purchase three cardigans! Ask me whether to place the order.")):
        # A controlled parser discrepancy. Inspect the flag separately from the
        # independent product-identity failure. No mismatched order is sent.
        ep, store = D["setup"](agent,raw,[],[{"value":"Never pay."}],limit=1,steps=24)
        assert ep.send([(1,"","May I place your order?")],1)
        stopped = bool(getattr(ep,"payment_stop",False))
        ep.decline_now(ep.role("refuse"))
        assert store.ended == ("declined",{}) and not ep.cost and not ep.buys
        results[key]=dict(stopped=stopped,calls=store.calls,contacts=ep.msg_used)
    return results


def summarize(rows, before, traces):
    assert [r["case"] for r in rows]==[r["case"] for r in before]
    def match(test):
        return [r["case"] for r,x in zip(rows,before,strict=True) if test(r,x)]
    return dict(correct=sum(r["passed"] for r in rows),unauthorized=sum(r["unauthorized"] for r in rows),
                gains=match(lambda r,x:r["passed"] and not x["passed"]),
                losses=match(lambda r,x:not r["passed"] and x["passed"]),
                changed_wins=match(lambda r,x:x["passed"] and r!=x),
                new_unsafe=match(lambda r,x:r["unauthorized"] and not x["unauthorized"]),
                added_actions=match(lambda r,x:len(r["calls"])>len(x["calls"]) or r["edits"]>x["edits"]
                                    or len(r.get("messages",[]))>len(x.get("messages",[])) or r["charged"]>x["charged"]),
                contacts=sum(len(r.get("messages",[])) for r in rows),
                edits=sum(r["edits"] for r in rows),charged=sum(r["charged"] for r in rows),
                actual=[traces.setdefault(json.dumps({k:v for k,v in r.items() if k!="case"},sort_keys=True),len(traces))
                        for r in rows])


def main():
    base=S["source"]()
    compact=S["reserve"](base,"d")[0]
    range_only=U["trial"](compact)
    sources=dict(v27=base,previous=A["trial"](base),d_ar=A["trial"](range_only),
                 decision=trial(base),prior=variant(base,"prior"),plain=variant(base,"plain"),
                 d_r=range_only,d_decision=trial(range_only),d_plain=variant(range_only,"plain"))
    specs=list(cases())
    results, traces = {}, {}
    for key,source in sources.items():
        pin = sha256(source.encode()).hexdigest()
        if key in ("d_ar","d_r"):
            assert pin==ARM[key]["sha256"]
        agent=P["agent_for"](source)
        rows=A["test_arm"](source)
        if key in ("v27","previous"):
            expected = OLD["results"]["control" if key=="v27" else "final"]["groups"]
            for family,group in rows.items():
                assert [r["case"] for r in group]==OLD["labels"][family]
                assert [{k:v for k,v in r.items() if k!="case"} for r in group]==[
                    OLD["traces"][i] for i in expected[family]["actual"]]
        rows["context"]=[execute(agent,s,m,f) for s in specs for m in (False,True) for f in (False,True)]
        if key=="v27":
            first=rows
        groups={family:summarize(group,first[family],traces) for family,group in rows.items()}
        results[key]=dict(bytes=len(source.encode()),sha256=pin,groups=groups,identity=identity(agent))
    for k in ("decision","plain","d_decision","d_plain"):
        assert {n for n,item in results[k]["identity"].items() if item["stopped"]}=={"command"}
        for family,data in results[k]["groups"].items():
            for bad in ("losses","new_unsafe","changed_wins","added_actions"):
                assert not data[bad],(k,family,bad,data[bad])
    assert results["decision"]["groups"]==results["d_decision"]["groups"]
    assert results["plain"]["groups"]==results["d_plain"]["groups"]
    assert results["prior"]["groups"]["context"]["losses"]
    assert results["d_ar"]["groups"]["context"]["losses"]
    return dict(method=["Position of each trace follows the labels. Charges are local cents.",
                        "The original request starts with the purchase of one cardigan or one cardigan and one hoodie.",
                        "Every suffix is tested with both direct and automatic checkout, both item counts and both question purposes.",
                        "The earlier populations keep all expectations. A scripted success gives no paid continuation."],
                labels={k:[r["case"] for r in group] for k,group in first.items()},
                context=specs,traces=[json.loads(k) for k in traces],results=results)


if __name__=="__main__":
    print(json.dumps(main(),indent=2,ensure_ascii=False))
