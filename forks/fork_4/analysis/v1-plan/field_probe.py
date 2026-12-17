"""Planning diagnostic only. Seed a two-item interview immediately after the first send."""
import json
from pathlib import Path
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "v0" / "probes"))
import check

QUERY = ("Buy one mug and one plate. Ask about the color of the mug before choosing. "
         "You may send two messages.")
QUESTION = "What color or material would you like for the mug?"
LANES = {1: ["color", "material", "shape"], 2: ["material", "width"]}
COLOR, MATERIAL = "color: blue", "material: ceramic"


class Reader:
    def __init__(self, agent, answer, facts, free):
        self.agent, self.answer = agent, answer
        self.result = dict(needs=[dict(item=n, need=need) for n, need in facts],
                           free=free, crowded=[], drop=[])
        self.reads = 0

    def respond(self, path, body):
        assert path == "/inference/chat/completions"
        prompt = body["messages"][0]["content"]
        if isinstance(prompt, list):
            prompt = " ".join(block["text"] for block in prompt)
        assert prompt.startswith(self.agent.HEAR) and self.answer in prompt and QUESTION in prompt
        self.reads += 1
        data = dict(choices=[dict(message=dict(content=json.dumps(self.result)))], usage=dict(cost=0.0005))
        return SimpleNamespace(data=data, error=None)


def record(agent, case, answer, facts=(), free=()):
    reader = Reader(agent, answer, facts, list(free))
    check.OfflineProxy.case = reader
    view = dict(query=QUERY, max_steps=10, tools=[check.tool("ask", message="string"),
                check.tool("checkout"), check.tool("decline")])
    q = agent.Heron(dict(environment=dict(binding={}, policy_view=view)))
    q.roles = dict(ask="ask", buy="checkout", refuse="decline")
    q.items = [agent.Item("mug", "mugs", 1, []), agent.Item("plate", "plates", 1, [])]
    q.brief = dict(ask_first=["color"], roles=q.roles, messages=2,
                   items=[dict(name=i.name, shelf=i.shelf, quantity=1, musts=[]) for i in q.items])
    q.set_lanes({n: list(labels) for n, labels in LANES.items()})
    q.msg_limit, q.msg_used, q.env.step = 2, 1, 1
    q.finish_ask(1, LANES[1][:2], False, [(1, QUESTION, answer)], [])
    pick = q.next_ask(q.lanes, q.lane_found, q.lane_spent, q.lane_used)
    assert reader.reads and not any("crash" in r["kind"] or "fail" in r["kind"] for r in q.trace)
    assert [i.told for i in q.items] == [[v for item, v in facts if item == n] for n in (1, 2)]
    assert q.hv_heard.get("free") == list(free)
    assert q.hw_answered == 1 and not q.lane_used[2] and q.lane_spent == {1: 1, 2: 0}
    assert q.lane_found == {n: int(bool(q.items[n-1].told)) for n in (1, 2)}
    # Pinned v0 observations, not v1 success criteria. Used is a scheduling flag.
    first_hit = any(need == COLOR for _, need in facts)
    assert q.lane_used[1] == ({"color"} if first_hit else {"color", "material"})
    expected = (1, ["shape", "material"] if first_hit else ["shape"]) if q.items[1].told else (2, LANES[2])
    assert pick == expected
    return dict(case=case, answer=answer, reader_calls=reader.reads, free_before_pop=q.hv_heard["free"],
                mug_told=q.items[0].told, plate_told=q.items[1].told, mug_used=sorted(q.lane_used[1]),
                lane_found=q.lane_found, hw_answered=q.hw_answered,
                hv_lists_unclear=bool(getattr(q, "hv_lists_unclear", False)), next_ask=pick)


if __name__ == "__main__":
    assert __debug__
    a = check.load_copy()
    cases = [
        record(a, "plate_color", "My plate must be blue in color.", [(2, COLOR)]),
        record(a, "plate_material", "My plate must be ceramic in material.", [(2, MATERIAL)]),
        record(a, "mug_color", "My mug must be blue in color.", [(1, COLOR)]),
        record(a, "mug_material", "My mug must be ceramic in material.", [(1, MATERIAL)]),
        record(a, "mug_both", "I want blue for color and ceramic for material.", [(1, COLOR), (1, MATERIAL)]),
        record(a, "mug_free_color", "I do not mind the color.", free=[dict(item=1, property="color")]),
        record(a, "unclear", "What did you mean?"),
    ]
    print(json.dumps(dict(source_sha256=check.SHA256, entry="seeded finish_ask() then next_ask() only",
                          query=QUERY, question=QUESTION, lanes=LANES, cases=cases), indent=2))
