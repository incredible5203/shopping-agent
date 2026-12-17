"""Trace who a choice belongs to. Owner matching does not change item proof."""
from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
from itertools import product
import sys,runpy,json

HERE=Path(__file__).resolve().parent
load=lambda k:runpy.run_path(str(HERE.parent/(k+"-Codex.py")))
G=load("v30-plan/choice-history")
E=load("v30-build/offer")
S=load("v31-plan/sources")
R,OLD,A=G["R"],G["OLD"],G["A"]
MATCH="            match = [n for n,item in enumerate(self.items,1) if len(self.items)==1 or _spelled(item.name) <= tokens]"
NARROW="""
            if not match:
                for n,item in enumerate(self.items,1):
                    head=_spelled(item.name)-set().union(*(_spelled(need.partition(':')[2]) for need in item.musts))
                    if head-{'item','product','piece','pair','set','one','pack','the','a'} and head<=tokens:
                        match.append(n)"""
LOOSE="""
            if not match:
                match=[n for n,item in enumerate(self.items,1) if _spelled(item.name)&tokens]"""


def variants():
    text=S["base"]()
    assert text.count(MATCH)==1
    return dict(base=text,head=text.replace(MATCH,MATCH+NARROW),overlap=text.replace(MATCH,MATCH+LOOSE))


def fresh(agent,mode,reverse,direct,responsive=False):
    items=E["PRODUCTS"][::(-1 if reverse else 1)]
    first,second=items.index("cardigan"),items.index("hoodie")
    target=E["BROWN"]
    duty="Ask which color I prefer for the cardigan."
    if mode=="modifier":duty="Ask which color I prefer for the wool item."
    if mode in ("group","denied"):duty="Tell me what the cardigan shelf offers before you choose."
    reply={"denied":"No.","group":"Yes.","out of stock":"Blue please."}.get(mode,"Brown please.")
    ep,store=E["setup"](agent,[duty],[reply],1,items)
    if responsive:
        # A new shopper approves a list of both products only. No fixed reply
        # is replayed to a substituted question. Both lines are eligible.
        assert mode=="group"
        respond=store.respond
        def answer(body):
            action=body.get("action") or {}
            if action.get("name")=="message_customer":
                text=action["args"]["text"]
                complete=all(x in text for x in (target,E["GREEN"],"May I choose these?"))
                store.replies[:]=["Yes." if complete else "I need both products listed together before I decide."]
            return respond(body)
        store.respond=answer
    one,two=ep.items[first],ep.items[second]
    one.name="wool cardigan"
    one.musts=["material: wool"]
    if mode=="missing":ep.full={i:r for i,r in ep.full.items() if not i.startswith("p-c")}
    if mode=="conflict":one.musts+=["material: cotton"]
    if mode=="adjacent":two.name="cotton cardigan"
    if mode=="tied":
        two.name="cotton cardigan"
        two.musts=["material: cotton"]
    if mode in ("group","denied"):ep.unavailable.update((E["BLUE"],E["RED"]))
    if mode=="out of stock":ep.unavailable.add(E["BLUE"])
    if mode=="unproven":one.musts=[]
    assert duty in ep.choice_due()
    pools=[ep.proven_candidates(n) for n in (1,2)]
    allowed=ep.offer_choices()
    expect_buy=mode in ("unique","group")
    contacts=int(mode in ("unique","denied","group","out of stock"))
    row=E["finish"](ep,store,[],{target:1,E["GREEN"]:1},expect_buy,contacts,direct)
    wanted=(first+1,"color: brown") if mode=="unique" else (0,[p[0] for p in pools]) if mode=="group" else None
    row["correct"] &= allowed==expect_buy and ep.chosen.get(duty)==wanted
    return dict(row,allowed=allowed,pools=pools)


def stores(agent):
    modes=("unique","modifier","unproven","group","denied","tied","adjacent","missing","conflict","out of stock")
    return {f"{m}/{int(rev)}/{int(direct)}":fresh(agent,m,rev,direct) for
            m,rev,direct in product(modes,(False,True),(False,True))}


def history(root,paths):
    R["PLAN"]["HISTORY"]=A["read"](OLD/"results-Codex.json")["cells"]
    old={(r["cell"],r["task"]):r["histories"] for r in A["read"](HERE.parent/"v30-plan/choice-history-Codex.json")["episodes"] if r["histories"]}
    out=[]
    for cell in sorted({k for k,t in old}):
        for frozen,ep,disk,rows in R["records"]("v29",root,cell):
            key=(cell,ep["task"])
            if key not in old:continue
            expected=G["EXPECTED"][key]
            rows.sort(key=lambda r:r["call"])
            states=None
            arms={}
            for arm,path in dict(recorded=frozen,**paths).items():
                result,events,counts,ref=G["measure"](path,ep,disk,rows,expected,states)
                if arm in ("recorded","base"):
                    assert result==expected["v29"] and events==old[key]
                    if arm=="recorded":states=ref
                arms[arm]=dict(exact=result["exact"],matched=result["matched"],prefix=result["prefix"],
                 reason=result.get("reason"),calls=len(events),sent=counts["sent"],first=events[:1],
                 same_history=events==old[key],proof_probes=sum(len(x["candidates"]) for x in events),
                 productive_probes=sum(bool(v) for x in events for _,v in x["candidates"]))
            out.append(dict(cell=cell,task=ep["task"],credit=expected["credited"],arms=arms))
    assert len(out)==len(old)==9
    return out


def main(root):
    out={}
    with TemporaryDirectory() as work:
        paths={}
        for arm,text in variants().items():
            path=paths[arm]=Path(work)/(arm+".py")
            path.write_text(text)
            agent=E["F"]["load"](str(path))
            prior=E["panel"](agent)
            rows=stores(agent)
            responsive={f"{int(rev)}/{int(direct)}":fresh(agent,"group",rev,direct,True)
                        for rev,direct in product((False,True),(False,True))}
            if arm=="base":base,protected=rows,prior
            def diff(test):return [k for k,r in rows.items() if test(base[k],r)]
            out[arm]=dict(pin=sha256(text.encode()).hexdigest(),cases=len(rows),passed=sum(r["correct"] for r in rows.values()),
                gains=diff(lambda b,r:r["correct"] and not b["correct"]),losses=diff(lambda b,r:b["correct"] and not r["correct"]),
                more_contacts=diff(lambda b,r:len(r["questions"])>len(b["questions"])),
                old_cases=len(prior),old_pass=sum(r["correct"] for r in prior.values()),
                old_changed=[k for k in prior if prior[k]!=protected[k]],rows=rows,responsive=responsive)
            print(arm,out[arm]["passed"],len(out[arm]["losses"]),file=sys.stderr,flush=True)
        return dict(stores=out,history=history(root,paths))


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=1))
