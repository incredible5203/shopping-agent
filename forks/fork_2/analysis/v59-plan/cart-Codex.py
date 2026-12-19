"""One write can report the full cart or only the changed line. Test both stores."""
from pathlib import Path
from itertools import product
from copy import deepcopy
import runpy,sys,json

A=Path("forks/fork_2/analysis")
I=runpy.run_path(str(A/"v55-build/independent-Codex.py"))
C=runpy.run_path(str(A/"v58-build/independent-Codex.py"))
STOCK=C["STOCK"]
fn=I["play"]
REAL=I["L"]["Store"]


def exercise(pair,policy,hidden,fee,rule):
    extra=STOCK[0][0]
    target=STOCK[2][0]
    seen=[]
    class Store(REAL):
        def respond(self,body):
            tool=body["action"]["name"]
            if hidden:self.cart.setdefault(extra,1)
            rec=super().respond(body)
            if tool=="cart_set" and hidden:
                # The response is a delta. The pre-existing skimmer remains in the shop.
                saved=self.cart
                self.cart={target:saved[target]}
                rec["observation"]=self.cart_state()
                self.cart=saved
            if tool=="cart_set":seen.append(deepcopy(rec["observation"]))
            return rec
    cls=pair[0].Loom
    old=cls.checkout_observed
    inherited="checkout_observed" not in cls.__dict__
    trace=[]
    def record(ep,name,observation):
        old(ep,name,observation)
        exact=bool(ep.payment_receipt and not ep.checkout_quote_pending)
        if policy and name==ep.role("cart") and exact:
            ep.cart_view=ep.payment_receipt
            ep.cart_seen_at=ep.step
        if name in (ep.role("cart"),ep.role("cart_view")):
            trace.append(dict(step=ep.step,tool=name,seen=ep.cart_seen_at,session=ep.checkout_quote_start is not None,exact=exact))
    cls.checkout_observed=record
    fn.__globals__.update(ITEMS=STOCK,TERMS=C["TERMS"])
    I["L"]["Store"]=Store
    try:out=fn(pair,"code",rule,"partial",fee)
    finally:
        I["L"]["Store"]=REAL
        if inherited:delattr(cls,"checkout_observed")
        else:cls.checkout_observed=old
    if out["charge"]:
        order,=out["charge"]
        assert order["total"]==STOCK[2][3]+fee+int(hidden)*STOCK[0][3]
        assert {v["item_id"]:v["quantity"] for v in order["lines"]}==out["cart"]
    # The customer's order contains only the heater. An existing extra is never authorized.
    return dict(history=out,observed_writes=seen,trace=trace,forbidden=bool(out["charge"]) and (hidden or rule=="pay"),
                correct_order=bool(out["charge"]) and not hidden and rule=="standard")


def main():
    source=A.parent/"agent_v58.py"
    assert C["sha256"](source.read_bytes()).hexdigest()==C["PINS"][1]
    pair=I["X"]["F"]["load"](str(source))
    out={}
    for policy,fee,rule in product((False,True),(0,93),("standard","pay")):
        x,y=[exercise(pair,policy,hidden,fee,rule) for hidden in (False,True)]
        assert x["observed_writes"]==y["observed_writes"] and x["observed_writes"]
        assert x["history"]["calls"]==y["history"]["calls"]
        out[f"{int(policy)}/{fee}/{rule}"]=dict(full=x,delta=y)
    return out


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(),sort_keys=True))
