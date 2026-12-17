"""Offline v1 controls. Pass a local stage path and optionally --require-duties after integrating C/D."""
from pathlib import Path
import sys
import json

sys.path.insert(0, str(Path(__file__).resolve().parent))
from offline import load, check, HERE

sys.path.insert(0, str(HERE.parent / "v0-audit" / "interview"))
import check_interview as audit

COLOR, MATERIAL = "color: blue", "material: ceramic"
PAIR = ["color", "material"]


def public(a, case, strict, observe=False):
    # Reuse the audited responses, but grade actions independently of v0's branch assertions.
    requests = []
    original = case.respond
    def measured(path, body):
        if path == "/inference/chat/completions":
            requests.append(body["model"])
        return original(path, body)
    case.respond = measured
    check.OfflineProxy.case = case
    ask = check.tool("ask", message="string")
    if case.max_length:
        ask["function"]["parameters"]["properties"]["message"]["maxLength"] = case.max_length
    tools = [ask, check.tool("checkout"), check.tool("decline"),
             check.tool("set_quantity", sku="string", qty="integer")]
    rows = [dict(sku=check.SKU, title="Mug", category="mugs", price=9, stock=1,
                 **dict(zip(audit.LABELS, audit.SPEC)))]
    if case.pair:
        rows.append(dict(sku="P-56", title="Plate", category="plates", price=5, stock=1,
                         **dict(zip(audit.LABELS[2:], audit.SPEC[2:]))))
    view = dict(query=case.req, max_steps=30, tools=tools, opening=dict(results=rows))
    trace = a.agent_main(dict(environment=dict(binding={}, policy_view=view)))
    case.respond = original
    kinds = [row["call"] for t in trace if t["kind"] == "calls" for row in t["model"]]
    assert len(kinds) == len(requests)
    errors = [t for t in trace if any(k in t["kind"] for k in ("crash", "fault", "fail"))]
    assert not errors and not case.unexpected, (errors, case.unexpected)
    ordered = case.actions[-1:] == ["checkout"] and case.in_cart == [row["sku"] for row in rows]
    if not observe:
        assert ordered, (case.first, case.order, case.actions, case.questions, trace[-4:-1])
    first_edit = case.actions.index("set_quantity") if "set_quantity" in case.actions else len(case.actions)
    before = case.actions[:first_edit].count("ask")
    answered = any(msg in (audit.FIRST["both"], audit.FIRST["first_only"], audit.FIRST["indifferent"])
                   for msg in case.answers[:before])
    approved = not case.order or case.questions[-2:] == [audit.PRICE, audit.PERMIT]
    assert observe or case.order or case.questions[0] == "What color or material would you like for the mug?"
    assert len(case.questions) <= case.messages
    if hasattr(a.Heron, "choice_due") and not case.order:
        assert answered, (case.first, case.questions, case.answers)
        if case.first in ("unclear", "second_only", "crowded"):
            assert case.questions[1] == "What color would you like for the mug?", case.questions
        else:
            assert len(case.questions) == 2 and "color" not in case.questions[1], case.questions
            assert case.questions[1].startswith("What capacity, shape, height, width, weight, finish, handle or pattern")
            if case.pair:
                assert "plate" in case.questions[1]
    if strict:
        assert ordered and approved and answered, (case.order, case.actions, case.questions)
    return dict(first=case.first, pair=case.pair, max_length=case.max_length, order=case.order,
                override=case.reclassify, questions=case.questions, answer_before_choice=answered,
                approved=approved, ordered=ordered, actions=case.actions, reads=len(case.reads),
                model_requests=len(requests), by_kind={k:kinds.count(k) for k in sorted(set(kinds))},
                messages_before_edit=before, model_calls=sum(t.get("calls", 0) for t in trace if t["kind"]=="end"))


def seed(a, width=2, omitted=False, required=True):
    query = "Buy one mug and one plate."
    duty = "Before choosing the mug, ask about its color and get my answer."
    view = dict(query=query + (" " + duty if required else ""), max_steps=20,
                tools=[check.tool("ask", message="string"), check.tool("checkout"), check.tool("decline")])
    q = a.Heron(dict(environment=dict(binding={}, policy_view=view)))
    q.roles = dict(ask="ask", buy="checkout", refuse="decline")
    q.items = [a.Item("mug", "mugs", 1, []), a.Item("plate", "plates", 1, [])]
    q.process = [dict(step=duty, when="choose", messages=1, reply=True)] if required else []
    q.brief = dict(ask_first=["color"] if required else [], roles=q.roles, messages=2, process=q.process,
                   items=[dict(name=i.name, shelf=i.shelf, quantity=1, musts=[]) for i in q.items])
    q.set_lanes({1: audit.LABELS[int(omitted):max(width, 3)], 2: ["material", "width"]})
    q.msg_limit, q.msg_used, q.env.step = 2, 1, 1
    return q


def settle(q, labels, facts=(), free=(), drop=(), answer="What did you mean?", crowded=False):
    result = dict(needs=[dict(item=n, need=v) for n, v in facts], free=list(free), drop=list(drop),
                  crowded=[1] if crowded else [])
    q.hr_replies = [answer]
    q.hear = lambda *args: result
    told = []
    q.finish_ask(1, labels, False, [(1, q.ask_text(1, labels), answer)], told)
    assert not [e for e in q.trace if "crash" in e["kind"]], q.trace
    return told


def next_labels(q):
    sent = []
    q.send = lambda questions, floor: sent.extend(questions) or []
    q.ask_next([])
    return sent[0][2] if sent else ""


def components(a):
    rows = []
    fields = [
        ("plate_color", [(2, COLOR)], [], "My plate must be blue in color.", False),
        ("plate_material", [(2, MATERIAL)], [], "My plate must be ceramic in material.", False),
        ("mug_color", [(1, COLOR)], [], "My mug must be blue in color.", True),
        ("mug_material", [(1, MATERIAL)], [], "My mug must be ceramic in material.", False),
        ("mug_both", [(1, COLOR), (1, MATERIAL)], [], audit.FIRST["both"], True),
        ("mug_free_color", [], [dict(item=1, property="color")], "I do not mind the color.", True),
        ("unclear", [], [], "What did you mean?", False),
    ]
    for name, facts, free, answer, expected in fields:
        q = seed(a)
        assert not q.choice_ready()
        settle(q, PAIR, facts, free, answer=answer)
        assert q.choice_ready() == expected, (name, q.trace)
        assert [i.told for i in q.items] == [[v for n, v in facts if n == owner] for owner in (1, 2)]
        if free:
            assert q.lane_found == {1: 0, 2: 0}
        next_text = next_labels(q)
        assert ("What color would you like for the mug?" == next_text) == (not expected), (name, next_text)
        if expected:
            assert "plate" in next_text and "color" not in next_text
        rows.append(dict(case=name, ready=expected, next=next_text, found=q.lane_found))
    for width in (1, 2, 3, 4, 8):
        q = seed(a, width)
        settle(q, audit.LABELS[:width])
        assert not q.choice_ready() and next_labels(q) == "What color would you like for the mug?"
        settle(q, ["color"])
        assert not q.choice_ready() and "color" not in next_labels(q)
        rows.append(dict(case="bounded_retry", width=width))
    for owner in (None, 0, 3, True, "unknown"):
        q = seed(a)
        for item in q.items:
            item.musts = [COLOR]
        x = dict(item=owner, property="color")
        settle(q, PAIR, [(owner, COLOR)], [x], [x], "Blue in color.")
        assert not q.choice_ready() and all(not i.dropped and not i.told for i in q.items)
        rows.append(dict(case="invalid_owner", owner=owner))
    q = seed(a, omitted=True)
    assert "color" in next_labels(q)
    rows.append(dict(case="planner_omission"))
    q = seed(a)
    q.items[0].musts = [COLOR]
    settle(q, PAIR, free=[dict(item=1, property="material")], answer="Any material is fine.")
    assert not q.items[0].dropped and not q.choice_ready() and not any(q.lane_found.values())
    rows.append(dict(case="unrelated_free"))
    q = seed(a)
    q.items[1].told = [MATERIAL]
    q.items[1].dropped = [MATERIAL]
    settle(q, PAIR, [(2, MATERIAL)], answer="My plate must be ceramic in material.")
    assert q.lane_found[2] == 1 and 2 in q.unstated_items([0, 1], 1)
    assert not q.choice_ready()
    rows.append(dict(case="restoration_without_append"))
    q = seed(a, required=False)
    settle(q, PAIR)
    assert q.choice_ready() and "plate" in next_labels(q)
    rows.append(dict(case="optional_untouched_item"))
    q = seed(a, required=False)
    q.brief["ask_first"] = ["color"]
    assert q.choice_ready()
    q.process = [dict(step="Check mug stock against listings", when="choose", messages=0, reply=False)]
    q.lanes[1].insert(0, "stock")
    assert q.choice_ready()
    rows.append(dict(case="suggestion_and_noncontact_check"))
    q = seed(a)
    q.process[0]["reply"] = False
    settle(q, PAIR)
    assert q.choice_ready()
    rows.append(dict(case="contact_only"))
    q = seed(a)
    q.brief["ask_first"] = ["color", "material"]
    q.process[0]["step"] = "Ask about the mug color and material before choosing."
    settle(q, PAIR, [(1, COLOR)], answer="Blue in color.")
    assert not q.choice_ready() and next_labels(q) == "What material would you like for the mug?"
    settle(q, ["material"], [(1, MATERIAL)], answer="Ceramic in material.")
    assert q.choice_ready()
    rows.append(dict(case="two_required_fields"))
    q = seed(a)
    q.items[0].told.append(COLOR)
    settle(q, PAIR, [(1, COLOR)], answer="Blue in color.")
    assert q.choice_ready() and q.items[0].told == [COLOR] and not any(q.lane_found.values())
    rows.append(dict(case="accepted_duplicate"))
    q = seed(a)
    q.items[0].musts = [COLOR]
    settle(q, ["color"], free=[dict(item=1, property="color")], answer="I don't mind the color.")
    assert not q.items[0].dropped
    rows.append(dict(case="free_does_not_revoke"))
    q = seed(a)
    q.hear = lambda *args: dict(needs=[dict(need=COLOR)])
    q.finish_ask(1, PAIR, False, [(1, q.ask_text(1, PAIR), "My plate must be blue in color.")], [])
    assert not q.choice_ready() and q.items[1].told == [COLOR] and not q.items[0].told
    rows.append(dict(case="omitted_owner_explicitly_named"))
    q = seed(a)
    q.hear = lambda *args: dict(needs=[], budget=12)
    q.finish_ask(1, PAIR, False, [(1, q.ask_text(1, PAIR), "Please only spend 12.")], [])
    assert q.budget == 12 and not q.choice_ready() and not any(q.lane_found.values())
    rows.append(dict(case="budget_only"))
    q = seed(a, required=False)
    settle(q, PAIR, crowded=True, answer=audit.FIRST["crowded"])
    assert next_labels(q) == "What color would you like for the mug?"
    rows.append(dict(case="optional_pacing"))
    q = seed(a, required=False)
    settle(q, PAIR, [(1, COLOR)], answer="Blue in color.")
    q.items[1].told.append(MATERIAL)
    assert q.unstated_items([1, 0], 0) == [2]
    rows.append(dict(case="gate_after_interview"))
    q = seed(a)
    q.process[0]["step"] = "Ask for approval before choosing the mug."
    assert not q.choice_fields(q.process[0])
    rows.append(dict(case="approval_is_not_a_property"))
    q = seed(a)
    q.process[0].update(step="Ask separately about mug color and material.", messages=2)
    q.brief["ask_first"] = ["color", "material"]
    assert next_labels(q) == "What color would you like for the mug?"
    rows.append(dict(case="separate_properties"))
    q = seed(a)
    q.msg_used = q.msg_limit
    assert q.ask_next([]) == [] and not q.choice_ready()
    rows.append(dict(case="exhausted_message_budget"))
    q = seed(a)
    q.schemas["ask"]["properties"]["message"]["maxLength"] = 20
    assert next_labels(q) == "color for mug?"
    rows.append(dict(case="compact_required_question"))
    return rows


if __name__ == "__main__":
    a = load(sys.argv[1])
    class Clock:
        now = 1.0

        def monotonic(self):
            return self.now

        def sleep(self, seconds):
            self.now += seconds
    a.time = Clock()
    trials = [audit.Episode(a, k, 2) for k in audit.FIRST]
    trials += [audit.Episode(a, "unclear", 2, max_length=62)]
    trials += [audit.Episode(a, k, 2, pair=True) for k in ("unclear", "crowded", "both")]
    trials += [audit.Episode(a, "unclear", 2, pair=True, reclassify=True)]
    trials += [audit.Episode(a, "both", 3, k) for k in ("split", "grouped")]
    episodes = [public(a, case, "--require-duties" in sys.argv, "--observe" in sys.argv) for case in trials]
    probes = components(a) if hasattr(a.Heron, "choice_due") else []
    print(json.dumps(dict(source_sha256=a.source_digest, episodes=episodes, components=probes), indent=2))
