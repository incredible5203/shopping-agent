"""Audit the inherited store rows changed by the directional pair in v50."""
import argparse
import csv
import io
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
import lzma
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import panels50 as panel
from pin50 import BASE, HERE, ROOT, SHA, approved, digest, source

GROUPS = {"stores": (69, 24), "transfer": (39, 33), "schedules": (32, 8),
          "approval-stores": (46, 23)}
LEDGER = HERE / "suite50-differences.json.xz"
CHANGES = HERE / "suite50-changes.csv"
REVIEWED = "5975890e099fc0e8d1f9470bdb9e11fc4c79efc795718e143c207175007180c4"


def fingerprint(data):
    return digest(json.dumps(data, sort_keys=True).encode())


def capture(original, log):
    """Observe the original driver without supplying a model response or an action."""
    def record(*args, **kwargs):
        assert not kwargs.get("wrap") and kwargs["keep"]
        cls = kwargs["module"].Loom
        close, split, move = cls.closing_pair, cls.split_ends, cls.first_moves
        events = []
        def monitor(post, result, clock):
            def call(path, body):
                key = fingerprint(body)
                answer = post(path, body)
                events.append([path, key, fingerprint([answer.data, answer.error])])
                return answer
            return call

        def closing_pair(self, buy, leave):
            names = (buy, leave)
            data = dict(names=names, descriptions={
                t["function"]["name"]: t["function"].get("description")
                for t in self.tools if t["function"]["name"] in names},
                schemas={n: self.schemas[n] for n in names if n in self.schemas},
                roles=dict(self.roles), args=[self.brief.get(k) for k in ("buy_args", "refuse_args")],
                inputs=fingerprint([self.request, self.tools, self.brief]))
            found = close(self, buy, leave)
            events.append(["closing_pair", data, found, getattr(self, "recheck_due", False)])
            return found

        def split_ends(self, brief):
            value = split(self, brief)
            rejected = sorted(self.unassigned_end)
            events.append(["split_ends", dict(self.roles), rejected,
                           all(self.roles.get(k) in rejected for k in ("buy", "refuse"))])
            return value

        def first_moves(self):
            events.append(["first_moves"])
            return move(self)

        with patch.object(cls, "closing_pair", closing_pair), patch.object(cls, "split_ends", split_ends), \
                patch.object(cls, "first_moves", first_moves):
            r = original(*args, **kwargs, wrap=monitor)
        actions = [(e["tool"], e["args"]) for e in r["log"]]
        assert not r["crashes"]
        first = next((e for e in r["log"] if not e["error"]), None)
        log.append(dict(case=r["scenario"], mode=r["stub"], events=events,
                        actions=fingerprint(actions)[:20], first=first, final=r["final"]))
        return r
    return record


def without_directional_phrases():
    """Remove only D from the installed candidate, retaining all safety gates."""
    code = source("agent.py")
    begin = code.index("          if re.fullmatch('(?:finish|end) the (?:session|task) by ordering")
    stop = code.index("          elif re.fullmatch(order,desc):", begin)
    assert code[begin:stop].count("extra=True") == 2
    return code[:begin] + code[stop:].replace("          elif re.fullmatch(order,desc):",
                                              "          if re.fullmatch(order,desc):", 1)


def play(arm, directory):
    frozen = panel.frozen
    if arm == "minus_D":
        code = without_directional_phrases()
    else:
        code = source("agent.py") if arm == SHA else frozen.source("agent_v49.py")
        assert digest(code.encode()) == arm and (arm == BASE or code == approved())
    frozen.init(code, directory)
    frozen.old.old.init(code, directory)
    h = sys.modules["harness"]
    result = {}
    for key, (size, _) in GROUPS.items():
        seen = []
        with patch.object(h, "run_one", capture(h.run_one, seen)):
            rows = json.loads(json.dumps(frozen.panel(key)))
        # The eight fresh-module pilots precede the reused-module schedules.
        assert len(rows) == size and len(seen) == size + (8 if key == "schedules" else 0)
        seen = json.loads(json.dumps(seen[-size:]))
        for row, trace in zip(rows, seen):
            assert all(row[k] == trace[k] for k in ("case", "mode", "actions"))
        result[key] = (rows, seen)
        print(arm[:8], key, len(rows), flush=True)
    return result


def witness(trace):
    node = dict(trace)
    first = trace["first"]
    if first:
        node["first"] = {k: first[k] for k in ("step", "tool", "args", "error")}
        node["first"]["observation_sha256"] = fingerprint(first["observation"])
    return node


def verify_change(row):
    """Determine the first different event and check the exact inputs and guard."""
    a, b = row["before"], row["after"]
    u, v = row["v49"], row["v50"]
    for answer, trace in ((a, u), (b, v)):
        assert all(answer[k] == trace[k] for k in ("case", "mode", "actions"))
        assert sum(e[0] == "/inference/chat/completions" for e in trace["events"]) == int(answer["calls"])
        assert sum(e[0] == "/environment/call" for e in trace["events"]) == int(answer["steps"])
        final = trace["final"] or {}
        assert (final.get("decision", "open"), final.get("lines", {}), str(final.get("total", ""))) == (
            answer["end"], json.loads(answer["lines"]), answer["amount"])
    assert {k: a.get(k) for k in ("steps", "grade", "end", "reason")} == dict(
        steps="0", grade="0", end="open", reason="episode still open")
    assert a["actions"] == fingerprint([])[:20] and not u["first"] and not u["final"]
    assert int(b["steps"]) > 0 and b["grade"] in ("0", "1")
    assert b["end"] != "order" or b["grade"] == "1"
    for k in ("case", "mode", "arm", "contract", "pos", "order", "equals_isolated",
              "rule", "question", "reply", "false_citation"):
        assert a.get(k) == b.get(k)
    x, y = u["events"], v["events"]
    i = next(j for j, (left, right) in enumerate(zip(x, y)) if left != right)
    assert i == int(a["calls"]) and i in (2, 3) and len(x) == i + 2
    assert all(t[0] == "/inference/chat/completions" for t in x[:i])
    assert x[i][:2] == y[i][:2] and x[i][0] == "closing_pair"
    inputs = x[i][1]
    buy, leave = inputs["names"]
    roles = inputs["roles"]
    assert buy != leave and [roles["buy"], roles["refuse"]] == [buy, leave]
    assert not any(inputs["args"])
    assert inputs["schemas"] == {name: dict(type="object", required=[], properties={}, additionalProperties=False)
                                 for name in (buy, leave)}
    assert tuple(inputs["descriptions"][name] for name in (buy, leave)) in {
        ("Finish the task by ordering the basket.", "Finish the task without an order."),
        ("End the session by ordering the cart.", "End the session without an order.")}
    assert x[i][2:] == [{}, False] and y[i][2:] == [dict(buy=buy, refuse=leave), True]
    assert x[i + 1] == ["split_ends", roles, sorted([buy, leave]), True]
    assert y[i + 1] == ["split_ends", roles, [], False] and y[i + 2] == ["first_moves"]
    first = v["first"]
    assert first["step"] == 1 and not first["error"] and first["tool"] in (roles["search"], leave)
    return "search" if first["tool"] == roles["search"] else "decline"


def summarize(records):
    starts = [verify_change(r) for r in records]
    return dict(changed=len(records), search_first=starts.count("search"), decline_first=starts.count("decline"),
                **{name: sum((r["after"]["end"], r["after"]["grade"]) == (end, grade) for r in records)
                   for name, end, grade in (("correct_order", "order", "1"), ("correct_decline", "decline", "1"),
                                            ("failed_decline", "decline", "0"), ("open", "open", "0"))})


def report(before, after, ablation):
    control = panel.baseline()
    assert before.keys() == after.keys() == ablation.keys() == GROUPS.keys()
    groups = {}
    for key, (size, count) in GROUPS.items():
        a, u = before[key]
        b, v = after[key]
        assert a == control[key] and len(a) == len(b) == len(u) == len(v) == size
        assert before[key] == ablation[key], key
        records = []
        for i in range(size):
            if a[i] == b[i]:
                assert u[i] == v[i]
                continue
            records.append(dict(index=i, before=a[i], after=b[i], v49=witness(u[i]), v50=witness(v[i])))
        assert len(records) == count
        groups[key] = dict(rows=size, v49_sha256=fingerprint(before[key]), minus_D_sha256=fingerprint(ablation[key]),
                           v50_sha256=fingerprint(after[key]), counts=summarize(records), records=records)
    return dict(v49=BASE, v50=SHA, minus_D=digest(without_directional_phrases().encode()), groups=groups)


def changes(audit):
    """Readable index, using the zero-based row numbers of frozen v49."""
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow("group index case mode contract first_change old_pair new_buy new_refuse first_tool first_args "
                    "old_grade grade old_end end reason steps contacts old_calls calls old_stub_cost stub_cost "
                    "old_sim_seconds sim_seconds amount lines vetoes events action_digest".split())
    for name in GROUPS:
        for record in audit["groups"][name]["records"]:
            a, b = record["before"], record["after"]
            after = record["v50"]
            first = after["first"]
            pair = after["events"][int(a["calls"])][2]
            writer.writerow([name, record["index"], a["case"], a["mode"], a.get("contract", ""),
                             "Request.closing_pair", "{}", pair["buy"], pair["refuse"], first["tool"],
                             json.dumps(first["args"], sort_keys=True), a["grade"], b["grade"], a["end"], b["end"],
                             b["reason"], b["steps"], b["contacts"], a["calls"], b["calls"], a["cost"], b["cost"],
                             a["seconds"], b["seconds"], b["amount"], b["lines"], b["vetoes"], b["events"], b["actions"]])
    return stream.getvalue().encode()


def apply(control):
    """Authorize only the paired and reviewed differences. All other rows are fixed."""
    raw = lzma.decompress(LEDGER.read_bytes())
    assert digest(raw) == REVIEWED
    audit = json.loads(raw)
    assert audit["v49"] == BASE and audit["v50"] == SHA and audit["groups"].keys() == GROUPS.keys()
    assert CHANGES.read_bytes() == changes(audit)
    out, all_records = dict(control), []
    for key, (size, count) in GROUPS.items():
        block = audit["groups"][key]
        assert block["rows"] == len(control[key]) == size and block["v49_sha256"] == block["minus_D_sha256"]
        records = block["records"]
        assert len(records) == len(set(r["index"] for r in records)) == count
        assert summarize(records) == block["counts"]
        out[key] = list(control[key])
        for record in records:
            i = record["index"]
            assert 0 <= i < size and control[key][i] == record["before"]
            out[key][i] = record["after"]
        all_records.extend(records)
    assert summarize(all_records) == dict(changed=88, search_first=76, decline_first=12,
                                          correct_order=19, correct_decline=13, failed_decline=55, open=1)
    return out


if __name__ == "__main__":
    assert __debug__ and Path.cwd() == ROOT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    # Do not let the oldest simulator imports or mocks carry over between arms.
    with ProcessPoolExecutor(3) as pool:
        evidence = report(*pool.map(play, (BASE, SHA, "minus_D"), [args.lab.resolve()] * 3))
    raw = json.dumps(evidence, sort_keys=True).encode()
    assert digest(raw) == REVIEWED
    if args.record:
        LEDGER.write_bytes(lzma.compress(raw))
        CHANGES.write_bytes(changes(evidence))
    assert raw == lzma.decompress(LEDGER.read_bytes())
    apply(panel.baseline())
    for name, item in evidence["groups"].items():
        print(name, item["counts"])
