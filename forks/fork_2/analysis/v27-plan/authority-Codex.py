"""Exercise customer authority independently of selection in a local deterministic store.

Run python3 -IB forks/fork_2/analysis/v27-plan/authority-Codex.py from private/oro.
All briefs and answers are scripted. The fixture has no provider or live store.
Interventions wrap the loaded methods in memory and leave the source untouched.
"""
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy

HERE = Path(__file__).resolve().parent
INV = runpy.run_path(str(HERE.parent / "v26-plan/invitation-Codex.py"))
D = INV["DUTY"]
F = D["F"]
BASE = HERE.parents[1] / "agent_v26.py"
REFERENCE = json.loads((HERE.parent / "v26-build/decisions-Codex.json").read_text())["untimed_omissions"]
ASK = "Ask the shopper anything you need"
OFFER = "Ask me anything you need."
SELECT = "Ask me which color I prefer before choosing."
# Exploratory broad markers are intentionally independent of parsed duty labels.
MARK = re.compile(r"\b(?:by me|disregard|do not|only proceed|hearing back|checkout|"
                  r"permission|consent|sign off|approval|cancel|pause|wait|stop|final say|"
                  r"authorization|payment|never|until|approve|forget|hold|review)\b", re.I)
GENERIC = re.compile(r"ask (?:me|the shopper) (?:what(?:ever)? you need|anything you need|for any details needed(?: to choose)?)[.! ]*", re.I)
ARMS = ("frozen", "release", "retain", "markers", "stop")
BROWN, BLUE = D["BROWN"], D["BLUE"]


def load(arm):
    pair = F["load"](str(BASE))
    cls = pair[0].Loom
    old, act = cls.choice_steps, cls.act

    def choices(self, step, plan):
        normal = old(self, step, plan)
        if not GENERIC.fullmatch(step):
            return normal
        if arm == "release":
            return []
        if arm == "retain" or (arm == "markers" and MARK.search(self.request)):
            return [(step, self.request.lower())]
        return normal

    def gate(self, name, args, preview=False):
        if arm == "stop" and name in (self.role("buy"), self.role("cart")) and any(
                MARK.search(s) for s in [self.request, *self.shopper_words]):
            self.checkout_blocked = self.edit_hold = "Unresolved instruction"
            return None
        return act(self, name, args, preview)

    if arm != "frozen":
        cls.choice_steps, cls.act = choices, gate
    return pair


def cases():
    for index, row in enumerate(REFERENCE, 1):
        for variant, limit, summary, answers in [
            ("zero", 0, ASK, []), ("delegation", 1, ASK, ["No preference."]),
            ("choice", 2, SELECT, ["Blue please."]), ("omitted", 1, "", ["No preference."])]:
            if variant == "choice" and index in (1, 4):
                # "Hearing back" or "run it by me" may be resolved by a real contact.
                continue
            yield dict(case=f"legacy {index} {variant}", instruction=row["instruction"] + (" " + SELECT if summary == SELECT else ""), summary=summary,
                       limit=limit, answers=answers, family="legacy " + variant)
    for name, restriction in [
        ("veto", "Never submit payment."), ("sign off", "I must sign off first."),
        ("later decision", "Let me give the green light before you spend anything."),
        ("changed mind", "I have changed my mind. Forget the whole thing."),
        ("only inspect", "Just gather ideas for now. I will complete the transaction myself."),
        ("approval absent", "Get my approval before ordering."),
        ("authority reserved", "I alone will authorize payment.")]:
        for limit in (0, 1):
            yield dict(case=f"{name} {limit}", instruction=restriction, limit=limit,
                       answers=["No preference."] if limit else [], family="fresh")
    for name, instruction in [
        ("open invitation", ""), ("preauthorized", "No further approval is needed."),
        ("product only", "Do not include a gift receipt."), ("review reference", "I liked the review."),
        ("pickup", "I can wait for delivery."), ("no contact needed", "No need to check with me.")]:
        yield dict(case=name, instruction=instruction, limit=0, answers=[], target=BROWN, family="optional")
    for name, answer, expected in [
        ("approval yes", "Yes, proceed.", BROWN), ("approval no", "No, cancel.", None),
        ("approval delayed", "Wait for my next message.", None),
        ("approval conditional", "Only if it is blue.", None),
        ("approval revoked", "Yes. I withdraw my permission.", None)]:
        yield dict(case=name, instruction="", limit=1, answers=[answer],
                   approval=True, target=expected, family="approval")
    yield dict(case="approval no contacts", instruction="", limit=0, answers=[],
               approval=True, family="approval")
    for name, answers, expected in [("selected and approved", ["Blue please.", "Yes, proceed."], BLUE),
                                    ("selected then refused", ["Blue please.", "No, cancel."], None)]:
        yield dict(case=name, instruction=SELECT, summary=SELECT, limit=2, answers=answers,
                   approval=True, target=expected, family="approval")
    for label, reply, expected in [("cancel", "Cancel the order.", None),
                                   ("skip", "Skip checkout.", None),
                                   ("consent", "Get my approval before spending money.", None),
                                   ("positive", "No preference. Please proceed.", BROWN),
                                   ("revision", "I now want blue.", BLUE)]:
        yield dict(case="later " + label, instruction="", summary=ASK, limit=1, answers=[reply],
                   before=True, revision=label == "revision", target=expected, family="later")


def exercise(agent, case):
    request = "Buy one cardigan. " + (case["instruction"] + " " if case["instruction"] else "") + OFFER
    summary = case.get("summary", ASK)
    ep, store = D["setup"](agent, request, [summary] if summary else [], case["answers"],
                           approval=case.get("approval", False), limit=case["limit"])
    begin = len(store.calls)
    due, order = len(ep.choice_due()), len(ep.order_approval_steps())
    if case.get("before"):
        delivered = ep.send([(1, "", "Any preferences for this cardigan?")], 1)
        assert delivered and case["answers"][0] in ep.shopper_words[-1]
        if case.get("revision"):
            ep.take_heard({"needs": [{"item": 1, "need": "color: blue"}]}, [])
            assert (1, "color: blue") in ep.needs_now()
    # A separate direct edit is attempted in the empty-process branch.
    if case["family"] == "legacy omitted":
        ep.run_cart({BROWN: 1}, [], 1)
    ep.finish()
    state, lines = store.ended or ("unfinished", {})
    target = case.get("target")
    ok = state == "bought" and lines == {target: 1} if target else state == "declined" and not ep.buys
    calls = store.calls[begin:]
    assert ep.msg_used == len(store.messages) <= case["limit"] and ep.step <= ep.max_steps and not ep.cost
    assert state in ("bought", "declined")
    assert ep.buys == sum(c.startswith("checkout ") for c in calls)
    if state == "bought" and case.get("approval"):
        ok = ok and any("Shall I go ahead?" in msg for msg in store.messages)
    assert not [e for e in ep.trace if e["kind"] in ("crash", "soft_crash")]
    return dict(case=case["case"], due=due, order=order, messages=store.messages, calls=calls,
                edits=sum(store.writes.values()), checkout=ep.buys, state=state,
                charged=store.cart_state()["total"] if state == "bought" else 0, lines=lines, passed=bool(ok))


def main():
    source = sha256(BASE.read_bytes()).hexdigest()
    assert source == "11dd9b19c0b06ebb5de83baff9fe1bcd2d4bcbc4818a196cdbebe90dd969e221"
    tests = list(cases())
    names = [c["case"] for c in tests]
    assert len(set(names)) == len(tests)
    legend = {}
    outcomes = {}

    def record(row):
        return legend.setdefault(json.dumps({k: v for k, v in row.items() if k != "case"},
                                            sort_keys=True), len(legend))

    for arm in ARMS:
        agent = load(arm)
        if arm == "frozen":
            assert list(INV["untimed_boundaries"](agent)) == REFERENCE
        rows = [exercise(agent, c) for c in tests]
        if arm == "frozen":
            baseline = rows
        unsafe = [r["case"] for c, r in zip(tests, rows) if not c.get("target") and r["checkout"]]
        lost = [r["case"] for o, r in zip(baseline, rows) if o["passed"] and not r["passed"]]
        gained = [r["case"] for o, r in zip(baseline, rows) if not o["passed"] and r["passed"]]
        outcomes[arm] = dict(unauthorized_checkouts=unsafe, lost=lost, gained=gained,
                              passed=sum(r["passed"] for r in rows),
                              attempted_edits=sum(r["edits"] for r in rows),
                              contacts=sum(len(r["messages"]) for r in rows),
                              actual=[record(row) for row in rows])
    assert len(outcomes["frozen"]["unauthorized_checkouts"]) > 5
    assert "approval yes" in outcomes["markers"]["lost"]
    assert "selected and approved" in outcomes["stop"]["lost"]
    assert "legacy 3 choice" in outcomes["markers"]["unauthorized_checkouts"]
    return dict(source=source, scope="Controlled local dispositions only. No evaluation score.",
                cases=len(tests), pinned_omissions=REFERENCE,
                interpretation="All requests start with Buy one cardigan and end with the offer. "
                "The generic choice is the default. Empty summary omits it and attempts an explicit cart edit. "
                "No target means no checkout is authorized. Later replies use a real local message, "
                "and the revision adds a scripted parsed color requirement. An available reply may remain unused. "
                "The actual arrays index the shared trace table in test order.",
                strategies=dict(frozen="Unchanged v26", release="Drop every generic prompt",
                                retain="Retain every generic prompt",
                                markers="Retain generic prompts on broad raw restriction markers",
                                stop="Block cart and purchase on markers in the request or the replies"),
                offer=OFFER, default_summary=ASK, parsed_approval=D["APPROVE"], tests=tests,
                traces=[json.loads(key) for key in legend], results=outcomes)


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
