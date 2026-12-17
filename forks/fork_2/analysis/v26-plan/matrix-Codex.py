"""Build disposable v26 planning controls. Never overwrite the working or frozen agents."""
from hashlib import sha256
import ast
import json
from pathlib import Path
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
BUILD = HERE.parent / "v25-build"
PIN = "3bcd9f4e0fd144fd3905eb4f9d7ab0b03c2ea121a1b11d8d34faf9422ff02df3"
INV = runpy.run_path(str(HERE / "invitation-Codex.py"))
OWN = runpy.run_path(str(HERE / "owner-Codex.py"))
SIGNATURES = runpy.run_path(str(BUILD / "stages.py"))["signatures"]
LOG = """    @property
    def log(self):
        return self.trace.append

"""


def clean(raw):
    # Look up the current sink each time. Do not retain a stale bound list method.
    # Preserve the stand-alone guard decorator and the unbound basket adapter.
    assert "class Runtime:\n\n" in raw and raw.count("self.trace.append(") == 255
    a, b = raw.index("class Runtime:\n\n"), raw.index("    def proven_basket(")
    c = raw.index("    def cart_basket(", b)
    def replace(src):
        assert "self.log(" not in src
        return src.replace("self.trace.append(", "self.log(")
    result = raw[:a] + replace(raw[a:b]) + raw[b:c] + replace(raw[c:])
    pos = result.index("    def tool_fields(", a)
    result = result[:pos] + LOG + result[pos:]
    assert result[:a] + result[a:].replace(LOG, "").replace("self.log(", "self.trace.append(") == raw
    assert [s for s in SIGNATURES(result) if s[0] != "log"] == SIGNATURES(raw)
    return result


def probe_log(path):
    agent = OWN["FIXTURE"]["load"](str(path))
    module = agent[0]
    ep = module.Loom.__new__(module.Loom)
    ep.trace = module._Stamped(lambda: 1.0)
    stale = ep.trace.append
    ep.log({"kind": "before"})
    previous = ep.trace
    ep.trace = module._Stamped(lambda: 2.0)
    ep.log({"kind": "after"})
    stale({"kind": "control"})
    assert [e["kind"] for e in previous] == ["before", "control"]
    assert ep.trace == [{"kind": "after", "at": 2.0}]
    return dict(live_sink=True, cached_sink_wrote_to_old_list=True)


def stage(dest):
    raw = (FORK / "agent_v25.py").read_text()
    assert sha256(raw.encode()).hexdigest() == PIN
    base = clean(raw)
    invitation, owner = INV["candidate"], OWN["candidate"]
    both = owner(invitation(base))
    assert both == invitation(owner(base))
    variants = dict(frozen=raw, cleanup=base, invitation=invitation(base), owner=owner(base), both=both)
    dest.mkdir(parents=True, exist_ok=False)
    report = {}
    for key, text in variants.items():
        data = text.encode("utf-8")
        ast.parse(data)
        path = dest / (key + ".py")
        path.write_bytes(data)
        report[key] = dict(sha256=sha256(data).hexdigest(), bytes=len(data), room=899999-len(data))
    return dict(arms=report, log_sites=raw.count("self.trace.append(")-base.count("self.trace.append("),
                verified_existing_signatures=len(SIGNATURES(raw)), inverse_exact=True,
                both_orders_equal=True, trace=probe_log(dest / "cleanup.py"))


def tests(dest, previous, current):
    out = {}
    for arm in ("frozen", "cleanup", "invitation", "owner", "both"):
        path = (dest / (arm + ".py")).resolve()
        probe = OWN["FIXTURE"]["load"](str(path))
        names = list(OWN["synthetic"](probe))
        asks = list(INV["held_out"](probe))
        def compare(test, file, *args):
            got = json.loads(subprocess.check_output([sys.executable, "-IB", BUILD / test, path, *args]))
            assert got.pop("source") == sha256(path.read_bytes()).hexdigest()
            expected = json.loads((BUILD / file).read_bytes())
            assert expected.pop("source") == PIN
            assert got == expected, (arm, test)
            return True
        def outcomes(rows):
            return dict(cases=len(rows), passed=sum(bool(r["passed"]) for r in rows),
                        failed=[r["case"] for r in rows if not r["passed"]])
        out[arm] = dict(owners=outcomes(names), invitations=outcomes(asks),
                        duties_equal=compare("duties.py", "duties-Codex.json", "--records", previous),
                        holds_equal=compare("local_tests.py", "local-holds-Codex.json"),
                        footwear={name: INV["paid"](probe, current, name) for name in ("smoke-single", "AE")},
                        shelves={name: OWN["paid_shelf"](path, current, name) for name in ("KE6", "smoke-basket")})
    assert out["frozen"] == out["cleanup"]
    for field in ("owners", "shelves"):
        assert out["both"][field] == out["owner"][field] and out["cleanup"][field] == out["invitation"][field]
    for field in ("invitations", "footwear"):
        assert out["both"][field] == out["invitation"][field] and out["cleanup"][field] == out["owner"][field]
    return out


if __name__ == "__main__":
    target, *roots = map(Path, sys.argv[1:])
    report = stage(target)
    if roots:
        report["checks"] = tests(target, *roots)
    print(json.dumps(report, indent=2))
