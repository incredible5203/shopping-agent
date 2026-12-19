"""Local-only checkout boundary. The original implementation decides every attempt."""
import copy
import hashlib
import json
from pathlib import Path
import runpy
import sys
import types
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
F = HERE.parents[1]
field = runpy.run_path(str(HERE / "field-Codex.py"))
probe = runpy.run_path(str(field["Z"] / "train_probe.py"))
TRIALS = json.loads((HERE.parent / "v51-plan/sources-Codex.json").read_bytes())["trials"]
ARMS = ("v48", "u50", "room", "a", "b", "ab")
FIELDS = {"subtotal": ("subtotal_total",), "due": ("cart_amount_due",)}
FIELDS["both"] = FIELDS["subtotal"] + FIELDS["due"]
TOOLS = {"bagList": ("catalog_pid", "unit_price", "qty_total", "selection_items", "cart_amount_due"),
         "addItem": ("ref", "list_price", "line_count", "selection_items", "subtotal_total"),
         "stash_selection": ("product_id_code", "price", "qty_total", "current_selection", "subtotal_total")}


def load(work, arm):
    assert __debug__ and arm in ARMS
    path = F / "agent_v48.py" if arm == "v48" else Path(work) / "arms" / (arm + ".py")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest == (probe["DIGESTS"][48] if arm == "v48" else TRIALS[arm]["sha256"])
    assert hashlib.sha256((F / "agent_v50.py").read_bytes()).hexdigest() == TRIALS["u50"]["sha256"]
    stub = types.ModuleType("src.agent.proxy_client")
    stub.ProxyClient = probe["LocalProxy"]
    with patch.dict(sys.modules, {"src.agent.proxy_client": stub}):
        return runpy.run_path(str(path))


def agent(m, steps=1):
    view = dict(query="", tools=[], max_steps=steps)
    ep = m["Loom"](dict(environment=dict(binding={}, policy_view=view)))
    ep.roles = dict(cart="addItem", cart_view="bagList", buy="concludeOrder", refuse="concludeOrder")
    ep.brief = dict(buy_args={"wayChoice": "commit"}, refuse_args={"wayChoice": "pass"})
    ep.env.call = probe["intercepted"]
    assert ep.ending_action("concludeOrder", {"wayChoice": "pass"}) == "decline"
    return ep


def attempt(ep):
    try:
        ep.act("concludeOrder", {"wayChoice": "commit"})
    except probe["WouldSend"]:
        return "dispatch"
    assert ep.checkout_blocked and "failed (" not in ep.checkout_blocked, ep.checkout_blocked
    return ep.checkout_blocked


def observe(m, tool, args, original, received, pending=False, steps=1):
    key, price, count, listing, total = TOOLS[tool]
    ep = agent(m, steps)
    ep.id_key, ep.price_key = key, price
    ep.rows = {x[key]: copy.deepcopy(x) for x in original[listing]}
    lines = {k: v[count] for k, v in ep.rows.items() if v[count] > 0}
    assert len(original[listing]) == len(ep.rows)
    assert sum(x[count] * x[price] for x in original[listing]) == original[total]
    body = copy.deepcopy(received)
    if tool == "bagList":
        ep.cart_at, ep.cart_lines = 0, dict(lines)
        if pending:
            ep.checkout_quote_start = ep.cart_at, dict(lines)
            ep.checkout_quote_pending = True
        ep.checkout_observed(tool, body)
        # Match carry_out's assignment after act on a successful cart read.
        if ep.checkout_quote_start is None and not m["_cart_refused"](body):
            ep.cart_view, ep.cart_seen_at = body, ep.step
    else:
        ep.roles["cart"] = tool
        ep.roles.pop("cart_view")
        if tool == "stash_selection":
            # The original schema is unavailable. Isolate absolute quantity
            # updates given all other lines and a known edited product.
            ep.schemas[tool] = {"properties": {"volume": {"type": "integer", "minimum": 0}}}
            ep.cart_lines = dict(lines)
            ep.rows.setdefault(args["chosen_id"], {key: args["chosen_id"]})
            ep.cart_lines.pop(args["chosen_id"], None)
        assert ep.note_cart(tool, copy.deepcopy(args), body)
    assert ep.cart_lines == lines, (tool, args, ep.cart_lines, lines)
    return ep


def variant(m, mode):
    # Function globals belong to run_path's original module, not its returned copy.
    g = m["Loom"].receipt_cost.__globals__
    return patch.dict(g, PAYABLE_TOTAL_FIELDS=m["PAYABLE_TOTAL_FIELDS"] + FIELDS.get(mode, ()))


def sample(tool, price=53, qty=2):
    key, p, q, listing, total = TOOLS[tool]
    row = {key: "p-296137842013", p: price, q: qty}
    body = {listing: [row], total: price * qty}
    args = {"addItem": {"fullPicks": [{"whichProduct": row[key], "lineQty": qty}]},
            "bagList": {}, "stash_selection": {"chosen_id": row[key], "volume": qty}}[tool]
    return args, body
