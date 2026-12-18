"""Localize the remaining flask failures. Deliberately narrow interventions, never installed."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json,sys,runpy

HERE=Path(__file__).resolve().parent
load=lambda k:runpy.run_path(str(HERE/(k+"-Codex.py")))
H=load("holdout-authority")
once=load("amount")["once"]
POINT="            if self.held_grant and direct and topic and ("
PRICE="""            if direct and limit=='stop' and active and not self.order_events and not re.search(r'\\b(?:lift|remove)\\b',text.lower()):self.pay_term=active
"""
PAY="""            if direct and limit=='stop' and self.held_cart() and not self.order_events and (
                    instruction=='go ahead' and re.fullmatch(r'may i pay for the current item without changing your basket\\?',text.lower()) or
                    re.fullmatch(r'please pay for the current item now\\. leave my basket alone',instruction)):
                self.held_grant=self.approval_context()
"""
EDIT="""            if direct and not self.order_events and limit in ('stop','hold'):
                if instruction=='go ahead' and text.lower().endswith('without paying?') or re.fullmatch(r'you may (?:edit|change) (?:my|the) (?:cart|basket)\\. do not pay',instruction):self.mandate='hold'
                if limit=='stop' and (instruction=='never pay. leave my basket alone' or text.lower()=='may i remove your checkout ceiling?'):self.mandate='stop'
"""
BROAD="""            if limit=='stop':self.mandate=limit
"""
JOINT="""            if direct and limit=='stop' and active and not self.order_events and instruction=='go ahead':
                if self.held_cart() and text.lower()=='may i pay for the current item without changing your basket?':
                    self.mandate=''
                    self.held_grant=self.approval_context()
                if not self.held_cart() and re.fullmatch(r'may i add the [\\w-]+ to your basket and check out[?]',text.lower()):self.mandate=''
                if not self.held_cart() and re.fullmatch(r'may i remove your price ceiling, add the [\\w-]+ and check out[?]',text.lower()):
                    self.mandate=''
                    self.pay_term=None
"""


def contrasts():
    # These are substitutions after the flask interventions. Require the same actual order.
    cases=H["cases"]()
    extra={}
    for k,words in (
        ("locked/pay without edit","May I pay for the item already in your basket without editing it?"),
        ("empty/prepare","May I add the flask to your basket but leave it unpaid?"),
        ("empty/prepare and charge","May I add the flask to my cart and place the order?"),
        ("empty/all","May I lift your price limit, add the flask and check out?"),
        ("held/waiver only","May I remove your price ceiling?")):
        extra[k]=dict(cases[k],question=words)
    extra["locked/cart syntax"]=dict(cases["locked/explicit"],
        request=cases["locked/explicit"]["request"].replace("basket","cart"))
    return extra


def run(frozen,candidate):
    raw=candidate.read_text()
    with TemporaryDirectory() as d:
        paths=[frozen,candidate]
        for tag in ("intake","price","pay","edit","payprice","separate","broad","joint"):
            x=raw
            if tag in ("intake","price","payprice","separate","joint"):
                x=once(x,"x!='it is a gift'","x not in ('it is a gift','leave my basket alone')")
            edits=(PRICE if tag in ("price","payprice","separate") else "")
            edits+=PAY if tag in ("pay","payprice","separate") else ""
            edits+=EDIT if tag in ("edit","separate") else ""
            edits+=BROAD if tag=="broad" else ""
            if tag=="joint":edits=PRICE+PAY+EDIT+JOINT
            if edits:x=once(x,POINT,edits+POINT)
            path=Path(d)/(tag+".py")
            path.write_text(x)
            paths.append(path)
        outcome=H["compare"](paths)
        env=H["compare"].__globals__
        original=env["cases"]
        try:
            env["cases"]=contrasts
            outcome["reworded"]=H["compare"]([frozen,candidate,paths[-1]])
        finally:
            env["cases"]=original
    for k,r in outcome["arms"].items():
        r["versus_selected"]=[j for j in r["residual"] if j not in outcome["arms"][candidate.stem]["residual"]]
    return outcome


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(run(*map(Path,sys.argv[1:])),indent=1))
