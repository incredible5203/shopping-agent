"""Measure spend admission and accounting against the pinned fork_4 v0 copy only.

All cost fields use integer millionths of a US dollar. No external transport or credential.
"""
from collections import Counter
import json
from pathlib import Path
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "v0" / "probes"))
import check

LIMIT = 48_900
FEE = 500
POINTS = (0, 48_400, 48_401, 48_855, 48_856, 48_899, 48_900, 48_901,
          51_999, 52_000, 52_001, 54_999, 55_000, 55_001, 71_999, 72_000,
          72_001, 81_999, 82_000, 82_001)


def micros(value):
    return round(value * 1_000_000)


def dollars(value):
    return value / 1_000_000


class Clock:
    def __init__(self):
        self.now = 1.0

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


def response(msg, cost=FEE):
    data = {"choices": [{"message": msg}]}
    if cost != "absent":
        data["usage"] = {"prompt_tokens": 400, "completion_tokens": 80}
        if cost != "tokens":
            data["usage"]["cost"] = dollars(cost) if isinstance(cost, int) else cost
    return SimpleNamespace(data=data, error=None)


class TestWorld(check.Scenario):
    def __init__(self, mode="yes", fee=FEE, script=()):
        super().__init__(mode)
        self.fee = fee
        self.script = list(script)
        self.inferences = []
        self.agent = None

    def respond(self, path, body):
        if path == "/environment/call":
            if body["action"]["name"] == "set_quantity":
                self.actions.append("set_quantity")
                assert body["action"]["args"] == dict(sku=check.SKU, qty=1)
                return SimpleNamespace(data=dict(step=body["step"], finished=False,
                    observation=dict(ok=True, cart=[dict(sku=check.SKU, qty=1)])), error=None)
            return super().respond(path, body)
        assert path == "/inference/chat/completions"
        prompt = body["messages"][0]["content"]
        if isinstance(prompt, list):
            prompt = "".join(b["text"] for b in prompt)
        before = None if self.agent is None else micros(self.agent.cost)
        self.inferences.append((before, body["max_tokens"], body["model"]))
        if self.script:
            return self.script.pop(0)
        if "STEPS DUE NOW:" in prompt:
            reply = super().respond(path, body)
            return response(reply.data["choices"][0]["message"], self.fee)
        if prompt.startswith(A.BRIEF):
            obj = dict(items=[dict(name="mug", shelf="mugs", quantity=1, musts=[])],
                       roles=dict(ask="ask", cart="set_quantity", buy="checkout", refuse="decline"),
                       messages=1, process=[dict(step=check.DUTY, when="order", messages=1, reply=True)])
        elif prompt.startswith(A.FORBID):
            obj = dict(forbidden=[])
        elif body.get("tools"):
            if self.agent is None and "set_quantity" not in self.actions:
                fn = dict(name="set_quantity", arguments=json.dumps(dict(sku=check.SKU, qty=1)))
                return response(dict(tool_calls=[dict(id="add", type="function", function=fn)]), self.fee)
            obj = {}
        else:
            raise AssertionError("Unexpected inference")
        return response(dict(content=json.dumps(obj)), self.fee)


def instance(case, start):
    q = check.setup(A, case, 9, 1, True)
    case.agent = q
    q.cost = dollars(start)
    q.chat = [dict(role="user", content="Buy a mug.")]
    return q


def thresholds():
    rows = []
    for start in POINTS:
        row = dict(start=start)
        for route in ("loop", "recovery_loop", "approval"):
            case = TestWorld()
            q = instance(case, start)
            if route == "approval":
                q.finish()
                assert case.actions == ["ask", "checkout"]
                expected = 2
            else:
                cap = q.limits.spend_hard
                if route == "recovery_loop":
                    cap += q.limits.again_spend
                q.turns(1, cap)
                assert not case.actions
                expected = int(start < (72_000 if route == "loop" else 82_000))
            assert not any("crash" in r["kind"] for r in q.trace)
            assert len(case.inferences) == len(q.model_rows) == q.calls == expected
            assert micros(q.cost) == start + FEE * expected
            assert [v[0] for v in case.inferences] == [start + FEE * i for i in range(expected)]
            row[route] = [v[0] for v in case.inferences]
        rows.append(row)
    result = {}
    for route in ("loop", "recovery_loop", "approval"):
        selected = [r for r in rows if r["start"] >= LIMIT]
        result[route] = dict(cases_at_or_above=len(selected),
                             admitted_cases=sum(bool(r[route]) for r in selected),
                             calls_at_or_above=sum(len(r[route]) for r in selected))
    return dict(pre_call_balance_by_route=rows, counts_for_starts_at_or_above_limit=result)


def episode(fee, mode, steps):
    """No seeded state or injected counters. All charges come from the simulated proxy."""
    world = TestWorld(mode, fee)
    check.OfflineProxy.case = world
    tools = [check.tool("ask", message="string"), check.tool("checkout"), check.tool("decline"),
             check.tool("set_quantity", sku="string", qty="integer")]
    mug = dict(sku=check.SKU, title="Mug", category="mugs", price=9, stock=1)
    view = dict(query="Buy one mug. " + check.DUTY + " You may send one message.",
                max_steps=steps, tools=tools, opening=dict(results=[mug]))
    trace = A.agent_main(dict(environment=dict(binding={}, policy_view=view)))
    assert not any("crash" in r["kind"] or r["kind"] == "llm_fail" for r in trace), trace
    end, = [r for r in trace if r["kind"] == "end"]
    calls, = [r["model"] for r in trace if r["kind"] == "calls"]
    assert end["finished"] and world.actions == ["set_quantity", "ask", "checkout"]
    assert len(calls) == len(world.inferences)
    assert end["calls"] == len(calls) - 1
    assert {r["call"] for r in calls[:2]} == {"brief", "forbid"}
    actual = [r["call"] for r in calls]
    assert all(r["call"] in ("loop", "gate") for r in calls[2:])
    paid = isinstance(fee, int)
    total = fee * len(calls) if paid else 0
    assert micros(end["cost"]) == total
    # The first two calls can overlap. Every later call is sequential in this fixture.
    late = [kind for i, kind in enumerate(actual) if i >= 2 and paid and i * fee >= LIMIT]
    return dict(response_cost=fee, reply=mode, steps=steps, actual_model_calls=len(calls),
                internal_calls=end["calls"], final_counter=total, accounting_order=actual,
                calls_starting_at_or_above_limit=late if paid else None,
                actions=world.actions)


def accounting():
    results = []
    for name, usage, expected in (("named_cost", FEE, FEE), ("zero_cost", 0, 0),
                                  ("usage_absent", "absent", 0), ("token_counts_only", "tokens", 0),
                                  ("cost_null", None, 0), ("cost_string", "0.0005", 0)):
        world = TestWorld(script=[response(dict(content="{}"), usage)])
        q = instance(world, LIMIT)
        got = q.think("loop", q.chat, [A.LIGHT])
        assert got and len(world.inferences) == 1 and micros(q.cost) == LIMIT + expected
        results.append(dict(case=name, cost_delta=micros(q.cost) - LIMIT))
    # A billed but malformed completion causes the next model to run after crossing the limit.
    world = TestWorld(script=[response(dict(content="not JSON")), response(dict(content="{}"))])
    q = instance(world, LIMIT - 100)
    assert q.ask("gate", "synthetic gate", [A.LIGHT, A.HEAVY]) == {}
    balances = [b for b, _, _ in world.inferences]
    assert balances == [48_800, 49_300] and micros(q.cost) == 49_800
    assert q.ask("gate", "synthetic gate", [A.LIGHT, A.HEAVY]) == {}
    assert len(world.inferences) == 2 and q.trace[-1]["kind"] == "same_prompt"
    return dict(usage=results, malformed_then_fallback=dict(pre_call=balances, final=micros(q.cost),
                                                           repeated_prompt_additional_calls=0))


def retries():
    results = []
    for code, text in [(402, "insufficient credits"), (402, "can only afford 250 tokens"),
                       (402, "in-flight reservation"), (403, "key limit exceeded"),
                       (429, "busy"), (500, "server error")]:
        err = SimpleNamespace(data=None, error=dict(status=code, body=text))
        world = TestWorld(script=[err] * 8)
        q = instance(world, LIMIT)
        assert q.think("loop", q.chat, [A.LIGHT]) is None
        assert q.calls == 1 and len(world.inferences) == (1 if code == 403 else 4)
        assert q.no_credit == (code == 402)
        assert all(balance == LIMIT for balance, _, _ in world.inferences)
        results.append(dict(status=code, body=text, internal_calls=q.calls, no_credit=q.no_credit,
                            max_tokens=[tokens for _, tokens, _ in world.inferences], waited=q.waited))
    world = TestWorld(script=[SimpleNamespace(data=None, error=dict(status=403, body="key limit exceeded")),
                              response(dict(content="{}"))])
    q = instance(world, 0)
    assert q.think("loop", q.chat) and not q.no_credit
    assert len({model for _, _, model in world.inferences}) == 2
    return dict(persistent_single_model=results, default_loop_after_403=dict(
        attempts=len(world.inferences), internal_calls=q.calls, no_credit=q.no_credit, final=micros(q.cost)))


def controls():
    out = {}
    for name in ("call_count_full", "time_low", "no_credit"):
        world = TestWorld(script=[response(dict(content="{}"))])
        q = instance(world, 0)
        if name == "call_count_full":
            q.calls = q.limits.all_calls
        elif name == "time_low":
            q.started -= q.limits.task_seconds
        else:
            q.no_credit = True
        q.think("loop", q.chat, [A.LIGHT])
        out[name] = len(world.inferences)
    assert out == {"call_count_full": 0, "time_low": 0, "no_credit": 1}
    return out


if __name__ == "__main__":
    assert __debug__
    A = check.load_copy()
    if "--wall" not in sys.argv:
        A.time = Clock()
        A.random = SimpleNamespace(random=lambda: 0.5)
    jobs = [(500, "yes", 3), (8150, "yes", 3), (9000, "yes", 3),
            (12000, "yes", 3), (15000, "yes", 3), (9000, "no", 10),
            ("tokens", "yes", 3)]
    episodes = [episode(*job) for job in jobs]
    if "--wall" in sys.argv:
        print(json.dumps(episodes, indent=2))
    else:
        print(json.dumps(dict(sha256=check.SHA256, units="micro USD", limit=LIMIT,
                              synthetic_fee=FEE, entry=episodes, thresholds=thresholds(),
                              accounting=accounting(), repeated_errors=retries(),
                              direct_think_controls=controls()), indent=2))
