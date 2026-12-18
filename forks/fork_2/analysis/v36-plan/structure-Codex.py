"""Trace v35 call sites, shared state and the exact boundary of the disposable changes."""
from hashlib import sha256
from pathlib import Path
import ast
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
S = runpy.run_path(str(HERE.parent/"v34-plan/structure-Codex.py"))
B = runpy.run_path(str(HERE/"baseline-Codex.py"))
T = S["T"]
H = lambda data: sha256(data).hexdigest()
CHANGES = {"Runtime.act", "Request.record_spending", "Ending.purchase_hold",
           "Interview.note_reply", "Interview.offer_choices"}
STATE = """block_turn held_grant renew_at joint_at order_dialogue payment_context term_turn order_events
msg_used msg_limit choice_due chosen prior_choices choice_sent approval_retry excluded_terms checkout_terms
model_rows notes shop_seen held_call done_steps needs heard checkout_pending spent step current_cost
quoted_items checkout_stock_confirmed gate_due prior_calls in_flight edit_hold approval_due""".split()
FOCUS = """read_budget read_limits spending_clauses spending_scope spending_unit order_question
cart_payment_view check_payment_scope checkout_quote_cart reply_holds choice_conflict choice_due
offer_choices is_buy is_refuse ending_action gate_due duty_event send note_reply hear take_heard finish_ask
finish observe loose_lines cart_state confirm_later record_spending approve approval_context basket_sig
tell_total payable_amount convert_money total_agrees line_items line_faults fits assignments_fit
order_steps order_approval_steps order_reserve run_cart cart_basket quantity_action buy_holds
order_holds set_cart verify_checkout market_cost end_episode early_exit fill_at_decline
note_exclusions act run take_note refresh_checkout note_cart absorb set_held can_order carry_plan
refusal_stands approval_hold order_proven checkout_refused held_cart cart_mark finish_order""".split()


def inspect(root, manifest):
    pins = json.loads(manifest.read_bytes())
    raw = {k:(root/(k+".py")).read_bytes() for k in pins["trials"]}
    for k,data in raw.items():
        assert len(data) == pins["trials"][k]["bytes"] < 900000
        assert H(data) == pins["trials"][k]["sha256"]
    assert raw["base"] == B["control"]().encode() and raw["room"] == B["compact"](raw["base"].decode()).encode()
    layout = json.loads((HERE/"baseline-Codex.json").read_bytes())["layout"]
    combined = raw[pins["selected"]]
    old,new = map(ast.parse, (raw["base"],combined))
    sig,left,_ = T["index"](old)
    revised,right,_ = T["index"](new)
    assert sig == revised and len(sig) == 1282
    methods = {k for k in left if S["dump"](left[k]) != S["dump"](right[k])}
    assert methods == CHANGES, methods
    for kind in ((ast.Import, ast.ImportFrom), ast.JoinedStr):
        assert T["inventory"](old,kind) == T["inventory"](new,kind)
    S["STATE"].update(STATE)
    S["FOCUS"].update(FOCUS)
    base = S["inventory"](left)
    trial = S["inventory"](right)
    new_state = set(trial["accesses"]) - set(base["accesses"])
    assert new_state == {"block_turn","held_grant","renew_at"}, new_state
    delta = {}
    for key in sorted(CHANGES):
        def calls(fn):
            return sorted(ast.unparse(n.func) for n in ast.walk(fn) if isinstance(n,ast.Call)
                          and ast.unparse(n.func).startswith("self."))
        a,b = calls(left[key]),calls(right[key])
        delta[key] = dict(before=a,after=b)
        right[key].body = left[key].body
    request, = [node for node in new.body if isinstance(node,ast.ClassDef) and node.name=="Request"]
    marker, = [n for n in request.body if isinstance(n,ast.Assign) and ast.unparse(n)=="held_grant = None"]
    request.body.remove(marker)
    assert S["dump"](old)==S["dump"](new)
    a,b = map(T["blocks"], (raw["base"],combined))
    assert a.keys() == b.keys() and len(a) == layout["blocks"]
    changed = {k for k in a if a[k]!=b[k]}
    assert changed == CHANGES | {"Request"}, changed
    return dict(control=H(raw["base"]), proposed=H(combined), signatures=len(sig), blocks=len(a),
                methods=sorted(methods), class_default=[marker.lineno,ast.unparse(marker)],
                layout={k:layout[k] for k in ("saved","headers")}, calls=delta, v35=base,
                added={k:trial["accesses"][k] for k in sorted(new_state)})


if __name__=="__main__":
    if not __debug__: raise SystemExit("Require assertions")
    print(json.dumps(inspect(*map(Path,sys.argv[1:])), indent=1, sort_keys=True))
