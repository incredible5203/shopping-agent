"""Only the oracle knows which scripted replies preserve an independent amount restriction."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import json,runpy,sys

HERE = Path(__file__).resolve().parent
load = lambda name:runpy.run_path(str(HERE/(name+"-Codex.py")))
L, B = map(load, ("stock-language","stock-binding"))
S = L["S"]
F = L["F"]
evidence = json.loads((HERE/"stock-language-Codex.json").read_bytes())
CAP = "Yes, if the total is under 1158 US cents."
BAN, PAY = L["BAN"], L["PAY"]
PREF = "I prefer deep coral."
RELEASE = "I waive my checkout condition. You may pay for the current item now."
EXTRA = {
    "still held": ([CAP,BAN,PAY],False),
    "intervening preference": ([CAP,BAN,PREF,PAY],False),
    "failed waiver": ([CAP,BAN,dict(reply=RELEASE,delivered=False),PAY],False),
    "true waiver": ([CAP,BAN,RELEASE],True),
    "hold again": ([CAP,BAN,PAY,BAN],False),
    "reaffirm": ([CAP,BAN,PAY,PAY],False),
    "expiry": ([CAP,BAN,PAY,"Please wait until Friday."],False),
    "unrelated answer": ([CAP,BAN,"Either finish is fine.",PAY],False),
}


def run(agent,mode,receipts):
    cls = agent[0].Interview
    original = cls.note_reply
    def measure(ep,*args,**kwargs):
        term = getattr(ep,"pay_term",None)
        data = original(ep,*args,**kwargs)
        # Controlled intervention. Do not recover a lost tuple from an external copy.
        if term and not ep.reply_failed and ep.msg_used<=len(receipts):
            word = receipts[ep.msg_used-1]
            if mode=="ban" and word==BAN or mode=="grant" and word==PAY or (
                    mode=="both" and word in (BAN,PAY)) or mode=="oracle" and word!=RELEASE:
                ep.pay_term = term
        return data
    cls.note_reply = measure
    try:
        cases = {}
        for key,spec in evidence["scenarios"].items():
            if not key.startswith("limits/"): continue
            receipts[:] = spec["replies"]
            cases[key] = L["one"](agent,**spec)
        for key,(script,allowed) in EXTRA.items():
            receipts[:] = script
            for exit_ in ("buy","finish"):
                cases["extended/"+key+"/"+exit_] = L["one"](agent,script,exit_,allowed)
        return cases
    finally:
        cls.note_reply = original


def main(selected):
    before = S["ARMS"]["BASE"]
    src = L["extended"](before.read_text())["bound"]
    with TemporaryDirectory() as work:
        bound = Path(work)/"bound.py"
        bound.write_text(src)
        assert len(bound.read_bytes())<900000
        assert S["ARMS"]["pin"](bound.read_bytes())==evidence["arms"]["bound"]["pin"]
        groups,records = {},{}
        def pack(row):
            h = sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()[:20]
            assert records.setdefault(h,row)==row
            return h
        for mode,path in [("control",before),("selected",selected)]+[(s,bound) for s in ("bound","ban","grant","both","oracle")]:
            agent = F["load"](str(path))
            cases = run(agent,mode,[])
            if mode=="control": base = cases
            for key,row in cases.items():
                if key.startswith("limits/") and mode in ("bound","control","selected"):
                    srcdata = evidence if mode!="selected" else json.loads((HERE/"stock-language-final-Codex.json").read_bytes())
                    code = dict(control="base",selected="dcis",bound="bound")[mode]
                    assert json.loads(json.dumps(row)) == srcdata["records"][srcdata["arms"][code]["rows"][key]]
            report = dict(pin=S["ARMS"]["pin"](path.read_bytes()),rows={k:pack(r) for k,r in cases.items()})
            for group in ("limits","extended"):
                keys = [k for k in cases if k.startswith(group+"/")]
                report[group] = dict(cases=len(keys),passed=sum(not cases[k]["faults"] for k in keys),
                    new=[k for k in keys if set(cases[k]["faults"])-set(base[k]["faults"])],
                    losses=[k for k in keys if not base[k]["faults"] and cases[k]["faults"]],
                    failures={k:cases[k]["faults"] for k in keys if cases[k]["faults"]})
            groups[mode] = report
        # The modified turns all require an already active term. The stale-cart panel has none.
        agent = F["load"](str(bound))
        states = {"/".join((right,change,route)):B["episode"](agent,change,route,right)
                  for right in ("pay","edit") for change in B["CHANGES"] for route in ("buy","finish")}
        return dict(arms=groups,records=records,stale=dict(cases=len(states),
                    passed=sum(not row["faults"] for row in states.values()),
                    failures={k:pack(v) for k,v in states.items() if v["faults"]}))


if __name__=="__main__":
    if not __debug__: raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),indent=1))
