"""Check historical changes against frozen v50 before accepting either independent run."""
from collections import Counter
from copy import deepcopy

import build51 as b
from legacy50delta import CHANGES
from legacy50checks import digest
import legacy50tail as history

PATHS = {"paths36", "paths37", "paths38"}
LOCATIONS = PATHS | {"traces", "witness"}


def coordinates(control, observed):
    # Reconstruct the frozen v50 record before comparing its recorded digest.
    # The four-line loop is the only insertion. E and F replace single lines.
    old = b.prior.source("agent_v50.py").splitlines()
    current = b.source("agent.py").splitlines()
    assert current[2925].strip() == "for t in self.tools:"
    assert current[2928].strip() == "self.unassigned_end.add(f['name'])"
    assert current[2929:] != old[2925:] and len(current) == len(old) + 4
    counts = Counter()
    guards = Counter()
    for k in sorted(LOCATIONS):
        data = deepcopy(observed[k])
        for row in data.values():
            for method, event in row["events"].items():
                prior = []
                for n in event["lines"]:
                    if 2926 <= n <= 2929:
                        assert method == "Request.split_ends" and n != 2929
                        guards[(k,n)] += 1
                        continue
                    delta = 4 if n >= 2930 else 0
                    assert old[n-delta-1] == current[n-1], (k,method,n)
                    counts[(k,delta)] += 1
                    prior.append(n-delta)
                event["lines"] = prior
        assert digest(data) == control[k]["actual"], k
    assert {k:(counts[k,0],counts[k,4]) for k in LOCATIONS} == {
        "paths36": (1291,301), "paths37": (0,292), "paths38": (0,364),
        "traces": (2459,3072), "witness": (398,587)}
    assert guards == {("traces",n):22 for n in (2926,2927,2928)}


def check(rows, observed=None):
    control = b.prior.read("agent-tests.json")["groups"]
    assert control == b.prior.read("dist-tests.json")["groups"]
    assert digest(control)["digest"] == "604275788464cac3ef7e3f44b92cb2d08708e1cfebb2a625291405a51b4f21e9"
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
    assert nested["digest"] == "c1e443a85d290fb5a1115134f966725e71c7c6ac3ac2e8b2fe16e8065bc2dc0d"
    assert nested["unmatched"] == history.strict_failure(nested["unmatched"])
    assert nested["independent"] == control["history"]["independent"]
    continued = nested["continuation"]
    history.difference(continued["later"]["candidate"], continued["later"]["control"])
    assert continued["decisions"] == 1079 and continued["predicates"] == 64
    for key in continued.keys() - {"public"}:
        assert continued[key] == control["history"]["continuation"][key], key

    comparison(rows["compare"])
    # Pin the complete source ledger, including examples, after its independent checks.
    assert digest(rows)["digest"] == "f0218edc7688f2ff324fe00818c413845b0a4edffed50e85298b60a9c2293893"


def comparison(report):
    """Keep the v50 peer sample separate from the current release audit."""
    assert report["control"] == b.predecessor() and report["trial"] == b.FINAL
    assert report["sha256"] == b.SHA and report["bytes"] == b.SIZE
    assert report["changed"] == b.CHANGED and report["reachable"] == 1138 and not report["new_matches"]
    audit = b.prior.read("audit.json")
    assert report["peers"] == audit["peers"]
    assert report["inventory"] == b.sha(b.encode(sorted(r["sha256"] for r in audit["comparisons"])).encode())
