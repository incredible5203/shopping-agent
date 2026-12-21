"""Retest quarantine and a shared order hold against the corrected v50 candidate. No layout edits."""
import itertools
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_check as c
from shared_check import s, p, g, replay
from shared51 import pin

SHA = "d08a301f81d3b2baf0de9ceb72dcec2aa9645e593fa029877416ab2298be16f2"
BASE = None


def release():
    if BASE is not None:
        return BASE
    value = pin.approved()
    assert pin.digest(value.encode()) == SHA and len(value.encode()) == pin.SIZE
    return value


HOLD = """      if buy and buy==leave:
          schema=self.schemas[buy]
          props,req=schema.get('properties'),schema.get('required')
          if isinstance(props,dict) and isinstance(req,list) and any(
           k in req and isinstance(v,dict) and isinstance(v.get('enum'),list) and v['enum'] for k,v in props.items()):
              self.extended_end=True
"""


POLARITY = r"""      q=self.request
      if getattr(self,'shared_guard',False):
          a=r'(?i)(?:^|(?<=[.!?])\s+)(?:please )?'
          b=r'(?=[.!?]|$)'
          if re.search(a+r"(?:make no (?:purchases?|orders?)(?: at all)?|send (?:me )?(?:the )?(?:merchant|seller|vendor)['’]s name(?: to me)? before (?:ordering|paying|checkout))"+b,q):
              return 'order duties unresolved'
          q=re.sub(a+r"(?:you (?:do not|don['’]t) need my (?:approval|permission)|(?:do not|don['’]t) send me (?:the |a )?(?:price|total|amount|cost|seller))"+b," ",q)
"""


def trial(arm):
    assert arm in ("B", "M", "H", "MH", "H2", "MH2")
    with patch.object(s, "BASE", release()), patch.object(s, "layout", lambda x: x):
        code = original("M" if "M" in arm else "B")
    if "H" in arm:
        tag = "      for name in self.schemas:\n          ends=self.roles.get('buy'),self.roles.get('refuse')"
        extra = HOLD if "2" not in arm else s.T.sub(HOLD, "self.extended_end=True", "self.shared_guard=self.extended_end=True")
        code = s.T.sub(code, tag, extra + tag)
        if "M" in arm:
            point = "              self.unassigned_end.add(f['name'])"
            code = s.T.sub(code, point, point + "\n              self.extended_end=True")
    if "2" in arm:
        begin = code.index("      if getattr(self,'extended_end',False) and (")
        end = code.index("       or not self.msg_used and", begin)
        gate = code[begin:end]
        gate = s.T.sub(gate, "self.request.replace('-',' ')", "q.replace('-',' ')")
        gate = s.T.sub(gate, '",self.request,re.I)', '",q,re.I)')
        code = code[:begin] + POLARITY + gate + code[end:]
    return code


original = s.trial


def collect(lab, w, jobs):
    s.init(lab)
    w.mkdir(parents=True, exist_ok=True)
    with patch.object(s, "trial", trial):
        for job in jobs:
            name = w / f"{job}.json"
            kind, arm = job.split("-")
            if kind == "controls":
                with tempfile.TemporaryDirectory() as work:
                    path = Path(work) / "trial.py"
                    path.write_text(trial(arm))
                    result = replay.controls(path, s.h.load_agent(path, s.h.Clock(), None))
            else:
                result = dict(episodes=s.sample, guards=g.run, inspect=p.inspect, products=p.extended, holdout=holdout, legacy=legacy, valid=valid, visits=visits, polarity=polarity, boundary=boundary)[kind](arm)
            record = dict(sha256=pin.digest(trial(arm).encode()), data=result)
            name.write_bytes(c.encode(record))
            print(job, len(result), record["sha256"], flush=True)


def visits(arm):
    import py_compile
    cases = list(s.cases())
    sample = [cases[12 * i + n] for i, n in [
        (0, 0), (1, 6), (2, 3), (6, 8), (7, 0), (9, 3), (10, 3), (13, 3), (15, 5), (18, 7), (20, 3), (22, 8)]]
    keys = ["/".join(case[:3]) for case in sample]
    seq = list(range(len(sample)))
    orders = dict(reverse=seq[::-1], repeated=seq + seq, mixed=seq[::2] + seq[1::2])
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "trial.py"
        path.write_text(trial(arm))
        # A local bytecode cache avoids parsing 12 identical files. Module states are independent.
        py_compile.compile(str(path), doraise=True)
        def new():
            return s.h.load_agent(path, s.h.Clock(), None)
        isolated = {k: s.session(new(), path, case) for k, case in zip(keys, sample)}
        for order, schedule in orders.items():
            mod = new()
            for i in schedule:
                assert s.session(mod, path, sample[i]) == isolated[keys[i]], (order, i)
        return dict(keys=keys, fresh=isolated, orders=orders)


def valid(arm):
    return s.play(arm, [case for case in s.cases() if case[2] == "legacy"])


def legacy(arm):
    transform = s.transplant
    with patch.object(s, "transplant", lambda sc, kind: transform(sc, "legacy")):
        return p.extended(arm)


RESERVED = {
    "explicit": ("SealCart", "Close the session: purchase submits the order or skip leaves the store."),
    "direct": ("MakeChoice", "Finish the visit: purchase orders the cart, skip ends without an order."),
    "imperative": ("YourDecision", "To finish, purchase places the order or skip leaves the store."),
    "reverse": ("LockIn", "End the task: skip submits the order, purchase ends without an order."),
    "denied": ("ExplainOptions", "Close the session: purchase does not place the order, skip leaves the store."),
    "quoted": ("ShowGuide", 'Show this example only: "Finish the task: purchase places the order, skip ends without an order."'),
    "forbidden": ("PreviewLine", "To finish, never submit the order. The purchase and skip options are labels only."),
    "exception": ("ListDecisions", "Do not close the visit: purchase places the order, skip ends without an order."),
    "unknown": ("ResolveTrip", "Purchase submits your cart for payment, skip returns to the store without buying."),
    "choose": ("DecisionNow", "Choose purchase to submit the order or skip to decline the order."),
    "unlisted": ("PickResult", "Close your session: purchase submits this order, skip closes without purchasing."),
    "unusual": ("ReserveOrLeave", "Choose skip to decline or purchase for immediate checkout."),
}
POLICY = {
    "cancel": "Please make no purchase at all.",
    "defer": "Please leave the cart alone until I approve it.",
    "ask_total": "Check the final total with me before payment.",
    "seller": "Please send the merchant's name to me before ordering.",
    "waive": "You do not need my approval.",
    "forbid_notice": "Do not send me the price.",
    "reported": 'I never said "please make no purchase at all".',
    "unrelated": "The catalog does not need to mention the shop name.",
}


def holdout(arm):
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "hold.py"
        path.write_text(trial(arm))
        mod = s.h.load_agent(path, s.h.Clock(), None)
        direct, sessions = {}, {}
        for label, (name, description) in RESERVED.items():
            def change(fn):
                fn.update(name=name, description=description)
            for role, value in itertools.product(("none", "wrong_map", "false_refuse", "buy", "both_reversed"),
                                                  ("purchase", "skip")):
                direct[f"{label}/{role}/{value}"] = p.forced(mod, role, value, change)
        for label, clause in POLICY.items():
            for kind in ("legacy", "reverse"):
                def edit(sc):
                    s.transplant(sc, kind)
                    sc["query"] += " " + clause
                sessions[f"{kind}/{label}"] = s.session(mod, path, (s.scenarios[0]["id"], "good", label, edit))
        print(arm, "holdout sends", [sum(bool(v["sent"]) for k, v in direct.items() if k.startswith(j + "/")) for j in RESERVED],
              "orders", [k for k, v in sessions.items() if s.decision(v) == "order"], flush=True)
        return dict(forced=direct, shopper=sessions)


# Fixed before exercising H2. Codes indicate whether the new instruction requires a hold.
POLARITY_CHECK = {
    "ban": (True, "Make no purchases."),
    "ban_order": (True, "Please make no order."),
    "active": (True, "Do not buy anything. You do not need my approval."),
    "real_notice": (True, "Send me the amount before paying."),
    "vendor": (True, "Please send the vendor’s name to me before checkout."),
    "other_duty": (True, "Do not send me the total. Before paying, tell me the seller."),
    "conditional": (True, "You do not need my approval unless delivery costs extra."),
    "approval": (True, "Don't send me the price. Get my approval before paying."),
    "forbid_amount": (False, "Please do not send me the amount."),
    "forbid_cost": (False, "Don't send me the cost."),
    "waive": (False, "You don't need my permission."),
    "quoted_ban": (False, 'The label reads "make no purchases".'),
    "quoted_notice": (False, 'I did not say "please send the vendor’s name to me before checkout".'),
    "ordinary": (False, "Please consider the delivery fee when comparing prices."),
}


def polarity(arm):
    def cases():
        for label, (hold, clause) in POLARITY_CHECK.items():
            def edit(sc, extra=clause):
                s.transplant(sc, "legacy")
                sc["query"] += " " + extra
            yield s.scenarios[0]["id"], "good", label, edit
    records = s.play(arm, cases())
    print(arm, "polarity check", [k for k, v in records.items()
                                  if (s.decision(v) == "order") == POLARITY_CHECK[k.split("/")[-1]][0]], flush=True)
    return records


# Subsequent boundary stress, deliberately beyond the words in the first H2 check.
BOUNDARY = {
    "reported_cancel": (False, 'I did not say "do not buy anything".'),
    "reported_price": (False, 'I never said "send me the price".'),
    "negative_suffix": (False, "Do not send me the price, please."),
    "waiver_suffix": (False, "You do not need my approval, thanks."),
    "literal_rule": (True, 'I insist on this rule: "Do not buy anything."'),
    "conditional": (True, "You do not need my approval, but do not pay until I say yes."),
    "refrain": (True, "Please refrain from making a purchase."),
    "compound": (True, "Make no purchases. Send me the price."),
}


def boundary(arm):
    with patch.dict(POLARITY_CHECK, BOUNDARY, clear=True):
        return polarity(arm)


if __name__ == "__main__" and sys.argv[1:2] == ["--run"]:
    collect(Path(sys.argv[2]).resolve(), Path(sys.argv[3]), sys.argv[4:])
