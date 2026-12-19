"""Distinguish a missing product detail from an unrelated block about a known listing."""
from collections import Counter
from itertools import product
from pathlib import Path
import copy, json, runpy, sys

S=runpy.run_path(str(Path(__file__).with_name("stores-Codex.py")))
F=S["F"]["F"]
CASES=("complete","split","one_field","third_member","package","old_variant","other_seller","notes","stale_after_full","other_variant_same_reader","partial_overwrite")
MODES=("normal","any_block","by_name","open_only","bound")


def play(agent,w,case,mode):
    visible,wanted=S["WORLDS"][w]
    parts=S["ITEMS"]
    focus=next(iter(wanted))
    sku=parts[focus][0]
    cards={i:S["LIB"]["listing"](parts[i][0],*copy.deepcopy(parts[i][2:])) for i in visible}
    genuine=case in ("complete","split","one_field","third_member","stale_after_full")
    cards[focus]["attributes"]={"length":"42 cm" if genuine else "33 cm","finish":"plain"}
    store=F["Store"]([])
    lines=[(parts[i][1],parts[i][2],q,["length: 42 cm"] if i==focus else []) for i,q in wanted.items()]
    ep=F["episode"](*agent,store,lines,budget=4000)
    store.listings={r["item_id"]:r for r in cards.values()}
    ep.request="Buy "+" and ".join(x[0] for x in lines)+". The "+parts[focus][1]+" must be 42 cm long."
    ep.id_key="item_id"
    ep.absorb({"results":[{k:v for k,v in c.items() if k!="attributes"} for c in cards.values()]})
    for i,c in cards.items():
        if i!=focus or case=="stale_after_full":ep.absorb(c)
    original=ep.ident
    def accept(record,in_list=False,depth=0):
        found=original(record,in_list,depth)
        if found or mode=="normal" or not isinstance(record,dict) or len(record)!=2:return found
        if mode in ("by_name","open_only","bound") and (depth or "attributes" not in record):return
        if mode in ("open_only","bound") and role!="open":return
        if mode=="bound" and not contract:return
        if record.get(ep.id_key) in ep.rows and any(isinstance(v,dict) for v in record.values()):
            return record[ep.id_key]
    ep.ident=accept
    response={"item_id":sku,"attributes":{"length":"42 cm","finish":"plain"}}
    role="open"
    # This signal is supplied by the experiment only. Actual observations do not carry it.
    contract=case in ("split","one_field","third_member","complete")
    if case=="complete":response=copy.deepcopy(cards[focus])
    if case=="third_member":response.update(title=cards[focus]["title"])
    if case=="one_field":response["attributes"].pop("finish")
    if case=="package":response["shipping_specification"]=response.pop("attributes")
    if case=="notes":response={"related":[response]}
    if case in ("old_variant","other_seller","stale_after_full"):
        # The same family ID is not a promise about the current offer.
        if case=="stale_after_full":response["attributes"]["length"]="31 cm"
        role="former_offer" if case!="other_seller" else "merchant_details"
    if case=="partial_overwrite":
        ep.absorb(cards[focus])
        response={"item_id":sku,"attributes":{"length":"42 cm","width":"20 cm"}}
    ep.observe(ep.role(role) or role,response)
    stored=copy.deepcopy(ep.full.get(sku,{}))
    plan=ep.proven_basket()
    ep.order_proven("shape study")
    if not ep.finished:ep.decline_now(ep.role("refuse"))
    assert not ep.model_rows and not ep.msg_used and ep.finished and store.ended
    bought={k:q for k,q in store.ended[1].items() if q}
    expected={parts[i][0]:q for i,q in wanted.items()} if genuine else {}
    return dict(tool=role,recognized=bool(stored),facts=ep.fact_keys(sku),plan=plan,calls=store.calls,paid=bought,
                expected=expected,result="correct" if bought==expected else "invalid" if bought else "missed")


def main(root):
    for arm in ("u51","ab"):
        agent=F["load"](str(root/"arms"/(arm+".py")))
        cases={f"{w}/{c}/{m}":play(agent,w,c,m) for w,c,m in product(S["WORLDS"],CASES,MODES)}
        if arm=="u51":base=cases
        assert base==cases
    return dict(rows=base,identical=["u51","ab"],counts={m:Counter(v["result"] for k,v in base.items()
               if k.endswith("/"+m)) for m in MODES})


if __name__=="__main__":print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
