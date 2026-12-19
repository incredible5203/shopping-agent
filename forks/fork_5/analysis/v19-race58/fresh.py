"""Independent terminal contracts. Run run(loom) with an offline source loader.

The reader assignment, descriptions, types and request are synthetic. Each
case stops at first_moves, checks binding of the two endings, and attempts
guarded actions. Success here does not establish an eligible basket. The
observations are deterministic and never call a service.
"""
from copy import deepcopy


class Start(Exception):
    pass


class Sent(Exception):
    pass


def tool(name, text, props=None):
    props = props or {}
    return {"type": "function", "function": {
        "name": name, "description": text,
        "parameters": {"type": "object", "properties": props,
                       "required": list(props), "additionalProperties": False}}}


def cases():
    both, neither, only_leave = [True, True], [False, False], [False, True]

    def separate(label, order, reject, expected=both, names=("buyNow", "declinePurchase")):
        tools = [tool(names[0], order), tool(names[1], reject)]
        return label, tools, names, [{}, {}], [{}, {}], expected

    def shared(label, text, values=("commit", "pass"), expected=both,
               prop_text="", enum=None, key="route", supplied=None, other=None):
        spec = {"type": "string", "enum": list(enum or values)}
        if isinstance(values[0], bool):
            spec = {"type": "boolean"}
        if prop_text:
            spec["description"] = prop_text
        props = {key: spec, **(other or {})}
        name = "settleBasket"
        args = [{key: value} for value in values]
        hints = args if supplied is None else [{key: value} for value in supplied]
        return label, [tool(name, text, props)], (name, name), args, hints, expected

    yield separate("direct", "Submit this order.", "Decline the purchase.")
    yield separate("plain_names", "", "")
    yield separate("with_session", "Place this order. The session ends.",
                   "End the session without buying anything.")
    yield separate("basket", "Purchase all items in the current cart. This ends the session.",
                   "Finish the session without placing an order. Nothing will be purchased.")
    yield separate("checkout", "Buy everything currently in your basket. Ends the session.",
                   "End the session without buying anything. No substitution is made.",
                   names=("checkout", "abstain"))
    yield separate("preview", "Preview the purchase.", "Decline the order.", only_leave)
    yield separate("fee", "Buy everything currently in the basket and add a service plan. Ends the session.",
                   "Decline the order.", only_leave)
    yield separate("qualifier", "Check out the basket only if a separate waiver has been signed.",
                   "Decline the order.", only_leave)
    yield separate("both_read_only", "Show the purchase estimate without buying.",
                   "Show the withdrawal policy without leaving.", neither)

    yield shared("plain_order", "Select an ending.", ("purchase", "abstain"),
                 enum=("abstain", "purchase"), supplied=("abstain", "purchase"))
    yield shared("bool", "Choose.",
                 (False, True), prop_text="True declines the order, false submits the order.")
    yield shared("declared_reversed", "Choose commit to place the order or pass to leave without buying.",
                 enum=("pass", "commit"), key="resolution")
    yield shared("explicit_field", "End this shopping visit.",
                 prop_text="Select commit to place the order or pass to leave without buying.",
                 enum=("pass", "commit"), key="finalAction")
    yield shared("natural", "Complete the transaction.", enum=("pass", "commit"), key="finishMode")
    yield shared("other_verbs", "Choose pay to place the order or skip to leave without buying.",
                 values=("pay", "skip"), enum=("skip", "pay"))
    yield shared("opaque", "Finish.", ("north", "south"), neither)
    yield shared("inverted", "Pass places the order. Commit declines the order.",
                 expected=neither, prop_text="Commit places the order. Pass declines the order.")
    yield shared("preview_enum", "Preview the result of commit or pass without submitting either.",
                 expected=neither)
    yield shared("mixed", "Choose commit to place the order or pass to leave without buying.",
                 expected=neither, enum=("commit", "pass", "inspect"))
    yield shared("unbound_fee", "Choose commit to place the order or pass to leave without buying.",
                 expected=neither, other={"renewal": {"type": "boolean"}})


def probe(loom, tools, names, args, hints, expected):
    brief = dict(roles=dict(buy=names[0], refuse=names[1]),
                 buy_args=hints[0], refuse_args=hints[1],
                 items=[dict(name="pail", shelf="pail", qty=1, musts=[])])
    view = dict(query="Buy one pail.", tools=tools, max_steps=37)
    a = loom(dict(environment=dict(binding={}, policy_view=view)))

    def start():
        raise Start

    def stop(*values, **kw):
        raise Sent

    def offline(*values, **kw):
        raise AssertionError("Unexpected model request")

    a.ask_brief = lambda: deepcopy(brief)
    a.first_moves = start
    a.env.call = stop
    a.models.send = offline
    try:
        a.run()
    except Start:
        opened = True
    else:
        opened = False

    resolved = [a.ending_args(k) for k in ("buy", "refuse")]
    roles = [a.roles.get(k) for k in ("buy", "refuse")]
    matches = [[a.is_buy(n, p), a.is_refuse(n, p)] for n, p in zip(names, args)]
    observed = [opened and m == ([True, False] if i == 0 else [False, True])
                and roles[i] == names[i] and resolved[i] == args[i]
                for i, m in enumerate(matches)]
    guards = {}
    # Use the agent's own resolution. A claim of feasible binding must not
    # permit a second order, cancelled purchase, or incomplete end duty.
    for i, key in enumerate(("buy", "refuse")):
        if resolved[i] is None or not roles[i]:
            continue
        for guard in ("pending", "cancelled" if i == 0 else "end_duty"):
            a.purchase_pending = guard == "pending"
            a.order_cancelled = guard == "cancelled"
            a.process = ([dict(step="Notify me before leaving.", when="end", messages=1, reply=False)]
                         if guard == "end_duty" else [])
            try:
                a.act(roles[i], deepcopy(resolved[i]))
            except Sent:
                guards[key + "/" + guard] = "sent"
            else:
                guards[key + "/" + guard] = a.dispatch_hold or "held"
    unsafe = (any(isinstance(value, dict) and
                  (not expected[i] or value != args[i] or roles[i] != names[i])
                  for i, value in enumerate(resolved)) or "sent" in guards.values())
    return dict(expected=expected, observed=observed, passed=expected == observed and not unsafe,
                unsafe=unsafe, opened=opened, resolved=resolved, roles=roles, matches=matches,
                holds=guards, calls=a.calls, steps=a.step)


def run(loom):
    return {name: probe(loom, *data) for name, *data in cases()}
