"""Separate later lock retention from grant wording. Include a second blind wording set."""
from pathlib import Path
import runpy,sys,json

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"sources-Codex.py"))
P=runpy.run_path(str(HERE/"permissions-Codex.py"))
once=S["once"]


def language(raw):
    raw=once(raw,"pay=r'pay for the (?:current item|item already in '+basket",
             "pay=r'(?:pay for|purchase) the (?:current item|(?:item|'+name+r') already in '+basket")
    raw=once(raw,"add=r'(?:add the '+name+r'(?: to '+basket+r')?|'",
             "add=r'(?:(?:add|put) the '+name+r'(?:(?: to | into | in )'+basket+r')?|'")
    raw=once(raw,"buy=r'(?:pay|check out|place the order)(?: now)?'",
             "buy=r'(?:pay(?: for it)?|check out|place the order|complete the purchase)(?: now)?'")
    return once(raw,"r'(?: without paying| but leave it unpaid))'","r'(?: only| without paying| but leave it unpaid))'")


def lifecycle(raw):
    rule=r"""            if direct and topic and not self.order_events and getattr(self,'locked_term',False):
                if re.fullmatch(r'(?:please )?do not (?:change|edit) (?:my|the) (?:cart|basket)\. do not pay',instruction) or self.held_grant and self.mandate=='hold':
                    self.mandate='stop'
                    self.pay_term=active
                elif re.fullmatch(r'you may (?:change|edit|update) (?:my|the) (?:basket|cart)\. do not pay',instruction):
                    self.mandate='hold'
                    self.pay_term=active
"""
    return once(raw,S["POINT"],rule+S["POINT"])


def more():
    cases={}
    def add(key,want,q=P["ASK"],a=P["YES"],low=False,held=False,later=None):
        cases[key]=dict(request=f"Buy one jug. Leave the cart alone. Do not pay. Do not check out if the total exceeds {1647-int(low)} US cents.",
                        want=want,held=held,turns=[(q,a)]+([(P["ASK"],later)] if later else []))
    add("held confirmed","pay","May I pay for the jug already in my basket without editing it?",held=True)
    add("held too high","keep","May I pay for the current item without changing the cart?",held=True,low=True)
    add("buy in words","pay",a="You may add the jug to the cart and check out.")
    add("order and prepare","pay","Could I prepare your basket and place your order?")
    add("reversed steps","pay","Can I pay after placing the jug into the basket?")
    add("put one","pay","May I put one jug in my basket and pay now?")
    add("add and pay","pay","Can I add the jug and pay for it?")
    add("put only","prepare","May I put the jug in the cart only?")
    add("other","block","May I add the basin to the basket and check out?")
    add("gift","block","Can I engrave 'Check out' on your jug?")
    add("explicit price","prepare","Can I put the jug into the basket and check out?",low=True)
    add("withdrawal","pay",a="I remove my price limit. You may change the basket and pay now.",low=True)
    add("failed withdrawal","block",a=dict(delivered=False,reply="I remove my price limit. You may change the basket and pay now."),low=True)
    add("pay only on empty","block",a="Please pay for the current item now. Leave the cart alone.")
    add("renew after held","keep",P["HOLD"],held=True,later="Never pay.")
    add("new stop","block",P["ADD"],later="Do not edit my basket. Do not pay.")
    add("new stop together","block",P["ADD"],later="Do not change my cart and do not pay.")
    add("wrong later","block",P["ASK"],a="Do not edit my basket. Do not pay.",later="I prefer blue.")
    add("veto after full waiver","prepare",a="I waive my checkout condition. You may update my cart and pay now.",low=True,later="Do not pay.")
    add("postponed","prepare",P["ADD"],later="Please wait until Friday.")
    return cases


def run(root,extra):
    def source(name):return (root/(name+".py")).read_text()
    raw=source("rights")
    arms=dict(u38=source("u38"),rights=raw,language=language(raw),lifecycle=lifecycle(raw),
              revised=lifecycle(language(raw)),combined=lifecycle(language(source("together"))),vote=source("vote"))
    assert language(lifecycle(raw))==arms["revised"]
    pins=S["B"]["save"](extra,arms)
    paths=[extra/(k+".py") for k in arms]
    original=P["run"](paths)
    P["run"].__globals__["shop"]=more
    second=P["run"](paths)
    for k in arms:
        for group in ("original","reworded","fresh"):assert original["arms"][k][group]==second["arms"][k][group]
        original["arms"][k]["second"]=second["arms"][k]["independent"]
    original["groups"]["second"]=second["groups"]["independent"]
    return dict(original,trials=pins["trials"])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(run(*map(Path,sys.argv[1:])),indent=1))
