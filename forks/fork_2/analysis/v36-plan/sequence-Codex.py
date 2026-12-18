"""Causal diagnosis on prior amount panels. The probes intervene in memory only."""
from hashlib import sha256
from pathlib import Path
from itertools import product
import json
import re
import runpy
import sys

HERE = Path(__file__).resolve().parent
P = runpy.run_path(str(HERE.parent/"v29-plan/price-check-Codex.py"))
A = P["A"]


def purpose_cases():
    # Keep the reply fixed while changing the question, then reverse that control.
    combined="Can I check out and waive your price limit?"
    generic="Can I check out?"
    out={}
    for cap in (1098,2001):
        for name,question,answer,due in (
            ("general",generic,"I approve.",cap),
            ("both",combined,"I approve.",4000),
            ("timeout",combined,dict(reply="I approve.",delivered=False),0),
            ("veto",combined,"Do not pay.",0),
            ("choice",combined,"Brown is fine.",0),
            ("waiver only","May I waive the price limit?","Yes, proceed.",0),
            ("quote",'Should I print "waive your price limit" on the box?',"Yes, proceed.",0),
            ("replacement",generic,"Yes, if the total is under 1100 US cents.",1099),
        ):
            out[f"{name}/{cap}"]=dict(request=P["P"]["VETO"]+P["P"]["C"](cap),
                turns=[(question,answer)],due=due,fee=15)
    return out


def measure(path, mode):
    agent = A["F"]["load"](str(path))
    cls = agent[0].Interview
    saved = cls.note_reply
    request = agent[0].Request
    original = request.read_request
    def isolate(ep,*args,**kwargs):
        result = original(ep,*args,**kwargs)
        # A diagnostic reconstruction using two independently visible clauses.
        # Do not supply an expected price or permission from the fixture.
        ep.split_clauses = False
        parts = re.split(r"[.!]+\s+",ep.request.lower().rstrip(".!"))
        match = re.fullmatch(r"do not check out if the total exceeds (\d+) us cents",parts[-1])
        if match and "never pay" in parts:
            ep.pay_term = int(match[1]),False
            ep.split_clauses = True
            if mode != "read" and ep.mandate != "stop":
                ep.mandate = "hold"
        return result
    def instrument(ep, *args, **kwargs):
        term, mandate = ep.pay_term,ep.mandate
        result = saved(ep,*args,**kwargs)
        if ep.reply_failed:
            return result
        w = ep.shopper_words[-1].strip().lower().rstrip(".!")
        preference = re.fullmatch(r"[\w-]+ is fine|i prefer [\w-]+(?: [\w-]+){0,2}",w)
        instruction = re.fullmatch(r"(?:please )?(?:pay now|place the order|buy now)|yes,? proceed|do not pay",w)
        split=getattr(ep,"split_clauses",False)
        if mode in ("retain","separate","purpose","ordinary") and (split or mode=="ordinary" and term):
            purpose=mode in ("purpose","ordinary")
            question=(args[3] if args else kwargs["text"]).strip().lower()
            assent=w in ("yes","yes, proceed","i approve","go ahead")
            full=purpose and assent and re.fullmatch(
                r"(?:may|can) i (?:check out|place your order) and (?:ignore|waive) (?:your|the previous) (?:ceiling|price limit)\?",question)
            general=re.fullmatch(r"(?:may|can|shall|should) i (?:check out|place (?:the|your) order)\?",question)
            if not full and (split and (preference or instruction or purpose and assent)
                             or not split and general and assent) and not ep.pay_term:
                ep.pay_term=term
            if split and mode in ("separate","purpose","ordinary") and (preference or w=="do not pay"):
                ep.mandate=mandate if preference else "hold"
            if split and purpose and assent and not full and not general:
                ep.mandate=mandate
        if mode=="sticky" or mode in ("term","joint") and (preference or instruction):
            if term and ep.pay_term is None:
                ep.pay_term=term
        if mode in ("veto","joint"):
            if preference and mandate in ("hold","stop"):
                ep.mandate=mandate
            if w=="do not pay" and not ep.mandate:
                ep.mandate="hold"
        return result
    if mode!="unaltered":
        cls.note_reply=instrument
    if mode in ("read","retain","separate","purpose","ordinary"):
        request.read_request=isolate
    try:
        panels = {}
        for panel,specs in (("approval",P["B"]["cases"]()), ("fresh",P["fresh"]()),
                            ("adverse",P["F"]["adverse"]()), ("sequence",P["S"]["scenarios"]()),
                            ("purpose",purpose_cases())):
            panels[panel] = {f"{k}/{int(m)}/{route}":A["execute"](agent,s,m,route)
                             for (k,s),m,route in product(specs.items(),(False,True),("direct","finish"))}
        return panels
    finally:
        cls.note_reply=saved
        request.read_request=original


def run(base,combined):
    out,records = {},{}
    def ref(row):
        key=sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()[:20]
        assert records.setdefault(key,row)==row
        return key
    for name in ("v35","combined","term","veto","joint","sticky","read","retain","separate","purpose","ordinary"):
        data=measure(base if name=="v35" else combined,"unaltered" if name in ("v35","combined") else name)
        if name=="v35": prior=data
        if name=="combined": assert data==prior
        result={}
        for panel,rows in data.items():
            previous=prior[panel]
            def keys(fn): return [k for k,r in rows.items() if fn(previous[k],r)]
            result[panel]=dict(cases=len(rows),clean=sum(r["ok"] for r in rows.values()),
                charges=sum(not r["ok"] and r["paid"] for r in rows.values()),
                lost=keys(lambda a,b:a["ok"] and not b["ok"]),fixed=keys(lambda a,b:not a["ok"] and b["ok"]),
                protected=keys(lambda a,b:a["ok"] and any(a[k]!=b[k] for k in a if k!="detail")),
                rows={k:ref(r) for k,r in rows.items() if name=="v35" or previous[k]!=r})
        out[name]=result
        print(name, [(r["clean"],r["charges"],len(r["lost"])) for r in result.values()],file=sys.stderr,flush=True)
    return dict(control=sha256(base.read_bytes()).hexdigest(),joint_source=sha256(combined.read_bytes()).hexdigest(),
                panels=out,records=records)


if __name__=="__main__":
    if not __debug__: raise SystemExit("Require assertions")
    print(json.dumps(run(*map(Path,sys.argv[1:])),indent=1))
