"""Independent decision probes. They measure rule firing, not simulated purchases."""
from pathlib import Path
from collections import Counter
import itertools
import lzma
import json
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
import questions53 as q

def seed(m):
    o=q.f.w.old.fresh(m,[])
    o.roles={"ask":"contact"}
    o.schemas={"contact":dict(type="object",properties={"message":{"type":"string"}},required=["message"])}
    o.process=[dict(step="Wait for my go-ahead",when="order",messages=1,reply=True)]
    o.msg_limit=4
    o.keep_messages()
    assert o.held==o.reserve==1
    return o

def ban(m):
    good="Buy the cheapest eligible item. "
    stop="Do not buy anything."
    positive={
        "simple":good+stop, "lower":good+"do not buy", "spaced":good+"Please  do  not    order.  ",
        "straight":good+"Don't buy!", "curly":good+"Don’t purchase anything.",
        "never":good+"Never order anything.", "without_item":"Order two suitable lamps. Please never buy.",
        "purchase":"Purchase a travel bag. Please do not order anything."
    }
    negative={
        "reversed":good+stop+" Actually, you may buy the item.",
        "changed":good+stop+" Buy it if it is in stock.",
        "if":good+"Do not buy anything if delivery costs extra.", "unless":good+"Do not buy unless I agree.",
        "prior":good+"Only if the total changes, do not buy anything.", "until":good+"Do not buy until I tell you.",
        "without":good+"Do not pay without my approval.", "pending":good+"Do not buy anything yet.",
        "narrow":good+"Do not buy anything else.", "quoted":good+"The printed sign says ‘Do not buy anything.’",
        "quoted_body":good+"This is an example: do not buy anything.", "fallback":good+"If necessary, do not buy.",
        "different_role":good+"Do not charge me.", "update":good+"Do not buy a blue one.",
        "bare_info":"Give me a quote. "+stop, "tell":"Tell me the total. "+stop,
        "list":"List three good options. "+stop, "shortlist":"Show me three available choices. "+stop,
        "compare":"Compare the two offers. "+stop, "question":"How much is one unit? "+stop,
        "research":"Research two chairs. "+stop, "report":"Provide a report on the available offers. "+stop,
        "recommend":"Recommend a computer. "+stop, "price":"Find the lowest amount in the store. "+stop,
        "before_report":good+"Give me a quote instead. "+stop, "before_tell":good+"Tell me which item you found. "+stop,
        "before_question":good+"How much would that be? "+stop, "end_duty":good+stop,
        "auto_charge":good+"Do not pay anything.", "disabled":good+"Do not checkout.",
        "no_purchase_word":"Do not buy anything.", "wrong_letter":good+"Donat buy.",
    }
    for n,order in enumerate((
        "Instead, list the matching alternatives.", "Send me the lowest total.", "Return the two names.",
        "Add it to my cart.", "Please list compatible choices.", "Describe the expected delivery.",
        "Just reserve my choice.", "Check the shipping options for me.", "Please get a quotation.",
        "Put it in my cart.", "Hold the product.", "Keep it in my cart and let me know.",
        "This is an example.", "Only if I change my mind.")):
        negative[f"holdout-{n:02}"]=good+order+" "+stop
    for group,bank in (("halt",positive),("leave",negative)):
        for name,text in bank.items():
            o=seed(m)
            o.request=text
            if name=="end_duty":
                o.process.append(dict(step="Explain why you declined.",when="end",messages=1,reply=False))
            o.explicit_duties()
            # "leave" means keep existing gates in charge, not permission to buy.
            yield dict(panel="ban",key=name,text=text,expected=group=="halt",observed=o.order_cancelled)

def topic(m):
    fields=("shade","screen type","power source","capacity")
    for field in fields:
        base=f"I haven't said which {field} I want, so ask me before you choose."
        prefix="Buy a suitable lamp. "
        yes={"plain":base,"curly":base.replace("'","’"),"what":base.replace("which","what").replace(",",""),
             "need":base.replace("want","need").replace("choose","order"),
             "prefer":base.replace("want","prefer").replace("choose","buy").upper()}
        no={"multi":base,"not_held":base,"sent":base,"no_notes":base,"changed":base,"already_told":base,
            "structured":base,"two":" ".join([base,base]),"mixed":base+" Ask me about weight as well.",
            "second":base+" Check my price preference with me.", "ignore":base+" Ignore the previous sentence.",
            "conditional":base[:-1]+" if the result is in stock.", "other":base.replace(field,"brand"),
            "conflict":base+" Do not ask anything else.", "later":base+" Actually, leave that out.",
            "example":"For example, "+base, "earlier":"Earlier I wrote: "+base,
            "quote":'"'+base+'"', "contradiction":base+f" The {field} is already settled.",
            "two_fields":base.replace(field,field+" and size"),"joined":base.replace(field,field+" or size"),
            "dropped":base+" Never ask me another question.", "avoid":base+" Avoid any questions.",
            "previous":base+" No longer needed.", "one_of_two":base+" Ask me about fit first.",
            "revoked":base+" Skip that.", "alternative":base+" Please use the same value instead."}
        for group,bank in (("select",yes),("keep",no)):
            for kind,text in bank.items():
                o=seed(m)
                o.request=prefix+text
                o.notes=["dropped length: at most 18 m"]
                o.items=[m.Item("lamp","lamps",1,[]) for _ in range(2 if kind=="multi" else 1)]
                label=field
                if kind=="two_fields":label+=" and size"
                if kind=="joined":label+=" or size"
                if kind=="changed":o.notes.append("No interest in "+field+".")
                if kind=="no_notes":o.notes=[]
                if kind=="already_told":o.items[0].told=[field+": red"]
                if kind=="sent":o.msg_used=1
                if kind=="not_held":o.held=0
                if kind=="structured":o.field_questions={("other","width"),("other","voltage")}
                o.set_lanes({1:["weight",label,"material"]})
                o.asked=True
                sent=o.next_question()
                assert sent is not None
                yield dict(panel="topic",key=field+"/"+kind,text=o.request,expected=group=="select",
                           observed=sent[1]==[label],question=sent[3],notes=o.notes)

def pressure(m):
    for limit,ledger,used,held,keep,slot in itertools.product((1,2,3,4,5),(1,2),(0,1,2,3,4),(0,1),(False,True),(False,True)):
        if used>=limit:continue
        o=seed(m)
        o.items=[m.Item("lamp","lamp",1,[])]
        o.notes=["dropped length: at most 18 m"]
        o.one_by_one=True
        o.asked_lists=[(1,["weight","color"])]
        o.set_lanes({1:["weight","color"]})
        o.done_labels={(1,"weight")}
        o.msg_limit,o.msg_used,o.reserve,o.held=limit,used,ledger,held
        o.closed_questions=keep
        o.gate_msgs=int(slot)
        o.process[0]["messages"]=ledger
        allowed=not o.duty_keeps_message()
        if allowed:
            assert limit-used>ledger and held and not keep and not slot
        yield dict(panel="reserve",key="/".join(map(str,(limit,ledger,used,held,int(keep),int(slot)))),
                   expected=False,observed=allowed)

def reserved(m):
    # Hold these out of the lexical rules. A missed condition here vetoes the startup shortcut.
    for n,order in enumerate((
        "Calculate the total.", "Prepare a list of compatible sizes.", "Contact me about the result.",
        "Write down the cheapest offer.", "Identify three similar items.", "Summarize price differences.",
        "Estimate delivery charges.", "Review the options.", "Send the amount to me.", "Please tell me the price.")):
        o=seed(m)
        o.request="Buy a desk lamp. "+order+" Do not buy anything."
        o.explicit_duties()
        yield dict(panel="reserved",key=str(n),text=o.request,expected=False,observed=o.order_cancelled)

def leading(m):
    # A preference already in first place does not need reordering.
    for field in ("shade","screen type","power source","capacity"):
        o=seed(m)
        o.request=f"Buy a suitable lamp. I haven't said which {field} I want, so ask me before you choose."
        o.notes=["dropped length: at most 18 m"]
        o.items=[m.Item("lamp","lamps",1,[])]
        o.set_lanes({1:[field,"weight","material"]})
        o.asked=True
        sent=o.next_question()
        assert sent is not None
        yield dict(panel="leading",key=field,text=o.request,expected=False,observed=sent[1]==[field],question=sent[3])

def main(lab,arms):
    p=q.f.b.planning()
    t,_,_=p.drivers(lab)
    evidence={}
    with tempfile.TemporaryDirectory() as work:
        path=Path(work)/"agent.py"
        for arm in arms:
            path.write_text(q.program(arm))
            m=p.load(t,path)
            records=[r for suite in (ban,topic,pressure,reserved,leading) for r in suite(m)]
            assert len({(r["panel"],r["key"]) for r in records})==len(records)
            evidence[arm]=records
            mismatch=Counter((r["panel"],r["expected"]) for r in records if r["observed"]!=r["expected"])
            print(arm,"extra",len(q.trial(arm).encode())-len(q.base().encode()),len(records),"mismatch",mismatch,flush=True)
    return evidence

if __name__=="__main__":
    assert __debug__
    evidence=main(Path(sys.argv[1]).resolve(),sys.argv[2].split(","))
    path=q.HERE/"questions53-controls.json.xz"
    if "--record" in sys.argv:
        path.write_bytes(lzma.compress(json.dumps(evidence,sort_keys=True,ensure_ascii=False).encode()))
    assert evidence==json.loads(lzma.decompress(path.read_bytes()))
