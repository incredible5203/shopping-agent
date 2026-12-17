"""Disposable, post-review replacement probes. Operate on text only."""
from hashlib import sha256
from pathlib import Path
import json

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
PIN="ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647"
ANCHOR="""                if changes:
                    plan = {changes[i][1] if i in changes else i: q for i, q in picks.items()}
"""
GATE="""                if (not changes and len(self.items)==len(picks)==1 and self.items[0].qty==1
                        and ('stock',1) in self.order_events and self.item_pick(1) in ('any','cheapest')
                        and self.left()>=3 and not (self.pending_write or self.process or self.chosen
                            or self.mandate or self.cancelled_order or self.pay_term or self.checkout_quote_pending)
                        and any(f['source']=='listing_attributes' and f['state']=='confirmed' for f in options.values())):
                    prior = next(iter(picks))
                    for other in self.proven_candidates(1)[:5]:
                        if (other!=prior and self.price_of(other)<=self.price_of(prior) and self.review_listing(other,1,1)
                                and not self.review_facts({other:1},{other:1},False)):
                            changes[prior] = 0,other
                            break
"""


def trial(text):
    assert text.count(ANCHOR)==1
    return text.replace(ANCHOR,GATE+ANCHOR)


def unsafe(text):
    old="if known and any(_near_words(v) != _near_words(known[0][1]) for _, v in known):"
    assert text.count(old)==1
    return text.replace(old, old.replace("if known", "if state!='refuted' and known"))


def source():
    raw=(FORK/"agent_v30.py").read_bytes()
    assert raw==(FORK/"agent.py").read_bytes()==(FORK/"dist/agent.py").read_bytes()
    assert sha256(raw).hexdigest()==PIN and len(raw)==896335
    return raw.decode()


if __name__=="__main__":
    src=source()
    print(json.dumps({k:dict(bytes=len(s.encode()),sha256=sha256(s.encode()).hexdigest())
                      for k,s in dict(base=src,trial=trial(src),unsafe=unsafe(src)).items()},indent=1))
