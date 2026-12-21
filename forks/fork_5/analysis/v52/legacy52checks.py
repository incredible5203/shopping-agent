"""Check historical changes against frozen v51 before accepting either independent run."""
from collections import Counter
from copy import deepcopy

import build52 as b
from legacy50delta import CHANGES
from legacy50checks import digest
import legacy50tail as history

PATHS = {"paths36", "paths37", "paths38"}
LOCATIONS = PATHS | {"traces", "witness"}


def coordinates(control, observed):
    # JLKU inserts ten lines in note_changes. All previously recorded
    # positions must still point to exactly the same expressions.
    old = b.prior.source("agent_v51.py").splitlines()
    current = b.source("agent.py").splitlines()
    assert old[:4403] == current[:4403] and old[4403:] == current[4413:]
    assert current[4403].strip() == "if len(wanted['drop'])==1:"
    counts = Counter()
    for k in sorted(LOCATIONS):
        data = deepcopy(observed[k])
        for row in data.values():
            for method, event in row["events"].items():
                prior = []
                for n in event["lines"]:
                    assert n < 4404 or n >= 4414, (k,method,n)
                    delta = 10 if n >= 4414 else 0
                    assert old[n-delta-1] == current[n-1], (k,method,n)
                    counts[(k,delta)] += 1
                    prior.append(n-delta)
                event["lines"] = prior
        assert digest(data) == control[k]["actual"], k
    assert {k:(counts[k,0],counts[k,10]) for k in LOCATIONS} == {
        "paths36": (1313,279), "paths37": (0,292), "paths38": (0,364),
        "traces": (3014,2583), "witness": (593,392)}


def check(rows, observed=None):
    control = b.prior.read("agent-tests.json")["groups"]
    assert control == b.prior.read("dist-tests.json")["groups"]
    assert digest(control)["digest"] == "f0218edc7688f2ff324fe00818c413845b0a4edffed50e85298b60a9c2293893"
    assert rows.keys() == control.keys() and len(rows) == 243
    ordinary = rows.keys() - {"compare", "history"}
    different = {k for k in ordinary if not rows[k]["equal"]}
    normalized = {k for k in ordinary if rows[k].get("normalized")}
    assert different == {k for k in ordinary if not control[k]["equal"]} and len(different) == 14
    assert normalized == {k for k in ordinary if control[k].get("normalized")} and len(normalized) == 17
    assert rows["evidence37"]["assertion"] == ["XPSO", "extra37", "decimal/yes/0/4/one/revise"]
    for k in ordinary:
        current, previous = rows[k], control[k]
        if k in normalized or k in LOCATIONS:
            assert current["expected"] == previous["expected"]
            assert current["actual"]["records"] == previous["actual"]["records"]
            assert current["equal"] == previous["equal"] == (k in normalized)
            if k in CHANGES:
                assert current["review"] == previous["review"]
        else:
            assert current == previous, k
    if observed is not None:
        assert set(observed) == PATHS | CHANGES, sorted(observed)
        for k,r in observed.items():
            assert digest(r) == rows[k]["actual"], k
        coordinates(control, observed)

    nested = rows["history"]
    assert nested["verified"] and nested["records"] == 32 and not nested["strict"]
    assert nested["checks"] == control["history"]["checks"]
    assert nested["checks"]["strict_failures"] == ["earlier","edges","panel"]
    # Predicted by changing only the source pin and moving 422 of the 596 trace positions.
    assert nested["digest"] == "23de9d87392a60116cea2dcb53b2f77334e0c4257c83a21f5fd1f8562b781225"
    assert nested["unmatched"] == history.strict_failure(nested["unmatched"])
    assert nested["independent"] == control["history"]["independent"]
    continued = nested["continuation"]
    history.difference(continued["later"]["candidate"], continued["later"]["control"])
    assert continued["decisions"] == 1079 and continued["predicates"] == 64
    for key in continued.keys() - {"public"}:
        assert continued[key] == control["history"]["continuation"][key], key

    comparison(rows["compare"])
    # Pin all 243 records after checking the complete independent source run.
    assert digest(rows)["digest"] == "0161fd9b7143568d79719a6c9f06b92cd4712c7d9c44f5bf9782075adae62969"


def comparison(report):
    """Keep the v50 peer sample separate from the current release audit."""
    assert report["control"] == b.predecessor() and report["trial"] == b.FINAL
    assert report["sha256"] == b.SHA and report["bytes"] == b.SIZE
    assert report["changed"] == b.CHANGED and report["reachable"] == 1138 and not report["new_matches"]
    audit = b.prior.prior.read("audit.json")
    reference = b.prior.read("agent-tests.json")["groups"]["compare"]
    assert report["peers"] == reference["peers"] == 548
    assert report["inventory"] == reference["inventory"]
    assert report["peers"] == audit["peers"]
    assert report["inventory"] == b.sha(b.encode(sorted(r["sha256"] for r in audit["comparisons"])).encode())
