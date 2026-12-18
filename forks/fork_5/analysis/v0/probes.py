"""Offline behavior snapshots for the unmodified public fork. No provider or store access."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace

HERE = Path(__file__).resolve().parent
COPY = HERE.parents[1] / "agent_v0.py"
DIGEST = "ef21166ac98cdd9c8e69317156940a14f0170ae1789848bb7cdfb3f1b8fafa49"
DUTY = "Obtain my explicit approval before paying."
ARTICLE = "C-981"
ROLES = {"buy": "pay", "ask": "contact", "cart": "put", "refuse": "leave"}
ROW = dict(sku=ARTICLE, category="cups", title="Cup", price=8, stock=4)


class Proxy:
    def __init__(self, **options):
        pass

    def post_verbose(self, path, body):
        return Proxy.target(path, body)


def load():
    assert not COPY.is_symlink() and COPY.parent.name == "fork_5"
    data = COPY.read_bytes()
    assert hashlib.sha256(data).hexdigest() == DIGEST
    for name in ("src", "src.agent", "src.agent.proxy_client"):
        sys.modules[name] = ModuleType(name)
    sys.modules["src.agent.proxy_client"].ProxyClient = Proxy
    module = ModuleType("baseline")
    exec(compile(data, str(COPY), "exec"), vars(module))
    return module


def tool(name, **args):
    fields = {k: {"type": v} for k, v in args.items()}
    params = dict(type="object", required=list(fields), properties=fields, additionalProperties=False)
    return dict(type="function", function=dict(name=name, description=name, parameters=params))


def question(steps):
    tools = [tool("put", sku="string", units="integer"), tool("contact", message="string"),
             tool("leave"), tool("pay")]
    view = dict(query="Buy one cup. " + DUTY + " You may contact me once.",
                tools=tools, max_steps=steps, opening={"results": [ROW.copy()]})
    return {"environment": {"binding": {}, "policy_view": view}}


def result(data=None, error=None):
    return SimpleNamespace(data=data, error=error)


def reply(payload, cost=0.001):
    message = payload if "tool_calls" in payload else {"content": json.dumps(payload)}
    return result(dict(choices=[dict(message=message)], usage={} if cost is None else {"cost": cost}))


def brief():
    return dict(items=[dict(name="cup", shelf="cups", musts=[], quantity=1)],
                roles=ROLES.copy(), process=[dict(when="order", step=DUTY, messages=1)], messages=1)


class Shop:
    def __init__(self, agent, mode):
        self.agent, self.mode = agent, mode
        self.actions, self.prompts = [], []
        Proxy.target = self.route

    def route(self, path, data):
        if path == "/environment/call":
            action = data["action"]
            name = action["name"]
            assert name in ROLES.values()
            self.actions.append(name)
            if name == "put":
                assert action["args"] == dict(sku=ARTICLE, units=1)
                obs = {"cart": [action["args"]], "ok": True}
            elif name == "contact":
                assert "approve" in action["args"]["message"]
                obs = {"reply": "Yes, I approve." if self.mode == "yes" else "No. Cancel this order."}
            else:
                obs = {"ok": True}
            return result(dict(step=data["step"], finished=name in ("pay", "leave"), observation=obs))
        assert path == "/inference/chat/completions"
        text = data["messages"][0]["content"]
        if isinstance(text, list):
            text = "".join(b["text"] for b in text)
        if data.get("tools"):
            self.prompts.append("driver")
            if "put" in self.actions:
                return reply({})  # no explicit checkout, force the normal idle exit
            add = dict(name="put", arguments=json.dumps(dict(sku=ARTICLE, units=1)))
            return reply(dict(tool_calls=[dict(id="p", type="function", function=add)]))
        if text.startswith(self.agent.BRIEF):
            self.prompts.append("brief")
            return reply(brief())
        if text.startswith(self.agent.FORBID):
            self.prompts.append("forbid")
            return reply({"forbidden": []})
        assert "STEPS DUE NOW:" in text and DUTY in text, text[:120]
        self.prompts.append("gate")
        if self.mode == "outage":
            return result(error=dict(status=400, body="scripted invalid request"))
        if self.mode == "empty":
            return reply({})
        claim = dict(step=DUTY, done=False, lines=[])
        evidence = dict(steps=[claim], call=None)
        if self.mode != "incomplete":
            if "contact" not in self.actions:
                evidence["call"] = dict(tool="contact", args={"message": "Do you approve this cup at 8 USD?"})
            elif self.mode == "yes":
                assert "Yes, I approve." in text
                claim.update(done=True, lines=[1])
            else:
                assert "Cancel this order." in text
                evidence["hold"] = "Shopper refused. Cancel."
        return reply(evidence)


def initial(a, remaining=5):
    q = a.Loom(question(12))
    q.brief = brief()
    q.roles = ROLES.copy()
    q.read_items(q.brief)
    q.read_limits(q.brief)
    q.id_key, q.stock_key, q.price_key = "sku", "stock", "price"
    q.rows = {ARTICLE: ROW.copy()}
    q.seen_order = [ARTICLE]
    q.cart_lines = {ARTICLE: 1}
    q.cart_touched = True
    q.env.step = q.cart_at = q.max_steps - remaining
    return q


def ending(a, mode, entry, steps):
    shop = Shop(a, mode)
    if entry == "agent_main":
        trace = a.agent_main(question(steps))
        assert any(t["kind"] == "end" and t["finished"] for t in trace), trace
    else:
        q = initial(a, steps)
        if entry == "first":
            q.finish(again=True)
        elif entry == "last":
            q.finish()
        elif entry == "crash_fallback":
            q.bare_finish()
        else:
            raise ValueError(entry)
        trace = q.trace
    counts = Counter(t["kind"] for t in trace)
    assert not counts["crash"] and not counts["soft_crash"], trace
    answers = [t["a"] for t in trace if t["kind"] == "ask"]
    assert len(answers) == shop.actions.count("contact")
    return dict(entry=entry, steps=steps, script=mode, actions=shop.actions, answers=answers,
                model_requests=dict(sorted(Counter(shop.prompts).items())),
                forced_hold=counts["forced_buy_held"], gate_errors=counts["llm_fail"],
                gate_holds=[t["hold"] for t in trace if t["kind"] == "gate"],
                cached_gate=sum(t["kind"] == "same_prompt" and t["call"] == "gate" for t in trace),
                due_finish=counts["due_finish"],
                nudges=counts["gate_unproven"], forced=counts["forced_buy"])


def dependencies(a):
    q = initial(a)
    check, gate = q.check_key([ARTICLE]), q.gate_key("order")
    q.gate_ok.add(gate)
    q.absorb(dict(ROW, price=13))
    price = dict(gate_due=q.gate_due("order"), check_changed=check != q.check_key([ARTICLE]), total=q.cart_total())
    q.cart_lines[ARTICLE] = 2
    qty = dict(gate_due=q.gate_due("order"), check_changed=check != q.check_key([ARTICLE]), total=q.cart_total())
    q.cart_lines[ARTICLE] = 1
    q.brief["pick"] = "cheapest"
    q.wider_held = True
    q.cheaper_marks = {"prior"}
    Proxy.target = lambda path, body: reply(dict(kind="change", price_moved=True, summary="Price increased."))
    q.take_note(["The seller increased the price of this cup."])
    note = dict(gate_due=q.gate_due("order"), check_changed=check != q.check_key([ARTICLE]),
                cheaper_reset=not q.cheaper_marks and not q.wider_held)
    assert price == dict(gate_due=False, check_changed=False, total=13)
    assert qty == dict(gate_due=True, check_changed=False, total=26)
    assert all(note.values())
    q = initial(a)
    q.process.clear()
    q.read_process({"process": [dict(step="Show me the basket.", when="order", messages=1),
                                dict(step="After my reply, ask me for final approval.", when="order", messages=1)]})
    q.msg_limit = 3
    q.keep_messages()
    slots = dict(limit=q.msg_limit, reserved=q.reserve, held=q.held, free=q.msgs_free(), tail=q.tail())
    assert slots == dict(limit=3, reserved=1, held=0, free=2, tail=2)
    q.lanes = {1: ["color", "capacity"], 2: ["brand", "weight"]}
    q.unanswered = [(2, ["brand", "weight"])]
    q.follow_up = [(2, ["weight"], True)]
    q.go_single(1)
    assert q.one_by_one and not q.follow_up and len(q.done_labels) == 2
    return dict(price_only=price, quantity_only=qty, price_note=note, two_sequential_duties=slots,
                list_refusal=dict(one_by_one=q.one_by_one, retired=sorted(q.done_labels), queue=q.follow_up))


def basket_checks(a):
    rows = []
    for case in ("valid", "short", "out_of_stock", "over_budget"):
        shop = Shop(a, "none")
        q = initial(a)
        q.process.clear()
        q.msg_limit = 0
        if case == "short":
            q.items[0].qty = 2
        if case == "out_of_stock":
            q.absorb(dict(ROW, stock=0))
        if case == "over_budget":
            q.budget = 7
        eligible = q.proven_basket("last resort")
        assert bool(eligible) == (case == "valid")
        evidence = dict(case=case, held=q.held_units(ARTICLE), requested=q.items[0].qty,
                        buyable=q.buyable(ARTICLE), sold_out=q.sold_out(ARTICLE),
                        total=q.cart_total(), budget=q.budget, proven=bool(eligible))
        q.finish()
        assert shop.actions == ["pay"] and q.finished and not shop.prompts
        rows.append(dict(**evidence, actions=shop.actions))
    return rows


def retries(a):
    q = initial(a)
    Proxy.target = lambda path, body: result(error=dict(status=402, body="can only afford 20 tokens"))
    # Skip actual sleeping. The source accounts the nominal waits independently of jitter.
    delays = []
    clock = a.time
    a.time = SimpleNamespace(monotonic=clock.monotonic, sleep=delays.append)
    try:
        assert q.think("loop", [{"role": "user", "content": "continue"}]) is None
    finally:
        a.time = clock
    assert q.no_credit and q.calls == 1 and len(q.model_rows) == 4 and len(delays) == 3
    return dict(no_credit=q.no_credit, counted_calls=q.calls, proxy_attempts=len(q.model_rows),
                nominal_wait_seconds=q.waited, sleeps=len(delays))


def costs(a):
    rows = []
    for initial_cost, price in [(0.0489, 0.001), (0.078, 0.001), (0.0489, None)]:
        q = initial(a)
        q.cost = initial_cost
        Proxy.target = lambda path, body: reply({"steps": []}, price)
        q.gate("order")
        assert len(q.model_rows) == 1
        rows.append(dict(start=initial_cost, reported=price, recorded=round(q.cost, 6), requests=len(q.model_rows)))
    assert [r["recorded"] for r in rows] == [0.0499, 0.079, 0.0489]
    return rows


def transport(a):
    sent = []
    def service(path, request):
        assert path == "/environment/call"
        sent.append((request["step"], "actions" in request))
        if len(sent) == 1:
            return result(error={"status": 422, "body": "single only"})
        return result(dict(step=request["step"], observation={}, finished=False))
    Proxy.target = service
    q = initial(a, remaining=12)
    actions = [{"name": "read", "args": {"sku": k}} for k in ("A", "B")]
    q.env.foresee(actions)
    for act in actions:
        q.env.call(**act)
    assert sent == [(1, True), (1, False), (2, False)] and q.step == 2 and not q.env.groups
    return dict(requests_step_and_batch=sent, final_step=q.step, batches_enabled=q.env.groups)


def main():
    if not __debug__:
        raise SystemExit("Enable assertions.")
    a = load()
    cases = [ending(a, mode, "agent_main", n) for mode, n in (
        ("yes", 3), ("no", 3), ("no", 10), ("outage", 3), ("empty", 3), ("incomplete", 3))]
    cases += [ending(a, "no", "first", 5), ending(a, "no", "last", 5),
              ending(a, "no", "last", 1), ending(a, "no", "crash_fallback", 5)]
    assert [c["actions"] for c in cases] == [
        ["put", "contact", "pay"], ["put", "contact", "pay"], ["put", "contact", "pay"],
        ["put", "pay"], ["put", "pay"], ["put", "pay"], ["contact"], ["contact", "pay"],
        ["pay"], ["pay"]], cases
    assert cases[1]["gate_holds"][-1] and cases[1]["forced"] == 1
    assert cases[2]["cached_gate"] == cases[2]["forced_hold"] == 1
    assert cases[6]["forced_hold"] == cases[7]["forced_hold"] == 1
    assert all(cases[i]["due_finish"] for i in [0, 3, 4, 5])
    assert cases[3]["gate_errors"] == 2 and cases[5]["nudges"] == 1
    print(json.dumps(dict(endings=cases, dependencies=dependencies(a), costs=costs(a),
                          transport=transport(a), baskets=basket_checks(a), retries=retries(a)), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
