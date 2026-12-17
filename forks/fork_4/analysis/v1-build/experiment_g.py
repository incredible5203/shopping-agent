"""Offline-only G comparison. Load a candidate, temporarily wrap its lane ordering, then restore it."""
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
from offline import load, check

KEYS = ["color", "material", "pattern", "glaze"]
VALUES = [["blue", "ceramic", "dots", "matte"], ["red", "steel", "rings", "glossy"],
          ["green", "plastic", "bars", "crackle"]]
TRIALS = [
    # Hidden target, visible context words, optional controls. Twin requests differ only in the shopper reply rule.
    ("omitted", "glaze", "glaze", ""),
    ("displaced", "pattern", "glaze", ""),
    ("already_bundled", "color", "glaze", ""),
    ("no_signal", "glaze", "craftsmanship", ""),
    ("tie", "color", "color and glaze", ""),
    ("missing_listing", "pattern", "glaze", "missing"),
    ("hint", "pattern", "glaze", "hint"),
    ("no_variation", "pattern", "glaze", "same"),
]


class Clock:
    now = 1.0

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class Shop:
    def __init__(self, a, target, context, control):
        self.a, self.target, self.control = a, target, control
        self.query = f"Buy one mug. I remember a story about {context}. You may send one message."
        self.rows = []
        for i, values in enumerate(VALUES):
            facts = dict(zip(KEYS, values))
            if control == "missing" and i:
                del facts["glaze"]
            if control == "same":
                facts["glaze"] = "matte"
            self.rows.append(dict(sku=f"M-122{i}", title=f"Mug {i}", category="mugs", price=9+i,
                                  stock=1, attributes=facts))
        self.actual = self.rows[1]["attributes"].get(target, "glossy")
        self.messages, self.calls, self.cart, self.models = [], [], [], 0
        self.revealed = False

    def model(self, body):
        a = self.a
        prompt = body["messages"][0]["content"]
        if isinstance(prompt, list):
            prompt = " ".join(block["text"] for block in prompt)
        if prompt.startswith(a.BRIEF):
            out = dict(items=[dict(name="mug", shelf="mugs", quantity=1, musts=[])],
                       roles=dict(ask="ask", cart="set_quantity", buy="checkout", refuse="decline"),
                       messages=1, process=[], ask_first=[])
        elif prompt.startswith(a.FORBID):
            out = dict(forbidden=[])
        elif "ATTRIBUTE KEYS SEEN:" in prompt:
            out = dict(ask=[dict(item=1, label=k, hint="pattern" if self.control=="hint" and k=="pattern" else "")
                            for k in KEYS])
        elif prompt.startswith(a.HEAR):
            out = dict(needs=[dict(item=1, need=f"{self.target}: {self.actual}")] if self.revealed else [],
                       free=[], crowded=[], drop=[])
        elif prompt.startswith("You are the last check before"):
            out = dict(ok=True, problems=[], better=[])
        elif body.get("tools"):
            # The same scripted decision rule sees only elicited values, never the hidden target.
            sku = self.rows[int(self.revealed)]["sku"]
            fn = dict(name="checkout", arguments="{}") if self.cart else dict(
                name="set_quantity", arguments=json.dumps(dict(sku=sku, qty=1)))
            return dict(tool_calls=[dict(id=str(len(self.calls)), type="function", function=fn)])
        else:
            raise AssertionError(prompt[:120])
        return dict(content=json.dumps(out))

    def respond(self, path, body):
        if path == "/environment/call":
            name, args = body["action"]["name"], body["action"]["args"]
            self.calls.append(name)
            if name == "ask":
                text = args["message"]
                self.messages.append(text)
                self.revealed = bool(re.search(rf"\b{self.target}\b", text))
                obs = dict(reply=f"My {self.target} must be {self.actual}." if self.revealed else "No preference on those.")
            elif name == "set_quantity":
                self.cart = [args]
                obs = dict(ok=True, cart=self.cart)
            else:
                assert name in ("checkout", "decline")
                obs = dict(ok=True)
            data = dict(step=body["step"], finished=name in ("checkout", "decline"), observation=obs)
        else:
            assert path == "/inference/chat/completions"
            self.models += 1
            data = dict(choices=[dict(message=self.model(body))], usage=dict(cost=0.0005))
        return SimpleNamespace(data=data, error=None)

    def run(self):
        check.OfflineProxy.case = self
        tools = [check.tool("ask", message="string"), check.tool("checkout"), check.tool("decline"),
                 check.tool("set_quantity", sku="string", qty="integer")]
        view = dict(query=self.query, max_steps=30, tools=tools, opening=dict(results=self.rows))
        trace = self.a.agent_main(dict(environment=dict(binding={}, policy_view=view)))
        errors = [t for t in trace if any(k in t["kind"] for k in ("crash", "fail", "fault"))]
        assert not errors and len(self.messages) == 1 and self.calls[-1] == "checkout", (errors, self.calls, trace[-3:])
        ok = self.cart == [dict(sku=self.rows[1]["sku"], qty=1)]
        return dict(question=self.messages[0], reply_specific=self.revealed, models=self.models,
                    actions=self.calls, cart=self.cart, simulated_pass=ok)


def tie_break(a, original):
    def reorder(q, lanes, table, hinted, plan):
        ordered = original(q, lanes, table, hinted, plan)
        if q.process or q.brief.get("ask_first") or q.budget or q.msg_used or len(q.items) != 1:
            return ordered
        lane = ordered.get(1, [])
        if len(lane) < 2 or hinted.get(1) or q.items[0].musts or q.items[0].told:
            return ordered
        # Identical complete coverage, no catch-alls, at least two viable, distinguishable options.
        if len(q.full) < 2 or any(q.sold_out(i) for i in q.full):
            return ordered
        varied = {a._words(key) for label, key, carried, values in table
                  if q.owner_of(label) == 1 and carried == len(q.full) and len(set(values)) >= 2}
        if any(a._words(k) not in varied or re.search(a.CATCH_ALL, a._words(k)) for k in lane):
            return ordered
        signals = [k for k in lane if a._hr_find(k, q.request)]
        if len(signals) == 1:
            ordered[1] = signals + [k for k in lane if k not in signals]
        return ordered
    return reorder


def experiment(a):
    original = a.Heron.lanes_in_order
    trials = []
    for case, target, context, control in TRIALS:
        f = Shop(a, target, context, control).run()
        try:
            a.Heron.lanes_in_order = tie_break(a, original)
            g = Shop(a, target, context, control).run()
        finally:
            del a.Heron.lanes_in_order
        assert a.Heron.lanes_in_order is original
        if control or case in ("no_signal", "tie"):
            assert f == g, (case, f, g)
        trials.append(dict(case=case, target=target, F=f, G=g))
    gains = [r["case"] for r in trials if r["G"]["simulated_pass"] and not r["F"]["simulated_pass"]]
    losses = [r["case"] for r in trials if r["F"]["simulated_pass"] and not r["G"]["simulated_pass"]]
    assert gains == ["omitted"] and losses == ["displaced"], trials
    return dict(source_sha256=a.source_digest, scope="synthetic agent_main, scripted model and shop",
                gains=gains, losses=losses, decision="retain F", trials=trials)


if __name__ == "__main__":
    a = load(sys.argv[1])
    a.time = Clock()
    print(json.dumps(experiment(a), indent=2))
