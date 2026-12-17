"""Planning diagnostic for Hero v0. Only the pinned local copy and in-memory proxies run."""
import json
from pathlib import Path
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "v0" / "probes"))
import check

QUESTION = f"May I order exactly one mug ({check.SKU}) for a total of 9 USD?"
ANSWER = "Yes, I approve exactly one mug for a total of 9 USD."


class Shop:
    def __init__(self, units):
        self.target = units
        self.units = 1
        self.actions = []

    def respond(self, path, body):
        if path == "/environment/call":
            name, args = body["action"]["name"], body["action"]["args"]
            self.actions.append(name)
            if name == "set_quantity":
                assert args == dict(sku=check.SKU, qty=self.target)
                self.units = args["qty"]
                obs = dict(ok=True, cart=[args])
            elif name == "ask":
                assert args == dict(message=QUESTION)
                obs = dict(reply=ANSWER)
            else:
                assert name == "checkout" and args == {}
                obs = dict(ok=True)
            data = dict(step=body["step"], finished=name == "checkout", observation=obs)
        else:
            assert path == "/inference/chat/completions"
            prompt = body["messages"][0]["content"]
            assert "STEPS DUE NOW:" in prompt and check.DUTY in prompt
            duty = dict(step=check.DUTY, done=False, lines=[])
            if not self.actions:
                call = dict(tool="set_quantity", args=dict(sku=check.SKU, qty=self.target))
            elif self.actions == ["set_quantity"]:
                call = dict(tool="ask", args=dict(message=QUESTION))
            else:
                assert self.actions == ["set_quantity", "ask"] and ANSWER in prompt
                # Cite the real approval exchange on line 2, not the line 1 cart edit.
                duty.update(done=True, lines=[2])
                call = None
            result = json.dumps(dict(steps=[duty], call=call))
            data = dict(choices=[dict(message=dict(content=result))], usage=dict(cost=0.0005))
        return SimpleNamespace(data=data, error=None)


def record(agent, units):
    shop = Shop(units)
    q = check.setup(agent, shop, left=9, quantity=1, approval=True)
    before = q.cart_at
    q.finish()
    assert shop.actions == ["set_quantity", "ask", "checkout"]
    assert q.done_steps == [2, 3] and QUESTION in q.done_log[1] and ANSWER in q.done_log[1]
    assert q.cart_at == before == 1 and q.cart_lines == {check.SKU: 1}
    assert q.gate_ok == {("order", q.cart_mark() + "#0")}
    assert not any("crash" in event["kind"] or "fail" in event["kind"] for event in q.trace)
    return dict(actions=shop.actions, gate_edit_units=units, shop_units_at_checkout=shop.units,
                shop_total_usd=shop.units * 9, recorded_units=q.cart_lines[check.SKU],
                recorded_cart_step=q.cart_at, gate_clearance=sorted(q.gate_ok),
                approval_matches_checkout=shop.units == 1, ledger=q.done_log)


if __name__ == "__main__":
    assert __debug__
    agent = check.load_copy()
    print(json.dumps(dict(source_sha256=check.SHA256, entry="seeded finish()",
                          requested_units=1, unit_price_usd=9, approval_question=QUESTION,
                          approval_reply=ANSWER, cases=[record(agent, n) for n in (1, 2)]), indent=2))
