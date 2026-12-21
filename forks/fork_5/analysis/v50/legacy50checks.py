"""Audit unchanged controls, relocation of pinned paths and the source comparison."""
from collections import Counter
import json
import lzma

import build50 as b
from legacy50delta import CHANGES
import legacy50tail as tail

PATHS = ("paths36", "paths37", "paths38")


def digest(value):
    return {'records': len(value), 'digest': b.sha(b.encode(value).encode())}


def paths(control, rows, observed):
    # Derive the required event lines from the v49 records. No current
    # observation supplies a replacement expectation for earlier behavior.
    frozen = b.HERE.parent / "v49-plan/locations.json.xz"
    data = json.loads(lzma.decompress(frozen.read_bytes()))
    assert set(data) == set(PATHS)
    old = b.prior.source("agent_v49.py").splitlines()
    current = b.source("agent.py").splitlines()
    assert "getattr(self,'extended_end',False)" in current[2154]
    counts = Counter()
    for k in PATHS:
        ref = data[k][b.prior.FINAL]
        assert digest(ref) == control[k]["actual"]
        counts["cases"] += len(ref)
        for visit in ref.values():
            for method, event in visit["events"].items():
                lines = []
                for n in event["lines"]:
                    # No archived event is inside either modified role parser.
                    assert n <= 2310 or n >= 3573
                    shift = 0 if n < 2155 else 9 if n <= 2310 else 53
                    assert old[n - 1].lstrip() == current[n + shift - 1].lstrip(), (method, n)
                    counts[shift] += 1
                    if n == 2155:
                        assert method == "Runtime.dispatch_issue"
                        # The new guard is evaluated immediately before the old silent order check.
                        lines.append(2155)
                        counts["guard"] += 1
                    lines.append(n + shift)
                event["lines"] = lines
        if observed is not None:
            assert ref == observed[k], k
        assert digest(ref) == rows[k]["actual"]
        assert rows[k]["expected"] == control[k]["expected"] and not rows[k]["equal"]
    assert dict(counts) == {"cases": 54, 0: 132, 9: 1146, 53: 957, "guard": 13}


def check(rows, observed=None):
    rejected()
    control = b.prior.read("agent-tests.json")["groups"]
    assert control == b.prior.read("dist-tests.json")["groups"]
    assert rows.keys() == control.keys() and len(rows) == 243
    ordinary = rows.keys() - {"compare", "history"}
    different = {k for k in ordinary if not rows[k]["equal"]}
    normalized = {k for k in ordinary if rows[k].get("normalized")}
    previous = {k for k in ordinary if not control[k]["equal"]}
    assert different == previous | CHANGES and len(different) == 14
    assert normalized == {k for k in ordinary if control[k].get("normalized")} - {"traces", "witness"}
    assert len(normalized) == 17
    assert rows["evidence37"]["assertion"] == ["XPSO", "extra37", "decimal/yes/0/4/one/revise"]
    for k in CHANGES:
        c = control[k]
        ref = c["expected"] if k in ("traces", "witness") else dict(records=c["records"],digest=c["digest"])
        assert rows[k]["expected"] == ref and rows[k]["review"]
        if observed is not None:
            assert digest(observed[k]) == rows[k]["actual"]
    for k in ordinary - set(PATHS) - CHANGES:
        if k in normalized:
            # The original driver has compared all non-coordinate fields.
            assert rows[k]["equal"] and rows[k]["expected"] == control[k]["expected"]
            assert rows[k]["actual"]["records"] == control[k]["actual"]["records"]
        else:
            assert rows[k] == control[k], k
    if observed is not None:
        assert set(observed) == set(PATHS) | CHANGES, sorted(observed)
    paths(control, rows, observed)
    history = rows["history"]
    assert history["verified"] and history["records"] == 32
    assert history["checks"] == control["history"]["checks"]
    assert history["checks"]["strict_failures"] == ["earlier", "edges", "panel"]
    # Predicted before the physical history jobs completed, with all 596 trace
    # positions relocated and the two archived assertion records retained.
    assert not history["strict"]
    assert history["digest"] == "16999bd8383c9182012acc4566afc4c29c1a3a26d43b6a3c9258a918d9e8b589"
    assert history["unmatched"] == tail.strict_failure(history["unmatched"])
    separate = history["independent"]
    assert separate["matched"] == 34
    assert separate["digest"] == "e7171449bc26a0a9dc9bb9d80bc3f8041de40b658947e3b9916f7d5b84db7418"
    assert separate["unmatched"] == dict(unmatched=True,file='independent.py',line=90,fn='mixed_offer',reason='')
    continued = history["continuation"]
    later = continued["later"]
    tail.difference(later["candidate"], later["control"])
    assert later["cases"] == 222 and continued["aliases"] == 18 and continued["unchanged"] == 12
    assert continued["decisions"] == 1079 and continued["predicates"] == 64
    report = rows["compare"]
    assert report["control"] == b.predecessor() and report["trial"] == b.FINAL
    assert report["sha256"] == b.SHA and report["bytes"] == b.SIZE
    assert report["changed"] == b.CHANGED and report["reachable"] == 1138 and not report["new_matches"]
    audit = b.prior.read("audit.json")
    assert report["peers"] == audit["peers"]
    assert report["inventory"] == b.sha(b.encode(sorted(r["sha256"] for r in audit["comparisons"])).encode())
    # Both physical replays agreed on all 243 records after the checks above.
    assert digest(rows)["digest"] == "604275788464cac3ef7e3f44b92cb2d08708e1cfebb2a625291405a51b4f21e9"


def rejected():
    """The first trial lost two working exits. Keep its regression record separate."""
    name = "legacy50-rejected.json"
    assert b.sha((b.HERE / name).read_bytes()) == "1ac50e8628c8ff5040dc01f13a48aa0289a308f76c5c4cf73934a0ae1582bc5b"
    report = b.read(name)
    plan = b.read("../v50-race60/static.json")["sizes"]
    assert plan[b.FINAL] == [report["bytes"],report["source"]]
    assert report["source"] != b.SHA and report["base"] == b.prior.SHA
    assert report["physical_groups"] == 243 and len(report["strict_differences"]) == 14
    assert set(report["review"]) == {"earlier","joined","probes","shops","traces"}
    assert report["review"]["probes"]["review"]["result"]["passed"] is False
    for case, outcome in (("contract/named-claim","leave"),("exit/alone","pay")):
        row = report["cases"][case]
        assert row["control"]["outcome"] == outcome and row["control"]["end"]
        assert row["candidate"]["outcome"] == "open" and not row["candidate"]["end"]
    return report
