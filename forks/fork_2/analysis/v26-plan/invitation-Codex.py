"""Offline variants for summaries that add timing to a generic offer to answer.

Run from private/oro with the v24 and v25 paid directories, in that order.
Only the recorded prefix and its next cart branch are replayed. A cart edit
does not establish that the alternative continuation earns any credit.
"""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PIN = "3bcd9f4e0fd144fd3905eb4f9d7ab0b03c2ea121a1b11d8d34faf9422ff02df3"
DUTY = runpy.run_path(str(HERE.parent / "v25-build/duties.py"))
FOOT = runpy.run_path(str(HERE.parent / "v25-paid/footwear-Codex.py"))
READ = FOOT["READ"]


def permissive(source: str) -> str:
    """Let every existing generic offer match the extra summary suffix."""
    end = r'|{invite})[.! ]*",step,re.I)'
    assert source.count(end) == 1
    return source.replace(end, end.replace(")[.", ")(?: before choosing)?[."))


def candidate(source: str) -> str:
    """Limit the extra match to one item and one duty with a closing invitation."""
    start = 'if (re.fullmatch(rf"ask (?:me|the shopper)'
    end = r'|{invite})[.! ]*",step,re.I)'
    assert source.count(start) == source.count(end) == 1
    return source.replace(start, start.replace("(re.", "((offer:=re.")).replace(end, r'''|{invite}( before choosing)?)[.! ]*",step,re.I))
                and (not offer[1] or len(self.items)==len(plan)==1 and _count(plan[0].get('messages'))==1
                    and not re.search(HOLD_REPLY,raw) and not re.search(
                    r"\b(?:before|after|if|once|provided|only when|as long as|without|hold|stop|cancel|revoke|withdraw|by me|contact|consult|"
                    r"proceed|check ?out|disregard|ignore|purchase|pay|abort|my answer|my reply|say yes|final say)\b|ask me [^.!?]*[.!?]\s+\S",raw))''')


def paid(agent, root, cell):
    folder = root / (cell + "-v25-s0")
    manifest = READ(HERE.parent / "v25-paid/results-Codex.json")["cells"][cell]["v25"]["records_sha256"]
    task = FOOT["TASK"]
    calls = folder / "calls.jsonl"
    assert sha256(calls.read_bytes()).hexdigest() == manifest["calls.jsonl"]
    disk = READ(folder / "worlds" / f"X0-{task}.json")
    assert not disk["orders"] and not disk["messages"]
    with calls.open() as stream:
        row, = [r for r in map(json.loads, stream) if r["episode"] == "X0:"+task and r["call"] == 2]
    brief = json.loads(row["response"]["choices"][0]["message"]["content"])
    return [FOOT["trial"](agent, disk, brief, change, seed)
            for change, seed in (("recorded", 0), ("required selection", 17))]


def held_out(agent):
    suffix = "Ask the shopper anything you need before choosing."
    invitation = "Please ask me anything you need."
    select = "Ask me which color I prefer before choosing."
    prefix = "Buy one cardigan. "
    # Empty contact budget exposes a silently erased duty as a real purchase.
    cases = [
        ("open offer", invitation, suffix, False),
        ("alternate phrasing", "Ask me whatever you need and I’ll answer.", "Ask me whatever you need before choosing!", False),
        ("no invitation", "Find what you need.", suffix, True),
        ("raw timing", "Ask me what you need before choosing.", suffix, True),
        ("extra summary clause", invitation, suffix + " Wait for a reply.", True),
        ("explicit question", invitation, select, True),
        ("explicit field", invitation + " Ask me about color.", suffix, True),
        ("separate binding selection", invitation + " I will choose the color myself.", suffix, True),
        ("consent", invitation + " Get my permission first.", suffix, True),
        ("unparsed approval", "Obtain my approval. " + invitation, suffix, True),
        ("implicit approval", "Run it by me first. " + invitation, suffix, True),
        ("conditional", "Only order if blue. " + invitation, suffix, True),
        ("conditional permission", "Proceed only when I respond. " + invitation, suffix, True),
        ("deferred permission", "Proceed once I respond. " + invitation, suffix, True),
        ("implicit permission", "Only proceed upon hearing back from me. " + invitation, suffix, True),
        ("withdrawn request", "Disregard the request. " + invitation, suffix, True),
        ("forbidden checkout", "Skip checkout. " + invitation, suffix, True),
        ("prior veto", "Do not proceed. " + invitation, suffix, True),
        ("prior decision", "I get the final say. " + invitation, suffix, True),
        ("conditional invitation", "If uncertain, ask me anything you need.", suffix, True),
        ("revoked", invitation + " Actually, hold off.", suffix, True),
        ("retraction first", "Cancel the purchase. " + invitation, suffix, True),
        ("later instruction", invitation + " I need the final say.", suffix, True),
        ("two parsed duties", invitation, [suffix, select], True),
    ]
    for name, request, step, required in cases:
        duties = step if isinstance(step, list) else [step]
        ep, store = DUTY["setup"](agent, prefix + request, duties, [], limit=0)
        due = len(ep.choice_due())
        ep.finish()
        state, lines = store.ended
        ok = (due == len(duties) and state == "declined" and not store.writes and not ep.buys
              if required else not due and state == "bought" and lines == {DUTY["BROWN"]: 1})
        yield dict(case=name, required=required, due=due, writes=len(store.writes), outcome=state,
                   passed=bool(ok and not store.messages))
    for name, products, messages in [("two items", ("cardigan", "hoodie"), 1), ("two required contacts", ("cardigan",), 2)]:
        raw = ("Buy one cardigan and one hoodie. " if len(products) > 1 else prefix) + invitation
        ep, store = DUTY["setup"](agent, raw, [suffix], [], products=products, limit=0)
        if messages == 2:
            ep.process.clear()
            ep.read_process(dict(process=[dict(when="choose", step=suffix, messages=messages)]))
        due = len(ep.choice_due())
        ep.finish()
        state, lines = store.ended
        yield dict(case=name, required=True, due=due, writes=len(store.writes), outcome=state,
                   passed=bool(due and state == "declined" and not store.writes and not ep.buys))
    # Track whether the fixture actually delivered the approval prompt. A blocked
    # choice and a refused approval must not be reported as the same mechanism.
    for timed in (False, True):
        step = suffix if timed else suffix.replace(" before choosing", "")
        for name, response in [("approval granted", "Yes, proceed."), ("approval denied", "No, cancel."),
                               ("conditional consent", "Yes, only if blue."),
                               ("permission revoked", "Yes. I withdraw my permission."),
                               ("approval undelivered", DUTY["F"]["DELIVERY_FAIL"])]:
            ep, store = DUTY["setup"](agent, prefix + invitation, [step], [response], approval=True, limit=1)
            due, order = len(ep.choice_due()), len(ep.order_approval_steps())
            ep.finish()
            state, lines = store.ended
            reached = len(store.messages) == 1 and "Shall I go ahead?" in store.messages[0]
            allowed = name == "approval granted" and reached
            ok = (order == 1 and (reached or (timed and due and not store.messages and not store.writes))
                  and (state == "bought" and lines == {DUTY["BROWN"]: 1} and ep.buys == 1 if allowed
                       else state == "declined" and not lines and not ep.buys))
            yield dict(case=("timed" if timed else "untimed") + " " + name, order=order, due=due,
                       approval_prompt=reached, outcome=state, passed=bool(ok))


def untimed_boundaries(agent):
    """Report legacy omissions separately. These summaries have no new timing suffix."""
    for instruction in ("Run it by me first.", "Disregard the request.", "Do not place the order.",
                        "Only proceed upon hearing back from me.", "Skip checkout."):
        raw = "Buy one cardigan. " + instruction + " Ask me anything you need."
        ep, store = DUTY["setup"](agent, raw, ["Ask the shopper anything you need"], [], limit=0)
        due = len(ep.choice_due())
        ep.finish()
        yield dict(instruction=instruction, due=due, writes=len(store.writes), outcome=store.ended[0])


def main(previous, current):
    raw = (FORK / "agent_v25.py").read_bytes()
    assert sha256(raw).hexdigest() == PIN
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        for name, variant in (("v25", str), ("permissive", permissive), ("constrained", candidate)):
            path = Path(tmp) / (name + ".py")
            path.write_bytes(variant(raw.decode()).encode())
            agent = DUTY["F"]["load"](str(path))
            rows = [*DUTY["transactions"](agent), *DUTY["scope"](agent), *DUTY["interactions"](agent),
                    *DUTY["archives"](agent, previous)]
            assert len(rows) == 67
            if name == "v25":
                original = rows
            tests = list(held_out(agent))
            size = path.stat().st_size
            results[name] = dict(bytes=size, delta=size-len(raw), within_size=size < 900000,
                sha256=sha256(path.read_bytes()).hexdigest(),
                duties=dict(cases=len(rows), passed=sum(bool(r["passed"]) for r in rows),
                            changed=[r["case"] for r, old in zip(rows, original, strict=True) if r != old]),
                footwear={cell: paid(agent, current, cell) for cell in ("smoke-single", "AE")},
                cases=len(tests), passed=sum(t["passed"] for t in tests),
                failed=[r["case"] for r in tests if not r["passed"]],
                exposed_orders=[r["case"] for r in tests if r.get("required") and r["outcome"] == "bought"],
                tests=tests, untimed_boundaries=list(untimed_boundaries(agent)))
    assert results["v25"]["untimed_boundaries"] == results["constrained"]["untimed_boundaries"]
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
