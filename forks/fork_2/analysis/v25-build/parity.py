"""Compare v25 stages against v24 on the same input seeds, including every diagnostic log."""
from hashlib import sha256
from pathlib import Path
import json
import re
import subprocess
import sys

ROOT = Path(sys.argv[1])
CHECKS = Path("forks/fork_2/checks")
ARMS = json.loads((ROOT / "stages.json").read_bytes())["arms"]
PIN = ARMS["base"]["sha256"]
SEEDED = {"v23_holdout": ("v23_holdout.py", "--seed"),
          "v22_combined": ("v22_cart_combined_holdout.py", "--seed-sha256")}


def load(arm):
    source = ROOT / (arm + ".py")
    digest = ARMS[arm]["sha256"]
    assert sha256(source.read_bytes()).hexdigest() == digest
    summary = json.loads((ROOT / (arm + ".json")).read_bytes())
    assert summary["source"] == digest
    logs, fresh, historical = {}, {}, []
    for row in summary["checks"]:
        case = row["name"]
        data = (ROOT / arm / (case + ".log")).read_text()
        if case.endswith("_" + digest[:10]):
            group = case[:-11]
            fresh[group] = json.loads(data.splitlines()[-1])
            script, flag = SEEDED[group]
            cmd = [sys.executable, "-IB", CHECKS / script, source, flag, PIN]
            if group == "v22_combined":
                cmd.extend(("--regression", "--extras"))
            data = subprocess.check_output(cmd, text=True)
            assert json.loads(data.splitlines()[0])["seed"] == PIN
            case = group + "_fixed"
        if row["historical"]:
            historical.append(case)
        else:
            assert row["exit"] == 0, (arm, case)
        data = data.replace(digest, "SOURCE").replace(PIN, "SOURCE")
        if case == "v22_basket":
            data = re.sub(r'"seconds": [0-9.e+-]+', '"seconds": TIME', data)
        if case in ("silent_search", "v22_checkout_holdout"):
            data = re.sub(r"""(["']at["']: )([0-9]+[.][0-9]+)""", r"\1TIME", data)
        if case in ("v22_cart_judge_repair", "v22_checkout_judge"):
            data = re.sub(r" in [0-9.]+s", " in TIME", data)
        assert case not in logs
        logs[case] = (row["exit"], data)
    assert len(logs) == 54 and len(historical) == 5 and fresh.keys() == SEEDED.keys()
    return logs, fresh, historical


base, seeds, older = load("base")
out = dict(fixed_seed=PIN, compared=sorted(base), historical=sorted(older), arms={})
for arm in ("clean", "p1only", "localonly", "combo"):
    current, fresh, legacy = load(arm)
    assert base.keys() == current.keys() and fresh == seeds and set(legacy) == set(older)
    changed = [name for name in base if current[name] != base[name]]
    out["arms"][arm] = dict(source=ARMS[arm]["sha256"], matched=len(base)-len(changed),
                            changed=changed, own_seed=fresh)
print(json.dumps(out, indent=2))
assert all(not a["changed"] for a in out["arms"].values())
