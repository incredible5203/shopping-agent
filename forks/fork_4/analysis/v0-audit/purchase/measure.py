"""Reproduce checkout hazards on the hash-pinned fork_4 agent copy, without live services."""
from collections import Counter
import json
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "v0" / "probes"))
import check

DUTY, SKU = check.DUTY, check.SKU
agent = check.load_copy()
assert __debug__, "Run without -O"


class Shop(check.Scenario):
    """Provide one store line, a brief, one cart action and a scripted continuation."""

    def __init__(self, mode, wanted=1, put=1, continuation="idle"):
        super().__init__(mode)
        self.wanted, self.put, self.continuation = wanted, put, continuation
        self.cart = 0
        self.outgoing = []
        self.sent = []

    def respond(self, path, body):
        if path == "/environment/call":
            self.outgoing.append((body["step"], body["action"]["name"]))
            if body["action"]["name"] == "set_quantity":
                self.actions.append("set_quantity")
                args = body["action"]["args"]
                assert args == dict(sku=SKU, qty=self.put)
                self.cart = args["qty"]
                data = dict(step=body["step"], finished=False,
                            observation=dict(ok=True, cart=[dict(sku=SKU, qty=self.cart)]))
                return SimpleNamespace(data=data, error=None)
            return super().respond(path, body)
        assert path == "/inference/chat/completions"
        prompt = body["messages"][0]["content"]
        if isinstance(prompt, list):
            prompt = " ".join(block["text"] for block in prompt)
        if "STEPS DUE NOW:" in prompt:
            return super().respond(path, body)
        self.models += 1
        if prompt.startswith(agent.BRIEF):
            process = [dict(step=DUTY, when="order", messages=1, reply=True)] if self.mode != "none" else []
            result = dict(items=[dict(name="mug", shelf="mugs", quantity=self.wanted, musts=[])],
                          roles=dict(ask="ask", cart="set_quantity", buy="checkout", refuse="decline"),
                          messages=int(bool(process)), process=process)
        elif prompt.startswith(agent.FORBID):
            result = dict(forbidden=[])
        elif prompt.startswith(agent.AUDIT):
            result = dict(fits={}, set_aside=[], open=[], reason="The customer has refused this order.")
        elif prompt.startswith(agent.CHECK):
            result = dict(ok=self.put == self.wanted,
                          problems=[] if self.put == self.wanted else ["Wrong quantity."], better=[])
        elif body.get("tools"):
            result = {}
        else:
            raise AssertionError(f"Unexpected model prompt: {prompt[:90]}")
        message = dict(content=json.dumps(result))
        if body.get("tools"):
            if not self.sent:
                action = "set_quantity"
            elif self.continuation == "checkout" and "checkout" not in self.sent:
                action = "checkout"
            elif (self.continuation in ("decline_once", "decline_after_no") and "ask" in self.actions
                  and self.sent.count("decline") < (1 if self.continuation == "decline_once" else 3)):
                action = "decline"
            else:
                action = "idle"
            self.sent.append(action)
            if action != "idle":
                args = dict(sku=SKU, qty=self.put) if action == "set_quantity" else {}
                fn = dict(name=action, arguments=json.dumps(args))
                message = dict(tool_calls=[dict(id=f"tool-{len(self.sent)}", type="function", function=fn)])
        return SimpleNamespace(data=dict(choices=[dict(message=message)], usage=dict(cost=0.0005)), error=None)


class Evidence:
    """Observe executed source lines and return values. No replacement of agent methods."""

    def __init__(self):
        self.events = []
        self.state = {}

    def enter(self, frame, event, arg):
        if event == "call" and frame.f_code.co_filename == str(check.COPY) and frame.f_code.co_name in (
                "finish", "gate", "hr_gate_round", "hr_gate_changed", "ask", "whole_cart",
                "end_episode", "hr_turn_finish", "hr_turn_late_decline", "hr_veto", "hr_hold_lines", "check_cart", "bare_finish", "unproven_steps", "act"):
            return self.collect

    def collect(self, frame, event, arg):
        name, line = frame.f_code.co_name, frame.f_lineno
        d = frame.f_locals
        q = d["self"]
        if event == "line":
            if line == 11227:
                self.events.append([line, "finish", d["again"], q.left()])
            elif line == 16173:
                self.events.append([line, "gate", d["stage"], q.left()])
            elif line == 16197:
                self.events.append([line, "hold in reply / prior action this round",
                                    bool(d["got"].get("hold")), bool(d["run"].said)])
            elif line == 1865 and d["kind"] == "gate":
                self.events.append([line, "cached gate model reply"])
            elif line in (15911, 10465, 15820, 14024, 11243, 11246, 11220, 11687, 11689, 15806, 16212, 16220, 16194, 16223):
                self.events.append([line, {15911:"line fault", 10465:"model cart check", 15820:"decline hold", 14024:"decline replaced", 11243:"return on hold", 11246:"forced buy", 11220:"bare action",
                                   11687:"work again", 11689:"final pass", 15806:"ordinary buy held",
                                   16212:"nudge", 16220:"cache gate clearance",
                                   16194:"no model result", 16223:"gate cannot act"}[line]])
        if event == "return":
            if name == "hr_turn_finish" and d["turn"].name == "decline":
                self.events.append([line, "decline held", bool(arg), (arg or "")[:120]])
            elif name == "whole_cart":
                self.events.append([line, "whole_cart", arg])
            elif name == "hr_gate_round":
                self.events.append([line, "round", arg if isinstance(arg, str) else arg[0]])
            elif name == "gate":
                self.events.append([line, "gate returned", arg[0]])
            elif name == "unproven_steps":
                self.events.append([line, "unproven", len(arg)])
            elif name == "act" and d.get("name") == "checkout" and not self.state:
                self.state = dict(requested=[x.qty for x in q.items], recorded_cart=dict(q.cart_lines),
                                  process=[p["step"] for p in q.process], cached_clearance=bool(q.gate_ok))
        return self.collect

    def __enter__(self):
        assert sys.gettrace() is None
        sys.settrace(self.enter)
        return self

    def __exit__(self, *exc):
        sys.settrace(None)


def episode(mode, steps, wanted=1, put=1, continuation="idle"):
    shop = Shop(mode, wanted, put, continuation)
    check.OfflineProxy.case = shop
    tools = [check.tool("ask", message="string"), check.tool("checkout"), check.tool("decline"),
             check.tool("set_quantity", sku="string", qty="integer")]
    row = dict(sku=SKU, title="Mug", category="mugs", price=9, stock=3)
    query = f"Buy exactly {wanted} {'mug' if wanted == 1 else 'mugs'}. No partial orders."
    if mode != "none":
        query += " " + DUTY
    view = dict(query=query + (" You may send one message." if mode != "none" else " Do not send messages."), max_steps=steps,
                tools=tools, opening=dict(results=[row]))
    with Evidence() as evidence:
        trace = agent.agent_main(dict(environment=dict(binding={}, policy_view=view)))
    kinds = Counter(r["kind"] for r in trace)
    assert not any("crash" in k or "fault" in k or ("fail" in k and k != "llm_fail") for k in kinds), trace
    assert kinds["end"] == 1 and kinds["llm_fail"] == (2 if mode == "error" else 0), trace
    replies = [r["a"] for r in trace if r["kind"] == "ask"]
    if "checkout" in shop.actions:
        assert shop.cart == put
        assert evidence.state["requested"] == [wanted] and evidence.state["recorded_cart"] == {SKU: put}, evidence.state
        assert evidence.state["process"] == ([] if mode == "none" else [DUTY]), evidence.state
    assert [a for _, a in shop.outgoing] == shop.actions
    assert [n for n, _ in shop.outgoing] == list(range(1, len(shop.actions) + 1))
    assert len(shop.actions) <= steps
    return dict(mode=mode, steps=steps, wanted=wanted, put=put, continuation=continuation, model_actions=shop.sent,
                observed=shop.actions, wire=shop.outgoing, shopper_replies=replies, gate_errors=kinds["llm_fail"], state=evidence.state,
                checks=[r["got"]["ok"] for r in trace if r["kind"] == "check"],
                holds=[r["faults"] for r in trace if r["kind"] == "line_hold"], branch=evidence.events)


def component(entry, left, mode="no"):
    case = check.Scenario(mode)
    q = check.setup(agent, case, left, 1, True)
    with Evidence() as evidence:
        if entry == "retry":
            q.finish(again=True)
        elif entry == "final":
            q.finish()
        elif entry == "bare":
            q.bare_finish()
        elif entry in ("repeat", "uncached"):
            q.finish(again=True)
            assert case.actions == ["ask"]
            if entry == "uncached":
                q.replies.clear()
            q.finish()
        else:
            raise AssertionError(entry)
    assert not any("crash" in r["kind"] or "fault" in r["kind"] for r in q.trace)
    return dict(entry=entry, left=left, mode=mode, observed=case.actions, state=evidence.state, branch=evidence.events)


def matrix():
    for steps in (3, 4, 10):
        for continuation in ("idle", "checkout"):
            for mode in ("yes", "no", "missing", "undone", "error"):
                yield dict(group="authorization", **episode(mode, steps, continuation=continuation))
            for wanted, put in ((1, 1), (2, 2), (2, 1), (1, 2)):
                yield dict(group="quantity", **episode("none", steps, wanted, put, continuation))
        for continuation in ("decline_once", "decline_after_no"):
            yield dict(group="recovery", **episode("no", steps, continuation=continuation))
    for left in (1, 2, 9):
        for entry in ("retry", "final", "bare"):
            yield dict(group="seeded", **component(entry, left))
    for left in (2, 9):
        for entry in ("repeat", "uncached"):
            yield dict(group="seeded", **component(entry, left))


def check_row(row):
    """Lock the observations, including undesirable ones, to the verified baseline."""
    lines = [e[0] for e in row["branch"]]
    if row["group"] == "seeded":
        left, entry = row["left"], row["entry"]
        ask = left > 1 and entry != "bare"
        buy = not (entry == "retry" and left > 1)
        assert row["observed"] == (["ask"] if ask else []) + (["checkout"] if buy else [])
        assert (1865 in lines) == (entry == "repeat" and left == 9)
        return
    mode, steps, cont = row["mode"], row["steps"], row["continuation"]
    approved = mode == "yes"
    spoke = mode in ("no", "yes")
    declined = cont == "decline_after_no" and steps > 3
    actions = ["set_quantity"] + (["ask"] if spoke else []) + ["decline" if declined else "checkout"]
    assert row["observed"] == actions
    assert row["shopper_replies"] == ([check.YES if approved else check.NO] if spoke else [])
    if mode == "no":
        assert [16187, "gate returned", False] in row["branch"]
        assert (1865 in lines) == (steps > 3 and not declined)
        assert (11246 in lines) == (not declined)
        if steps > 3 and not declined:
            assert [16197, "hold in reply / prior action this round", True, False] in row["branch"]
            assert 16220 in lines
    elif mode == "error":
        assert 16194 in lines and 16220 not in lines and row["gate_errors"] == 2
    elif mode in ("missing", "undone"):
        assert 16220 in lines and (16212 in lines) == (mode == "undone")
    elif mode == "none" and row["wanted"] != row["put"]:
        assert (11246 in lines) == (cont == "idle" or steps > 3)
        if cont == "checkout":
            assert bool(row["holds"]) == (steps == 10)
            assert row["checks"] == ([False] if steps == 4 else [])


def main():
    for row in matrix():
        check_row(row)
        print(json.dumps(row, separators=(",", ":"), sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
