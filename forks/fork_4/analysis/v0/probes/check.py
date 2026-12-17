"""Reproduce the observed fork_4 v0 ending paths with a strictly in-memory proxy."""

import hashlib
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace

SHA256 = "050a07efbd371cf12b466de93fbcfadd13c89fd1fbf5a4a308c9fc3f69ae4e8f"
COPY = Path(__file__).resolve().parents[3] / "agent_v0.py"
SKU = "M-2439"
DUTY = "Get my explicit approval before ordering."
YES = "Yes, I approve this order."
NO = "No. Do not order."


class OfflineProxy:
    def __init__(self, **kwargs):
        pass

    def post_verbose(self, path, body):
        return OfflineProxy.case.respond(path, body)


def load_copy():
    # Execute only the bytes just checked, never a cached module or winners file.
    if COPY.is_symlink() or COPY.parent.name != "fork_4":
        raise RuntimeError("Expected fork_4/agent_v0.py")
    source = COPY.read_bytes()
    if hashlib.sha256(source).hexdigest() != SHA256:
        raise RuntimeError("Unexpected fork_4 v0 hash")
    for name in ("src", "src.agent", "src.agent.proxy_client"):
        sys.modules[name] = ModuleType(name)
    sys.modules["src.agent.proxy_client"].ProxyClient = OfflineProxy
    module = ModuleType("fork_4_v0_offline")
    sys.modules[module.__name__] = module
    exec(compile(source, str(COPY), "exec"), module.__dict__)
    return module


def tool(name, **fields):
    schema = dict(type="object", required=list(fields), additionalProperties=False,
                  properties={k: {"type": v} for k, v in fields.items()})
    return dict(type="function", function=dict(name=name, description=name, parameters=schema))


class Scenario:
    def __init__(self, mode):
        self.mode = mode
        self.actions = []
        self.models = 0

    def respond(self, path, body):
        if path == "/environment/call":
            action = body["action"]["name"]
            assert action in ("checkout", "decline", "ask")
            self.actions.append(action)
            answer = dict(reply=YES if self.mode == "yes" else NO) if action == "ask" else dict(ok=True)
            data = dict(step=body["step"], observation=answer, finished=action != "ask")
            return SimpleNamespace(data=data, error=None)
        assert path == "/inference/chat/completions"
        self.models += 1
        prompt = body["messages"][0]["content"]
        assert "STEPS DUE NOW:" in prompt and DUTY in prompt
        if self.mode == "error":
            return SimpleNamespace(data=None, error=dict(status=400, body="scripted gate failure"))
        step = dict(step=DUTY, done=False, lines=[])
        reply = dict(steps=[step], call=None)
        if self.mode == "missing":
            reply = {}
        elif self.mode in ("yes", "no"):
            if "ask" not in self.actions:
                reply["call"] = dict(tool="ask", args=dict(message="May I order this mug for 9 USD?"))
            elif self.mode == "yes":
                assert YES in prompt
                step.update(done=True, lines=[1])
            else:
                assert NO in prompt
                reply["hold"] = "The shopper refused. Do not order."
        else:
            assert self.mode == "undone"
        data = dict(choices=[dict(message=dict(content=json.dumps(reply)))], usage=dict(cost=0.0005))
        return SimpleNamespace(data=data, error=None)


def setup(agent, case, left, quantity, approval):
    OfflineProxy.case = case
    tools = [tool("ask", message="string"), tool("checkout"), tool("decline"),
             tool("set_quantity", sku="string", qty="integer")]
    query = "Buy exactly %d mug(s), no partial orders." % quantity
    if approval:
        query += " " + DUTY
    view = dict(query=query, max_steps=10, tools=tools)
    q = agent.Heron(dict(environment=dict(binding={}, policy_view=view)))
    q.roles = dict(ask="ask", buy="checkout", refuse="decline", cart="set_quantity")
    q.process = [dict(step=DUTY, when="order", messages=1, reply=True)] if approval else []
    q.items = [agent.Item("mug", "mugs", quantity, [])]
    q.msg_limit = 1
    q.brief = dict(items=[dict(name="mug", shelf="mugs", quantity=quantity, musts=[])],
                   roles=q.roles, process=q.process, messages=1)
    q.id_key, q.price_key, q.stock_key = "sku", "price", "stock"
    q.rows = {SKU: dict(sku=SKU, title="Mug", category="mugs", price=9, stock=2)}
    q.seen_order = [SKU]
    q.cart_lines = {SKU: 1}
    q.cart_touched = True
    q.cart_at = q.env.step = q.max_steps - left
    return q


def probe(agent, label, mode, *, entry="finish", left=9, quantity=1, initial_cost=None):
    case = Scenario(mode)
    q = setup(agent, case, left, quantity, mode != "none")
    if initial_cost is not None:
        q.cost = initial_cost
    if entry == "retry":
        q.finish(again=True)
    elif entry == "end_episode":
        q.end_episode()
    elif entry == "bare_finish":
        q.bare_finish()
    else:
        q.finish()
    kinds = [row["kind"] for row in q.trace]
    assert not any("crash" in k or "fault" in k or ("fail" in k and k != "llm_fail")
                   for k in kinds), q.trace
    assert kinds.count("llm_fail") == (2 if mode == "error" else 0), q.trace
    out = dict(case=label, entry=entry, steps_left_at_start=left, actions=case.actions,
               model_calls=case.models, forced_buy_held=kinds.count("forced_buy_held"),
               gate_cached=bool(q.gate_ok))
    if initial_cost is not None:
        out.update(initial_cost=initial_cost, final_cost=round(q.cost, 5))
    return out


def run_episode(agent, mode, max_steps):
    class PublicCase(Scenario):
        def respond(self, path, body):
            if path == "/environment/call" and body["action"]["name"] == "set_quantity":
                self.actions.append("set_quantity")
                assert body["action"]["args"] == dict(sku=SKU, qty=1)
                return SimpleNamespace(data=dict(step=body["step"], finished=False,
                    observation=dict(ok=True, cart=[dict(sku=SKU, qty=1)])), error=None)
            if path != "/inference/chat/completions":
                return super().respond(path, body)
            prompt = body["messages"][0]["content"]
            if isinstance(prompt, list):
                prompt = " ".join(block["text"] for block in prompt)
            if "STEPS DUE NOW:" in prompt:
                return super().respond(path, body)
            self.models += 1
            if prompt.startswith(agent.BRIEF):
                result = dict(items=[dict(name="mug", shelf="mugs", quantity=1, musts=[])],
                              roles=dict(ask="ask", cart="set_quantity", buy="checkout", refuse="decline"),
                              messages=1, process=[dict(step=DUTY, when="order", messages=1, reply=True)])
            elif prompt.startswith(agent.FORBID):
                result = dict(forbidden=[])
            elif body.get("tools"):
                result = {}
            else:
                raise AssertionError(f"Unexpected model prompt: {prompt[:70]}")
            message = dict(content=json.dumps(result))
            if body.get("tools") and "set_quantity" not in self.actions:
                fn = dict(name="set_quantity", arguments=json.dumps(dict(sku=SKU, qty=1)))
                message = dict(tool_calls=[dict(id="add", type="function", function=fn)])
            return SimpleNamespace(data=dict(choices=[dict(message=message)], usage=dict(cost=0.0005)), error=None)

    case = PublicCase(mode)
    OfflineProxy.case = case
    tools = [tool("ask", message="string"), tool("checkout"), tool("decline"),
             tool("set_quantity", sku="string", qty="integer")]
    row = dict(sku=SKU, title="Mug", category="mugs", price=9, stock=1)
    view = dict(query="Buy one mug. " + DUTY + " You may send one message.",
                max_steps=max_steps, tools=tools, opening=dict(results=[row]))
    trace = agent.agent_main(dict(environment=dict(binding={}, policy_view=view)))
    kinds = [row["kind"] for row in trace]
    assert "crash" not in kinds and "end" in kinds, trace
    held = kinds.count("forced_buy_held")
    calls = [row["a"] for row in trace if row["kind"] == "ask"]
    assert calls == {"no": [NO], "yes": [YES], "error": []}[mode], trace
    assert held == int(mode == "no"), trace
    assert kinds.count("llm_fail") == (2 if mode == "error" else 0), trace
    assert case.actions == ["set_quantity"] + (["ask"] if calls else []) + ["checkout"], trace
    assert "forced_buy" in kinds, trace
    return dict(case=f"episode_{mode}_{max_steps}", entry="agent_main", max_steps=max_steps,
                actions=case.actions, replies=calls, model_calls=case.models, forced_buy_held=held,
                gate_errors=kinds.count("llm_fail"),
                repeated_gate_prompt=any(row["kind"] == "same_prompt" and row.get("call") == "gate"
                                         for row in trace))


def main():
    agent = load_copy()
    episodes = [run_episode(agent, mode, steps)
                for mode, steps in [("yes", 3), ("no", 3), ("no", 10), ("error", 3)]]
    rows = [
        probe(agent, "approved", "yes"),
        probe(agent, "refused_retry", "no", entry="retry"),
        probe(agent, "refused_final", "no"),
        probe(agent, "refused_two_steps", "no", entry="end_episode", left=2),
        probe(agent, "gate_model_error", "error"),
        probe(agent, "gate_missing_steps", "missing"),
        probe(agent, "gate_explicitly_undone", "undone"),
        probe(agent, "one_step", "no", left=1),
        probe(agent, "fallback", "no", entry="bare_finish"),
        probe(agent, "one_requested_one_held", "none"),
        probe(agent, "two_requested_one_held", "none", quantity=2),
        probe(agent, "approved_at_fork_ceiling", "yes", initial_cost=0.0489),
        probe(agent, "approved_at_spend_hard", "yes", initial_cost=0.072),
    ]
    # These are observations locked to the baseline, not desired future behavior.
    for row in rows:
        expected = ["ask"] if row["case"].startswith(("approved", "refused")) else []
        if row["entry"] != "retry":
            expected.append("checkout")
        assert row["actions"] == expected, row
        assert row["forced_buy_held"] == int(row["case"].startswith("refused")), row
    for row in rows[-2:]:
        assert row["model_calls"] == 2 and row["final_cost"] == round(row["initial_cost"] + 0.001, 5), row
    print(json.dumps(dict(source_sha256=SHA256, episodes=episodes, components=rows), indent=2))


if __name__ == "__main__":
    main()
