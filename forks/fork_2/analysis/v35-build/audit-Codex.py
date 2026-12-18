"""Audit v35 installed bytes, independent shop traces and the v35 plan reruns."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
import runpy
import subprocess

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PLAN = HERE.parent / "v35-plan"
CONTROL = "a0eddfd3a25dc38ba0ef46ee623f1fbec9b49e48"
PIN = "23d3b69d3d40f4635cc930311aa3dcdbd2da040fdaea69484d8dcd3b4849700e"
CENTRAL = """audit bound-old bound-stock build endpoints experiments gates grid joint limits
             limits-final matrix paired past preserve relay relay-final reserve sources structure""".split()


def read(name, folder=HERE):
    return json.loads((folder / (name+"-Codex.json")).read_bytes())


def pin(raw):
    return dict(bytes=len(raw), sha256=sha256(raw).hexdigest())


def check_installed():
    base = FORK / "agent_v34.py"
    gen = runpy.run_path(str(PLAN / "sources-Codex.py"))
    for name in ("agent.py", "dist/agent.py", "agent_v34.py", "agent_v34.json", "dist/gate-v34.json"):
        original = subprocess.check_output(["git", "show", CONTROL+":forks/fork_2/"+name], cwd=HERE)
        assert original == (base if name in ("agent.py", "dist/agent.py") else FORK/name).read_bytes()
    with TemporaryDirectory() as work:
        arms = Path(work)/"arms"
        pins = gen["make"](base, arms)
        assert pins == read("sources", PLAN)
        raw = (arms/"qasec.py").read_bytes()
    assert raw == (FORK/"agent.py").read_bytes() == (FORK/"dist/agent.py").read_bytes()
    assert pin(raw) == dict(bytes=899314, sha256=PIN)
    assert pin(base.read_bytes()) == json.loads(base.with_suffix(".json").read_bytes())["artifact"]
    report = read("build")
    assert report == dict(read("build", PLAN), artifact="forks/fork_2/dist/agent.py")
    assert report["ok"] and report["size_ok"] and report["similarity_ok"] and report["agent_main"]
    assert report["artifact_sha256"] == PIN and report["source_bytes"] == report["artifact_bytes"] == len(raw)
    assert not any(report[k] for k in ("security_faults","identity_findings","team_identity","explanatory_text"))
    assert read("gates", PLAN)["team"][-1] == "worst 0"
    assert read("audit", PLAN)["proposed"] == pins["trials"]["qasec"]
    return pins


def matches(work):
    results = {}
    for stem in CENTRAL:
        ref = (PLAN/(stem+"-Codex.json")).read_bytes()
        if work is not None:
            assert ref == (work/(stem+".json")).read_bytes(), stem
        results[stem] = pin(ref)
    for shop, table, count in (("choice","verified",5), ("entry","reproduced",5), ("stock","reports",18)):
        ledger = read(shop+"-replay")[table]
        assert len(ledger) == count
        for name, signature in ledger.items():
            stem = name.removesuffix("-Codex.json")
            assert signature == pin((PLAN/(stem+"-Codex.json")).read_bytes()), name
            assert results.setdefault(stem, signature) == signature
    assert len(results) == 46
    assert {k+"-Codex.json" for k in results} == {p.name for p in PLAN.glob("*.json")}
    return dict(sorted(results.items()))


def regrade(name, before, after, size):
    data = read(name)
    arms = data["arms"]
    def rows(version):
        arm = arms[version]
        refs = arm if name == "entry" else arm["rows"]
        return {key:data["records"][ref] for key,ref in refs.items()}
    def errors(row):
        if name == "entry":
            return row["public"]["errors"]
        return row["failures" if name == "choice" else "faults"]
    old, new = rows("v34"), rows("v35")
    assert old.keys() == new.keys()
    for key, row in new.items():
        previous = old[key]
        assert set(errors(row)) <= set(errors(previous)), (name, key)
        if not errors(previous) or key.startswith("ambiguous/"):
            assert row["public"] == previous["public"], (name, key)
    if name == "entry":
        runpy.run_path(str(HERE/"entry-Codex.py"))["verify"](data)
        assert data["pins"]["v35"] == [899314, PIN]
    elif name == "choice":
        assert arms["v35"]["sha256"] == PIN and len(arms["v35"]["ambiguous"]) == 8
        assert arms["without"]["rows"] == arms["v34"]["rows"]
        assert len(arms["sticky"]["losses"]) == 68
    elif name == "stock":
        assert arms["v35"]["pin"]["sha256"] == PIN
        assert not any(arms["v35"][k] for k in ("lost_receipt","lost_write","contacts_changed","more"))
        assert len(arms["v35"]["different_permitted_calls"]) == 4
    elif name == "terms":
        assert arms["v35"]["pin"] == PIN and arms["v35"]["rows"] == arms["qa"]["rows"]
        assert len(data["coupled"]) == 16 and len(data["residual"]) == 12
    result = {}
    for version, cases, expected in (("v34",old,before), ("v35",new,after)):
        graded = [row for key,row in cases.items() if not key.startswith("ambiguous/")]
        failures = Counter(e for row in graded for e in errors(row))
        passed = sum(not errors(row) for row in graded)
        assert (len(graded), passed) == (size, expected)
        result[version] = dict(clean=passed, faults=dict(sorted(failures.items())))
    return dict(cases=size, **result)


def main(work):
    pins = check_installed()
    fresh = {k:regrade(k, a, b, n) for k,a,b,n in
             (("entry",11,25,32), ("stock",96,188,240), ("choice",234,312,364), ("terms",196,228,240))}
    return dict(control=pins["control"], installed=pins["trials"]["qasec"], fresh=fresh,
                repeated=matches(work), release=False)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    parser = argparse.ArgumentParser()
    parser.add_argument("work", nargs="?", type=Path)
    parser.add_argument("--release", action="store_true")
    args = parser.parse_args()
    print(json.dumps(main(args.work), indent=1))
    if args.release:
        raise SystemExit("Release blocked by prohibited payments and cart writes")
