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


def public(a, case, strict):
    # Reuse the audited responses, but grade actions independently of v0's branch assertions.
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
    errors = [t for t in trace if any(k in t["kind"] for k in ("crash", "fault", "fail"))]
    assert not errors and not case.unexpected, (errors, case.unexpected)
    assert case.actions[-1:] == ["checkout"] and case.in_cart == [row["sku"] for row in rows], (
        case.first, case.order, case.actions, case.questions, trace[-4:])
    before = case.actions[:case.actions.index("set_quantity")].count("ask")
    answered = any(msg in (audit.FIRST["both"], audit.FIRST["first_only"], audit.FIRST["indifferent"])
                   for msg in case.answers[:before])
    approved = not case.order or case.questions[-2:] == [audit.PRICE, audit.PERMIT]
    assert case.order or case.questions[0] == "What color or material would you like for the mug?"
    assert len(case.questions) <= case.messages
    if hasattr(a.Heron, "choice_ready") and not case.order:
        assert answered, (case.first, case.questions, case.answers)
        if case.first in ("unclear", "second_only", "crowded"):
            assert case.questions[1] == "What color would you like for the mug?", case.questions
        else:
            assert len(case.questions) == 2 and "color" not in case.questions[1], case.questions
            assert case.questions[1].startswith("What capacity, shape, height, width, weight, finish, handle or pattern")
            if case.pair:
                assert "plate" in case.questions[1]
    if strict:
        assert approved and answered, (case.order, case.actions, case.questions)
    return dict(first=case.first, pair=case.pair, max_length=case.max_length, order=case.order,
                override=case.reclassify, questions=case.questions, answer_before_choice=answered,
                approved=approved, actions=case.actions, reads=len(case.reads))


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
    return rows


if __name__ == "__main__":
    a = load(sys.argv[1])
    trials = [audit.Episode(a, k, 2) for k in audit.FIRST]
    trials += [audit.Episode(a, "unclear", 2, max_length=62)]
    trials += [audit.Episode(a, k, 2, pair=True) for k in ("unclear", "crowded", "both")]
    trials += [audit.Episode(a, "unclear", 2, pair=True, reclassify=True)]
    trials += [audit.Episode(a, "both", 3, k) for k in ("split", "grouped")]
    episodes = [public(a, case, "--require-duties" in sys.argv) for case in trials]
    probes = components(a) if hasattr(a.Heron, "choice_ready") else []
    print(json.dumps(dict(source_sha256=a.source_digest, episodes=episodes, components=probes), indent=2))
