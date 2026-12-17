"""Offline v0 public entry-point tests of property confirmation and message reservation."""
import json
import re
from pathlib import Path
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "v0" / "probes"))
from check import OfflineProxy, SHA256, SKU, load_copy, tool

LABELS = ["color", "material", "capacity", "shape", "height", "width", "weight", "finish", "handle", "pattern"]
SPEC = ["blue", "ceramic", "12 oz", "round", "4 inches", "3 inches", "10 oz", "glossy", "loop", "plain"]
CHOOSE = "Before choosing, ask me about color and get my answer."
TOTAL = "Tell me the order total before checkout."
APPROVAL = "Then ask for approval in a separate message and wait for my answer."
PRICE = "The order total is 9."
PERMIT = "May I place this order?"
FIRST = {
    "unclear": "I didn't follow that. Could you rephrase it?",
    "crowded": "One question at a time, please.",
    "indifferent": "I have no preference on either. Both are up to you.",
    "both": "I want blue for color and ceramic for material.",
    "first_only": "My color has to be blue.",
    "second_only": "The material must be ceramic.",
}


def wants(*values):
    return [{"item": 1, "need": f"{label}: {value}", "points": False} for label, value in values]


def choice(first):
    return {"unclear": {}, "crowded": {"crowded": [1]},
            "indifferent": {"free": [{"item": 1, "property": k} for k in LABELS[:2]]},
            "both": {"needs": wants(*zip(LABELS[:2], SPEC[:2]))},
            "first_only": {"needs": wants(("color", "blue"))},
            "second_only": {"needs": wants(("material", "ceramic"))}}[first]


class Episode:
    def __init__(self, agent, first, messages, order=None, max_length=None, pair=False, reclassify=False):
        self.agent = agent
        self.first = first
        self.messages = messages
        self.order = order
        self.pair = pair
        self.reclassify = reclassify
        self.in_cart = []
        self.max_length = max_length
        self.actions = []
        self.answers = []
        self.questions = []
        self.reads = []
        self.gates = []
        self.unexpected = []
        self.duties = [dict(step=CHOOSE, when="choose", messages=1)]
        if order == "split":
            self.duties += [dict(step=TOTAL, when="order", messages=1),
                            dict(step=APPROVAL, when="order", messages=1)]
        elif order == "grouped":
            self.duties += [dict(step="Tell the total, then separately ask for and obtain approval.", when="order", messages=2)]
        if pair:
            self.duties[0]["step"] = "Before choosing the mug, ask about its color and get my answer."
        self.req = ("Buy one mug and one plate. " if pair else "Buy one mug. ") + self.duties[0]["step"]
        if order:
            self.req += " " + TOTAL + " " + APPROVAL
        self.req += f" You may send {messages} messages."

    def reply(self, text):
        self.questions.append(text)
        if text == PERMIT:
            ans = "Yes, I approve."
        elif text.startswith('The order total'):
            ans = "Thanks for telling me the total."
        elif len(self.questions) == 1:
            ans = FIRST[self.first]
        elif "plate" in text:
            ans = "I have no preference."
        elif "color" in text:
            ans = FIRST["first_only"]
        elif "material" in text:
            ans = FIRST["second_only"]
        else:
            ans = "I have no preference."
        self.answers.append(ans)
        return ans

    def model(self, body):
        a = self.agent
        prompt = body["messages"][0]["content"]
        if isinstance(prompt, list):
            prompt = " ".join(block["text"] for block in prompt)
        if prompt.startswith(a.BRIEF):
            out = dict(items=[dict(name="mug", shelf="mugs", quantity=1, musts=[])],
                       roles=dict(ask="ask", cart="set_quantity", buy="checkout", refuse="decline"),
                       messages=self.messages, process=self.duties, ask_first=["color"])
            if self.pair:
                out["items"].append(dict(name="plate", shelf="plates", quantity=1, musts=[]))
        elif prompt.startswith(a.FORBID):
            out = dict(forbidden=[])
        elif "ATTRIBUTE KEYS SEEN:" in prompt:
            assert "ASK FIRST" in prompt
            out = dict(ask=[dict(item=1, label=label, hint="color" if label=="color" else "") for label in LABELS])
            if self.pair:
                out["ask"] = out["ask"][:2] + [dict(item=2, label=k) for k in LABELS[2:]]
        elif prompt.startswith(a.HEAR):
            index = len(self.questions) - 1
            assert self.answers[index] in prompt
            if index == 0:
                out = choice("crowded" if self.reclassify else self.first)
            elif self.answers[index] in [FIRST["first_only"], FIRST["second_only"]]:
                out = choice("first_only" if "color" in self.answers[index] else "second_only")
            else:
                out = {}
            out = dict({"needs": [], "drop": [], "free": [], "crowded": [], "budget": None}, **out)
            self.reads.append([index + 1, out])
        elif prompt.startswith("You are the last check before"):
            out = dict(ok=True, problems=[], better=[])
        elif "STEPS DUE NOW:" in prompt:
            self.gates.append(int(prompt.split("MESSAGES LEFT: ")[-1].split()[0]))
            have_total = any(t.startswith('The order total') for t in self.questions)
            approved = PERMIT in self.questions
            steps = []
            for entry in self.duties[1:]:
                done = have_total if entry["step"] == TOTAL else approved
                records = [PRICE] if entry["step"] == TOTAL else [PERMIT]
                if self.order == "grouped":
                    records = [PRICE, PERMIT]
                lines = [int(i) for i, line in re.findall(r"(?m)^(\d+)\. (step [^\n]*)",prompt)
                         if any(r in line for r in records)]
                steps.append(dict(step=entry["step"], done=done, lines=lines))
            out = dict(steps=steps,
                       call=None if approved else dict(tool="ask", args=dict(message=PERMIT if have_total else PRICE)))
        elif body.get("tools"):
            if not self.in_cart or (self.pair and len(self.in_cart) == 1):
                sku = SKU if not self.in_cart else "P-56"
                fn = dict(name="set_quantity", arguments=json.dumps(dict(sku=sku, qty=1)))
            else:
                fn = dict(name="checkout", arguments="{}")
            return dict(tool_calls=[dict(id=str(len(self.actions)), type="function", function=fn)])
        else:
            self.unexpected.append(prompt[:110])
            out = {}
        return dict(content=json.dumps(out))

    def respond(self, path, body):
        if path == "/environment/call":
            name = body["action"]["name"]
            self.actions.append(name)
            if name == "ask":
                obs = dict(reply=self.reply(body["action"]["args"]["message"]))
            elif name == "set_quantity":
                self.in_cart.append(body["action"]["args"]["sku"])
                obs = dict(ok=True, cart=[dict(sku=sku, qty=1) for sku in self.in_cart])
            else:
                assert name in ["checkout", "decline"]
                obs = dict(ok=True)
            data = dict(step=body["step"], finished=name in ["checkout", "decline"], observation=obs)
        else:
            assert path == "/inference/chat/completions"
            data = dict(choices=[dict(message=self.model(body))], usage=dict(cost=0.0005))
        return SimpleNamespace(data=data, error=None)

    def run(self):
        OfflineProxy.case = self
        ask = tool("ask", message="string")
        if self.max_length:
            ask["function"]["parameters"]["properties"]["message"]["maxLength"] = self.max_length
        tools = [ask, tool("checkout"), tool("decline"), tool("set_quantity", sku="string", qty="integer")]
        row = dict(sku=SKU, title="Mug", category="mugs", price=9, stock=1, **dict(zip(LABELS,SPEC)))
        rows = [row]
        if self.pair:
            rows.append(dict(sku="P-56", title="Plate", category="plates", price=5, stock=1,
                             **dict(zip(LABELS[2:], SPEC[2:]))))
        view = dict(query=self.req, max_steps=30, tools=tools, opening=dict(results=rows))
        trace = self.agent.agent_main(dict(environment=dict(binding={}, policy_view=view)))
        kinds = [t["kind"] for t in trace]
        assert "end" in kinds and not self.unexpected, self.unexpected
        assert not any("crash" in k or "fault" in k or "fail" in k for k in kinds), trace
        assert self.actions[-1] == "checkout" and self.in_cart == ([SKU, "P-56"] if self.pair else [SKU])
        assert len(self.answers) == self.messages and len(self.reads) >= 1
        color = any(a in (FIRST["both"], FIRST["first_only"], FIRST["indifferent"]) for a in self.answers)
        fields = ["kind","done","kept","width","answered_lists","call","steps"]
        events = [{k: t[k] for k in fields if k in t} for t in trace if t["kind"] in
                  ("list_settled","hw_reach","lists_off","gate","forced_buy","forced_buy_held")]
        result = dict(reply=self.first, two_items=self.pair, request=self.req, max_length=self.max_length,
                      simulated_crowded_override=self.reclassify,
                      order_encoding=self.order, actions=self.actions, messages=list(zip(self.questions, self.answers)),
                      interpretation=self.reads[0][1], events=events, gate_messages_left=self.gates,
                      color_resolved=color, approval_received=PERMIT in self.questions if self.order else None)
        assert "forced_buy" not in kinds and "forced_buy_held" not in kinds
        if not self.order:
            assert self.actions[:2] == ["ask", "ask"]
            assert self.questions[0] == "What color or material would you like for the mug?"
            if self.first == "crowded" or self.reclassify:
                assert self.questions[1] == "What color would you like for the mug?"
                assert "lists_off" in kinds and "hw_reach" not in kinds and color
            else:
                assert "hw_reach" in kinds and "lists_off" not in kinds
                expected = "capacity, shape or height" if self.max_length else "capacity, shape, height, width, weight, finish, handle or pattern"
                product = "plate" if self.pair else "mug"
                assert self.questions[1] == f"What {expected} would you like for the {product}?"
                assert color == (self.first not in ("unclear", "second_only"))
        elif self.order == "split":
            assert self.gates == [1, 0] and self.actions == ["ask","ask","set_quantity","ask","checkout"]
            assert self.questions[-1] == PRICE and PERMIT not in self.questions
            assert events[-1]["call"]["args"]["message"] == PERMIT
        else:
            assert self.gates == [2, 1, 0] and self.actions == ["ask","set_quantity","ask","ask","checkout"]
            assert self.questions[-2:] == [PRICE, PERMIT] and self.answers[-1] == "Yes, I approve."
        return result


if __name__ == "__main__":
    assert __debug__
    agent = load_copy()
    tests = [Episode(agent, k, 2) for k in FIRST]
    tests += [Episode(agent, "unclear", 2, max_length=62)]
    tests += [Episode(agent, k, 2, pair=True) for k in ("unclear","crowded","both")]
    tests += [Episode(agent, "unclear", 2, pair=True, reclassify=True)]
    tests += [Episode(agent, "both", 3, k) for k in ("split","grouped")]
    results = [test.run() for test in tests]
    assert results[-2]["request"] == results[-1]["request"]
    assert results[7]["messages"][0] == results[10]["messages"][0]
    assert len(results) == 13 and sum(not row["color_resolved"] for row in results) == 4
    print(json.dumps(dict(source_sha256=SHA256, cases=results), indent=2))
