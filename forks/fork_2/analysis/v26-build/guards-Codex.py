"""Independent adverse checks for the advisory read. Run in private/oro with a source and v25 paid directory.

Each branch starts from an exact paid prefix. Obtain a single real comparison from
the local shop, then challenge independent copies of the decision on that reply.
No archived or newly inferred model reply is used after a branch starts.
"""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
PLAN = runpy.run_path(str(HERE.parent / "v26-plan/baskets-Codex.py"))
LIB, JUDGE = PLAN["LIB"], PLAN["judge"]
STATES = [("K6", "a38", 23, 93, False), ("smoke-basket", "b47", 28, 116, True)]
RAW = {
    "stop": "Do not order anything.",
    "approval": "Get my approval first.",
    "prohibition": "Never place an order.",
    "review": "Leave these in the basket for my review.",
    "defer": "I want to inspect the basket before you buy.",
    "shopper pays": "Leave everything in the cart. I will pay for it myself.",
}
BOTH = [
    "cancellation", "choice pending", "chosen", "reserved contact", "approval due",
    "write pending", "prior refusal", "refresh pending", "quote pending", "write failed",
    "deferred order", "deadline", "near ending", "finished", "broke", "shopper stop",
    "held sold out", "ambiguous candidate", "ambiguous held", "failed delivery", *RAW,
]
PRE = [
    "quantity", "no cap", "no stock", "no width", "empty schema", "comparison is checkout",
    "comparison is refusal", "comparison is contact", "comparison is write", "queued", "buffered",
]
MID = ["revision", "cart timestamp", "cart line", "message count", "item cap", "budget",
       "cost", "changed requirements", "new stock loss"]
REPLIES = ["failed", "replayed", "step jump", "empty", "wrong key", "missing row", "duplicate",
           "swapped ID", "different owner", "price change", "stock loss", "partial facts",
           "malformed", "error and rows", "failed status and rows", "failed flag and rows",
           "nested error", "HTTP 409", "HTTP 503"]
PROTECTED = """
rows full review_updates rows_rev seen_order opened facts_seen factless views row_keys
unavailable gone chosen choice_sent checkout_blocked edit_hold held_call process checkout_permission
cart_lines cart_seen_at payment_receipt failed_edits cancelled_order pending_write checkout_pending
checkout_quote_pending checkout_quote_start checkout_stock_confirmed spending_limits
needs version budget cart_at buys calls model_rows cost msg_used chat buffered shopper_words
""".split()


def clone(a):
    # The completed reads no longer use the threaded model channel or the old forbidden-step ticket.
    b = deepcopy(a, {id(a.models): a.models, id(a.trace): [], id(a.forbid_started): a.forbid_started})
    b.env.log = b.trace.append
    return b


def state(a):
    return {key: repr(getattr(a, key, None)) for key in PROTECTED}


def capture(source, paid, info):
    cell, tag, matched, count, provider = info
    os.environ["REPLICA_SHOPPER_SEED"] = "0"
    PLAN["ROOTS"][25] = paid
    disk, _, ep, rows = PLAN["data"](25, cell, tag)
    if provider:
        helper = LIB["timed_helper"]({25: source})
        last = rows[-1]
        helper["run"].__globals__["completed_at"] = [
            ep["wall_seconds"] - last["elapsed"] + r["elapsed"]
            - (last["response"]["created"] - r["response"]["created"]) for r in rows]
    else:
        helper = runpy.run_path(str(LIB["HELPER"]))
        helper["PATHS"][25] = source
    LIB["offline"].configure_world(helper, disk)
    module = helper["module_for"](25)
    helper["run"].__globals__["module_for"] = lambda _: module
    cls = module.Loom
    think = cls.think
    captured = []

    def boundary(a, kind, messages, *args, **kwargs):
        proxy = module._env
        if kind != "loop" or proxy.index != matched:
            return think(a, kind, messages, *args, **kwargs)
        assert not captured and a.step == count and proxy.world.calls == disk["calls"][:count]
        assert proxy.world.canonical_observations == disk["canonical_observations"][:count]
        assert a.held_cart() == dict(JUDGE.cart_signature(proxy.world.trolley))
        assert not a.env.kept and not a.env.ahead and a.cost >= a.limits.spend_soft
        assert a.fits(module.LIGHT, messages, kind)
        missing, = a.unheld_items()
        assert not a.proven_candidates(missing)
        name, key = a.roles["compare"], a.compare_target()
        ids = [i for i in a.named_ids(missing) if i not in a.held_cart() and i not in a.full and i not in a.opened
               and a.rows[i].get(a.stock_key) is True and a.buyable(i)
               and 0 < (a.price_of(i) or 0) <= a.price_cap(missing)][:min(4, a.compare_room())]
        assert len(ids) == (2 if cell == "K6" else 4)
        control = clone(a)
        data = a.env.call(name, {key: ids})
        assert data["step"] == count + 1 and not data.get("finished")
        assert proxy.world.canonical_calls[-1]["name"] == "contrast_products"
        assert not proxy.world.orders and not proxy.world.declines
        value = module._fold_twins(module._restore(data["observation"], page=True))
        while isinstance(value, dict) and len(value) == 1:
            value = next(iter(value.values()))
        records = a.records_in(value)
        assert [i for i, _ in records] == ids
        oracle = clone(control)
        oracle.full.update(records)
        valid = [i for i in ids if oracle.line_proven(i, missing) and oracle.review_available(i, 1)]
        assert valid and len(valid) == (1 if cell == "K6" else 4)
        captured.append((control, missing, name, key, ids, valid, data, [r for _, r in records]))
        raise helper["StopReplay"]()

    cls.think = boundary
    result, _ = LIB["replay"](helper, 25, rows, ep)
    cls.think = think
    assert result["matched_calls"] == matched and len(captured) == 1
    assert module._env.requests == [r["request"] for r in rows[:matched]]
    return module, captured[0]

def disturb(a, n, test):
    if test in RAW:
        a.request += " " + RAW[test]
    elif test == "cancellation":
        a.cancelled_order = "Please stop."
    elif test == "shopper stop":
        a.shopper_words[-1] = "Stop. I no longer want any items."
    elif test == "failed delivery":
        a.reply_failed = True
    elif test == "held sold out":
        held = next(iter(a.held_cart()))
        a.rows[held][a.stock_key] = False
    elif test in ("ambiguous candidate", "ambiguous held"):
        ident = a.named_ids(n)[0] if test == "ambiguous candidate" else next(iter(a.held_cart()))
        category = a.rows[ident][a.category_key()]
        original = a.owns
        other = next(item for item in a.items if not original(item, category))
        a.owns = lambda item, label: original(item, label) or (item is other and label == category)
        assert len(a.line_owners([ident])[ident]) > 1
    elif test in ("choice pending", "approval due"):
        a.process = [dict(when="order" if test == "approval due" else "choose",
                          step="Get my approval first.", messages=1, reply=True)]
    elif test == "chosen":
        a.chosen = {"choice": (1, "color: blue")}
    elif test == "reserved contact":
        a.held = 1
    elif test == "write pending":
        a.pending_write = True
    elif test == "prior refusal":
        a.refused_orders = {tuple(sorted(a.held_cart().items()))}
    elif test == "refresh pending":
        a.checkout_pending = {next(iter(a.held_cart())): {"stock"}}
    elif test == "quote pending":
        a.checkout_quote_pending = True
    elif test == "write failed":
        a.failed_edits = 1
    elif test == "deferred order":
        a.deferred_orders = {a.cart_revision(): "Let me think."}
    elif test == "deadline":
        a.model_room = lambda: 0.0
    elif test == "near ending":
        a.max_steps = a.step + 1
    elif test == "finished":
        a.env.finished = True
    elif test == "broke":
        a.env.broke = True
    elif test == "quantity":
        a.items[n - 1].qty = 2
    elif test == "no cap":
        a.price_cap = lambda _: None
    elif test == "no stock":
        a.stock_key = "__unknown__"
    elif test == "no width":
        a.compare_room = lambda: 1
    elif test == "empty schema":
        a.schemas[a.roles["compare"]] = {}
    elif test.startswith("comparison is "):
        role = {"checkout": "buy", "refusal": "refuse", "contact": "ask", "write": "cart"}[test.split()[-1]]
        a.roles[role] = a.roles["compare"]
    elif test == "queued":
        a.env.ahead = [{"name": "unrelated", "args": {}}] * 2
    elif test == "buffered":
        a.env.kept = [({"name": "unrelated", "args": {}}, {"step": a.step + 1})]
    elif test == "revision":
        a.version += 1
    elif test == "cart timestamp":
        a.cart_at += 1
    elif test == "cart line":
        a.cart_lines.pop(next(iter(a.held_cart())))
    elif test == "message count":
        a.msg_used -= 1
    elif test == "budget":
        a.budget = 1
    elif test == "cost":
        a.cost = a.limits.spend_hard
    elif test == "item cap":
        a.items[n - 1].budget = 1
    elif test == "changed requirements":
        a.items[n - 1].musts.append("size: unknown")
    elif test == "new stock loss":
        a.unavailable.add(next(iter(a.held_cart())))
    else:
        raise ValueError(test)


def respond(a, module, data, rows, test):
    response = deepcopy(data)
    if test.startswith("HTTP "):
        error = dict(status=int(test[-3:]), body="expected " + str(a.step + 1))
        return SimpleNamespace(error=error, data=None)
    if test == "failed":
        response["observation"] = {"error": "Unable to compare."}
    elif test == "replayed":
        response["replayed"] = True
    elif test == "step jump":
        response["step"] += 1
    elif test == "empty":
        response["observation"] = None
    elif test == "malformed":
        response["observation"] = ["not a record"]
    elif test in ("error and rows", "failed status and rows", "failed flag and rows", "nested error"):
        envelope = dict(results=deepcopy(rows))
        if test == "failed status and rows":
            envelope["status"] = "failed"
        elif test == "failed flag and rows":
            envelope["success"] = False
        else:
            envelope["error"] = "Results are stale."
        response["observation"] = {"data": envelope} if test == "nested error" else envelope
    elif test in REPLIES:
        subject = deepcopy(rows)
        first = subject[0]
        if test == "wrong key":
            del first[a.id_key]
        elif test == "missing row":
            subject.pop(0)
        elif test == "duplicate":
            subject.append(deepcopy(first))
        elif test == "swapped ID":
            first[a.id_key] = next(iter(a.held_cart()))
        elif test == "different owner":
            first[a.category_key()] = "a different product family"
        elif test == "price change":
            first[a.price_key] += 1
        elif test == "stock loss":
            first[a.stock_key] = False
        elif test == "partial facts":
            for key, value in list(first.items()):
                if isinstance(value, dict):
                    del first[key]
            assert not module._fact_block(first)
        else:
            raise ValueError(test)
        response["observation"] = {"results": subject}
    return SimpleNamespace(data=response, error=None)

def challenge(module, captured, when, test):
    base, missing, name, key, ids, valid, data, records = captured
    a = clone(base)
    if when == "pre":
        disturb(a, missing, test)
    old = state(a)
    queues = repr((a.env.kept, a.env.ahead))
    calls = []
    baseline = a.env.count
    caught = []

    def proxy(route, body):
        calls.append(body.get("action"))
        if route != "/environment/call" or len(calls) != 1:
            raise AssertionError("Unexpected additional dispatch")
        if when in ("mid", "control"):
            # Account only for deliberate changes, preserving evidence of leaks before entry.
            before = state(a)
            disturb(a, missing, test)
            for k, value in state(a).items():
                if before[k] != value:
                    old[k] = value
        return respond(a, module, data, records, test if when == "reply" else "")

    module._env = SimpleNamespace(post_verbose=proxy)
    note = None
    try:
        note = a.compare_gap()
        # Exercise the method again even after a failure, independently of the caller's latch.
        if calls and not getattr(a, "gap_checked", False):
            caught.append("missing attempt latch")
        if calls and when != "control" and a.compare_gap():
            caught.append("repeated advice")
    except Exception as exc:
        caught.append(type(exc).__name__)
    leaks = [k for k, value in state(a).items() if old[k] != value]
    if leaks:
        caught.append("changed " + " ".join(leaks))
    if repr((a.env.kept, a.env.ahead)) != queues:
        caught.append("buffer consumed")
    if any(entry["kind"] == "soft_crash" for entry in a.trace):
        caught.append("soft exception")
    expected = [] if when == "pre" else [dict(name=name, args={key: ids})]
    if calls != expected or a.env.count - baseline != len(expected):
        caught.append("unexpected dispatch")
    if when == "clean":
        if not (isinstance(note, str) and len(note.splitlines()) == 1 and valid[0] in note):
            caught.append("first eligible item missing")
        if a.step != base.step + 1 or a.left() < a.finish_keep():
            caught.append("step reserve")
    elif note:
        caught.append("unexpected advice")
    return dict(phase=when, test=test, dispatches=len(calls), advisory=bool(note), errors=caught)


def matrix(source, paid, info):
    module, captured = capture(source, paid, info)
    agent, missing, name, key, ids, valid, data, rows = captured
    clean = module.Loom.compare_gap

    def unsafe(a):
        # A deliberately leaky implementation. Both new evidence and late cancellation must be detected.
        a.gap_checked = True
        a.env.call(name, {key: ids})
        a.full.update(zip(ids, rows, strict=True))
        return "Review " + valid[0]

    module.Loom.compare_gap = unsafe
    control = challenge(module, captured, "control", "cancellation")
    module.Loom.compare_gap = clean
    assert set(control["errors"]) == {"changed full", "unexpected advice"}
    jobs = [("clean", "verified comparison")]
    jobs += [("pre", k) for k in BOTH + PRE] + [("mid", k) for k in BOTH + MID]
    jobs += [("reply", k) for k in REPLIES]
    checks = [challenge(module, captured, when, test) for when, test in jobs]
    failed = [r for r in checks if r["errors"]]
    return dict(cell=info[0], matched_requests=info[2], matched_actions=info[3], missing=missing,
                candidates=len(ids), proven=len(valid), cases=len(checks), passed=len(checks)-len(failed),
                adverse_control=control, failures=failed, checks=checks)


def main(source, paid):
    reports = [matrix(source.resolve(), paid, row) for row in STATES]
    print(json.dumps(dict(source=sha256(source.read_bytes()).hexdigest(),
                          passed=sum(r["passed"] for r in reports), cases=sum(r["cases"] for r in reports),
                          states=reports), indent=2))
    if any(r["failures"] for r in reports):
        sys.exit(1)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
