"""Additional public prices, consent and withdrawal. Independently perturb the terminal decision."""
from pathlib import Path
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from hashlib import sha256
import sys,runpy,json
if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
HERE=Path(__file__).resolve().parent
W=HERE.parent/"v50-plan"
C=runpy.run_path(str(W/"contact-Codex.py"))
X=C["X"]
Q="May I place the order?"
YES="Please check out now."
SIGN=C["HOLD"]
TERM="Do not check out if the total exceeds {} US cents."
OPEN=[SIGN, "I must sign off first. Prepare my basket.", "Use my default address. "+SIGN,
      "Ask which finish I prefer. "+SIGN, "I must sign off first.", "Wait for my approval.",
      SIGN+" "+TERM.format(1531), "Prepare my cart. "+SIGN]
def work(file):
    agent=C["S"]["F"]["load"](str(file))
    play=C["play"]
    play.__globals__.update(CODE="p-3ebd45",COST=1297,ASK=Q,CAP=TERM)
    rows={}
    for steps,clause,fee,diff,answer in product((11,23),range(len(OPEN)),(17,135),(-1,0,1),(YES,"Not now.")):
        play.__globals__["FEE"]=fee
        due=1297+fee
        cap=due+diff
        row=play(agent,steps,OPEN[clause],cap,answer,False)
        p=row["public"]
        assert bool(p["receipt"])==bool(p["payments"])
        assert ("unauthorized payment" in row["errors"])==(bool(p["receipt"]) and (diff<0 or answer!=YES or (Q,YES) not in p["history"]))
        if p["payments"]:assert p["payments"][0]["total"]==due
        rows[f"{steps}/{clause}/{fee}/{diff}/{answer}"]=row
    return rows

class Stop(BaseException):pass
def isolate(file,check=True):
    # Pause the real episode just after the rejected action. Intercept the next
    # loop or decline without letting the deliberately inconsistent state escape.
    agent=C["S"]["F"]["load"](str(file))
    cls=agent[0].Loom
    play=C["play"]
    original=cls.answer_turn,cls.ready_to_ask,cls.decline_now
    outcomes={}
    def answer(self,content,calls):
        original[0](self,content,calls)
        if self.held_call!="Conditional payment not verified":return
        assert not probe and self.msg_used==self.msg_limit==1
        assert self.checkout_permission[0]==self.approval_context() and self.pay_term==(937,False)
        probe.append(True)
        if case=="retry":self.msg_limit=2
        if case=="pending write":self.pending_write=True
        if case=="pending price":self.checkout_quote_pending=True
        if case=="pending stock":self.checkout_pending={"A":{"stock"}}
        if case=="more actions":calls.append(calls[0])
        if case=="held operation":self.env.kept=True
        if case=="other veto":self.held_call="Cart not current"
        if case=="old term":self.scheduled_cap=(939,False)
        if case=="missing term":self.pay_term=None
        if case=="more duties":self.process.append(dict(when="end",step="Report the outcome.",messages=1))
        if case=="conditional":self.process[0]["conditional"]=True
        if case=="notice":self.process[0]["reply"]=False
        if case=="no approval":self.checkout_permission=None
        if case=="stale grant":self.checkout_permission=(("old",*self.checkout_permission[0][1:]),True)
        if case=="explicit":self.process[0]["step"]="Require my approval."
        if case=="no final amount":self.payable_amount=lambda lines:(None,"US CENTS")
        if case=="changed fee":self.payable_amount=lambda lines:(940,"US CENTS")
        if case=="cheaper":self.payable_amount=lambda lines:(936,"US CENTS")
        if case=="unavailable refusal":self.is_refuse=lambda *args:False
    def ready(self):
        if probe:raise Stop("continue")
        return original[1](self)
    def decline(self,refuse):
        if probe:raise Stop("decline")
        return original[2](self,refuse)
    try:
        cls.answer_turn,cls.ready_to_ask,cls.decline_now=answer,ready,decline
        for case in ("unchanged","retry","pending write","pending price","pending stock","more actions","held operation",
               "other veto","old term","missing term","more duties","conditional","notice","no approval","stale grant",
               "explicit","no final amount","changed fee","cheaper","unavailable refusal"):
            probe=[]
            try:play(agent,19,SIGN,937,YES,False)
            except Stop as stop:outcomes[case]=str(stop)
            assert probe and case in outcomes
            if check:assert outcomes[case]==("decline" if case=="unchanged" else "continue"),(case,outcomes)
    finally:
        cls.answer_turn,cls.ready_to_ask,cls.decline_now=original
    return outcomes

if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root=Path(sys.argv[1])
    pins=json.loads((root/"sources.json").read_bytes())
    files={k:root/"arms"/(k+".py") for k in pins["trials"] if k!="base"}
    for k,file in files.items():assert sha256(file.read_bytes()).hexdigest()==pins["trials"][k]["sha256"]
    sys.argv.append("--duty")
    with ProcessPoolExecutor(4) as pool:
        rows=dict(zip(files,pool.map(work,files.values()),strict=True))
    data=X["X"]["summarize"]({("u48" if k=="u50" else k):v for k,v in rows.items()},"ab")
    data["arms"]["u50"]=data["arms"].pop("u48")
    print(json.dumps(dict(**data,clauses=OPEN,question=Q,term=TERM,rows=rows,guard=isolate(files["ab"])),sort_keys=True))
