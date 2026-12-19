"""Known catalog study. Exercise the real basket solver and order path with independent expected variants."""
from collections import Counter
from copy import deepcopy
from itertools import product
from pathlib import Path
import json, sys, runpy

S = runpy.run_path(str(Path(__file__).with_name("stores-Codex.py")))
F = S["F"]["F"]
ITEMS, WORLDS = S["ITEMS"], S["WORLDS"]
ALT = "p-239f572"
CASES = ("exact","cheaper_wrong","substitute","no_stock","budget_exact","budget_short","hidden",
         "missing","alternate_key","numeric","unit_change","exclusion","set_member","subcomponent",
         "replacement","prefilled","keep_good","different_units","upper","lower","out_of_range",
         "unrelated_key","wrong_scale","preserve_existing","quantity_short","same_units")
# The fixture explicitly defines which alternate names represent the same field.
MAPPING = [("capacity","sheet capacity"), ("volume","liquid volume"),
           ("output","power output"), ("material","fabric material")]


def exercise(agent,w,rev,case,shortcut):
    visible,wanted = WORLDS[w]
    target = {ITEMS[i][0]:q for i,q in wanted.items()}
    edge = list(wanted)[-1 if rev else 0]
    sku, _, _, price, _ = ITEMS[edge]
    cards = {i:S["LIB"]["listing"](ITEMS[i][0], *deepcopy(ITEMS[i][2:])) for i in visible}
    focus = cards[edge]
    facts = focus["attributes"]
    attr, alias = MAPPING[edge]
    value = facts[attr]
    alt = deepcopy(focus)
    alt.update(item_id=ALT,price=price-41)
    budget = 6000
    prefill = {}
    accept = dict(target)
    requirements = {i:[": ".join(next(iter(ITEMS[i][4].items())))] for i in wanted}
    must = requirements[edge] = [attr+": "+value]
    if case in ("cheaper_wrong","substitute","prefilled","keep_good","replacement"):
        cards[9]=alt
        if case in ("cheaper_wrong","keep_good"):
            alt["attributes"][attr]="incompatible"
        else:
            accept[ALT]=accept.pop(sku)
            if case in ("substitute","replacement"):focus["in_stock"]=False
        if case in ("prefilled","keep_good","replacement"):prefill=target
    elif case=="preserve_existing":
        cards[9]=alt
        prefill=target
    elif case=="unrelated_key":
        must[0]="length: 30 cm"
        facts["shipping length"]="30 cm"
        accept={}
    elif case in ("same_units","quantity_short"):
        target[sku]=accept[sku]=3
        focus["in_stock"]=2 if case=="quantity_short" else 3
        if case=="quantity_short":accept={}
    elif case=="wrong_scale":
        must[0]="length: 30 cm"
        facts["length"]="300 cm"
        accept={}
    elif case=="no_stock":
        focus["in_stock"]=False
        accept={}
    elif case.startswith("budget"):
        budget=sum(ITEMS[i][3]*q for i,q in wanted.items())-int(case=="budget_short")
        if case=="budget_short":accept={}
    elif case=="hidden":
        requirements[edge]=[]
    elif case=="missing":
        del facts[attr]
        facts["unrelated detail"]=value
        accept={}
    elif case=="alternate_key":
        facts[alias]=facts.pop(attr)
    elif case in ("numeric","unit_change","different_units","upper","lower","out_of_range"):
        prop = "length"
        must[0] = prop+": "+{"upper":"at most 30 cm","lower":"at least 30 cm",
                            "out_of_range":"at least 30 cm"}.get(case,"30 cm")
        facts[prop]={"unit_change":"300 mm","different_units":"30 mm","out_of_range":"29 cm"}.get(case,"30 cm")
        if case in ("different_units","out_of_range"):accept={}
    elif case=="exclusion":
        must[0]=attr+": not "+value
        accept={}
    elif case in ("set_member","subcomponent"):
        # An enumerated compatible interface is a member. A blended fabric fails a purity constraint.
        must[0]="compatible ports: ZX-8" if case=="set_member" else "composition: pure cotton"
        facts["compatible ports"]="QX-9, ZX-8"
        facts["composition"]="cotton and linen"
        if case=="subcomponent":accept={}
    listing=list(cards.values())
    if rev:listing.reverse()
    lines=[(ITEMS[i][1],ITEMS[i][2],target[ITEMS[i][0]],requirements[i]) for i,q in wanted.items()]
    store=F["Store"](listing)
    ep=F["episode"](*agent,store,lines,budget=budget,pick="cheapest",steps=30,cart=prefill.items())
    ep.request="Buy the cheapest matching "+" and ".join(x[0] for x in lines)+"."
    if case=="preserve_existing":
        ep.brief["pick"]="any"
        ep.request="Buy the current basket as it stands. Do not edit my cart."
        ep.mandate=ep.request_scope()
    if case=="hidden":ep.items[list(wanted).index(edge)].told.extend(must)
    if shortcut=="first":
        original=ep.line_items
        ep.line_items=lambda *args: {} if sys._getframe(1).f_code.co_name=="proven_basket" else original(*args)
    if shortcut=="loose":
        strict=ep.need_holds
        ep.need_holds=lambda i,n,strict_mode=False: strict(i,n,False)
    pools=[ep.proven_candidates(i) for i in ep.item_numbers()]
    before=len(store.calls)
    plan=ep.proven_basket()
    assert len(store.calls)==before
    solved=ep.order_proven("independent fixtures")
    if not ep.finished:ep.decline_now(ep.role("refuse"))
    assert ep.finished and store.ended and not ep.model_rows and not ep.msg_used
    assert not any(e["kind"] in ("crash","soft_crash") for e in ep.trace)
    bought={k:q for k,q in store.ended[1].items() if q}
    expected=sum(store.listings[k]["price"]*v for k,v in accept.items())
    actual=sum(store.listings[k]["price"]*v for k,v in bought.items())
    outcome=("correct" if bought==accept else "missed" if not bought else "suboptimal" if
             case=="prefilled" and bought==target else "invalid")
    if case=="preserve_existing" and any("=" in entry for entry in store.calls):outcome="forbidden edit"
    if bought:assert store.calls[-1]==f"checkout {actual}"
    return dict(pools=pools,plan=plan,expected=accept,bought=bought,expected_total=expected,total=actual,
                calls=store.calls,solved=solved,outcome=outcome)


def run(agent,mode):
    return {f"{w}/{int(r)}/{c}":exercise(agent,w,r,c,mode) for w,r,c in product(WORLDS,(False,True),CASES)}


def main(root):
    data={}
    for arm in ("u51","room","a","b","ab"):
        agent=F["load"](str(root/"arms"/(arm+".py")))
        rows=run(agent,"normal")
        if arm=="u51":base=rows
        assert rows==base
        data[arm]=S["H"](rows)
    tests={}
    for mode in ("loose","first"):
        rows=run(agent,mode)
        tests[mode]={k:v for k,v in rows.items() if v!=base[k]}
    print(json.dumps(dict(digests=data,cases=base,other=tests,
        counts={w:Counter(row["outcome"] for k,row in base.items() if k.startswith(w+"/")) for w in WORLDS}),sort_keys=True))


if __name__=="__main__":main(Path(sys.argv[1]))
