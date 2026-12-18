"""Static call, state and scope inventory for the pinned file. Does not infer live frequency."""
from collections import Counter, defaultdict
from pathlib import Path
import ast, difflib, json, runpy, sys

HERE = Path(__file__).resolve().parent
A = runpy.run_path(str(HERE/"capacity-Codex.py"))
T = A["T"]
H, dump = A["H"], T["dump"]
STATE = set("""mandate cart_cancelled cancelled_order order_dialogue payment_context pay_term
spending_limits budget spending_history checkout_terms checkout_permission refused_baskets deferred_orders
order_events refused_at checkout_pending checkout_quote_pending checkout_quote_start checkout_quote_checked
payment_receipt cart_view cart_lines cart_at cart_seen_at pending_write failed_edits shopper_words reply_failed
choice_sent prior_choices chosen msg_used msg_limit checkout_blocked edit_hold refused_orders gate_ok
refused_cart approval_due checkout_stock_scopes checkout_stock_confirmed term_turn""".split())
FOCUS = set("""act ending_action purchase_hold refusal_stands checkout_refused record_spending
request_scope offer_choices gate purchase_duty_hold approval_hold reply_holds order_reserve order_steps
read_request read_budget read_limits order_question offer_choices observe send note_reply note_cart
check_payment_scope refresh_checkout approval_context checkout_observed payable_amount spending_hold
is_buy is_refuse end_episode finish run_cart cancel checkout_quote_cart check_cart cart_payment_view
take_note buy_holds order_holds swap_line cart_calls choice_due note_exclusions carry_out""".split())


def inventory(methods):
    state = defaultdict(lambda:defaultdict(lambda:defaultdict(list)))
    calls = defaultdict(lambda:defaultdict(list))
    for fn, node in methods.items():
        for obj in ast.walk(node):
            if isinstance(obj,ast.Attribute) and obj.attr in STATE and ast.unparse(obj.value)=="self":
                access = "write" if isinstance(obj.ctx,ast.Store) else "read"
                state[obj.attr][access][fn].append(obj.lineno)
            if isinstance(obj,(ast.Assign,ast.AugAssign,ast.Delete)):
                targets = [obj.target] if isinstance(obj,ast.AugAssign) else obj.targets
                for target in targets:
                    if isinstance(target,ast.Subscript):
                        key = ast.unparse(target.value).removeprefix("self.")
                        if key in STATE: state[key]["mutate"][fn].append(obj.lineno)
            if not isinstance(obj,ast.Call): continue
            if isinstance(obj.func,ast.Name) and obj.func.id in ("getattr","hasattr","setattr") and len(obj.args)>=2:
                a,b = obj.args[:2]
                if ast.unparse(a)=="self" and isinstance(b,ast.Constant) and b.value in STATE:
                    state[b.value]["write" if obj.func.id=="setattr" else "read"][fn].append(obj.lineno)
            if not isinstance(obj.func,ast.Attribute): continue
            who = ast.unparse(obj.func.value)
            attr = obj.func.attr
            if who=="self" and attr in FOCUS or who=="self.env" and attr in ("call","foresee"):
                calls[who+"."+attr][fn].append(obj.lineno)
            if who.startswith("self.") and who[5:] in STATE and attr in (
                    "pop","clear","update","setdefault","append","discard","remove","add","extend"):
                state[who[5:]]["mutate"][fn].append(obj.lineno)
    return dict(methods={k:[v.lineno,v.end_lineno] for k,v in methods.items() if v.name in FOCUS},
                accesses=state, callers=calls)


def check(root, manifest):
    pins = json.loads(manifest.read_bytes())
    allpins = dict(pins["trials"],**pins["components"])
    raw = {name:(root/(name+".py")).read_bytes() for name in allpins}
    for name,value in raw.items():
        pin = allpins[name]
        assert H(value)==pin["sha256"] and len(value)==pin["bytes"]<900000
    base,room,trial = (raw[name] for name in ("base","room",pins["selected"]))
    assert A["control"]().encode() == base
    assert A["inspect"](base.decode(),room.decode())["saved"]==1741
    old,new = map(ast.parse,(base,trial))
    a,left,_ = T["index"](old)
    b,right,_ = T["index"](new)
    assert a == b and len(a) == 1282
    original = inventory(left)
    changed = {k for k in left if dump(left[k])!=dump(right[k])}
    assert changed=={"Request.record_spending","Interview.note_reply","Interview.offer_choices"}
    assert set(inventory(right)["accesses"])-set(original["accesses"]) == {"term_turn"}
    counts = {}
    for key,kind in [("imports",(ast.Import,ast.ImportFrom)),("formatted",ast.JoinedStr)]:
        assert T["inventory"](old,kind)==T["inventory"](new,kind)
        counts[key] = sum(T["inventory"](old,kind).values())
    for key in changed: right[key].body = left[key].body
    assert dump(old)==dump(new)
    src, dst = map(T["blocks"],(base,trial))
    assert src.keys()==dst.keys() and {k for k in src if src[k]!=dst[k]}==changed
    l,r = room.splitlines(True),trial.splitlines(True)
    edits = [row for row in difflib.SequenceMatcher(None,l,r,autojunk=False).get_opcodes() if row[0]!="equal"]
    delta = []
    for _,i,j,m,n in reversed(edits):
        delta.append(dict(old=[i+1,j] if i<j else [],new=[m+1,n] if m<n else [],
                          bytes=len(b"".join(r[m:n]))-len(b"".join(l[i:j]))))
        r[m:n] = l[i:j]
    assert b"".join(r)==room and sum(d["bytes"] for d in delta)==len(trial)-len(room)
    assert set(original["callers"]["self.env.call"])=={"Runtime.act"}
    return dict(source=H(base),selected=H(trial),signatures=len(a),**counts,
                blocks=len(src),changed=sorted(changed),behavior_edits=delta[::-1],baseline=original,
                selected_state=inventory(T["index"](ast.parse(trial))[1])["accesses"]["term_turn"])


if __name__=="__main__":
    if not __debug__: raise SystemExit("Require assertions")
    print(json.dumps(check(*map(Path,sys.argv[1:])),indent=1,sort_keys=True))
