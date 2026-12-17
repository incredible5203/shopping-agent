"""Reproduce the v24 regression comparison with common seeds, also retaining the fresh-seed runs."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

root = Path(sys.argv[1])
f = Path("forks/fork_2")
h = f / "analysis/v24-build"
checks = f / "checks"
arms = json.loads((root / "space.json").read_text())["arms"]
control = arms["base"]["sha256"]
common = {"v23_holdout": ("v23_holdout.py", "--seed"),
          "v22_combined": ("v22_cart_combined_holdout.py", "--seed-sha256")}


def load(name):
    source = root / "space" / (name + ".py")
    pin = sha256(source.read_bytes()).hexdigest()
    assert pin == arms[name]["sha256"]
    key = "baseline" if name == "base" else name
    output = root / key
    manifest = json.loads((root / (key + ".json")).read_text())
    assert manifest["source"] == pin and len(manifest["checks"]) == 54
    old = {}
    fresh = {}
    for case in manifest["checks"]:
        label = case["name"]
        data = (output / (label + ".log")).read_text()
        if label.endswith("_" + pin[:10]):
            group = label[:-11]
            script, flag = common[group]
            fresh[group] = json.loads(data.splitlines()[-1])
            if pin != control or group == "v22_combined":
                cmd = [sys.executable, "-IB", checks / script, source, flag, control]
                if group == "v22_combined":
                    cmd.extend(("--regression", "--extras"))
                data = subprocess.check_output(cmd, text=True)
            assert json.loads(data.splitlines()[0])["seed"] == control
            label = group + "_fixed"
        data = data.replace(pin, "SOURCE").replace(control, "SOURCE")
        if label == "v22_basket":
            data = re.sub(r'"seconds": [0-9.e+-]+', '"seconds": TIME', data)
        if label in ("v22_cart_judge_repair", "v22_checkout_judge"):
            data = re.sub(r" in [0-9.]+s", " in TIME", data)
        assert label not in old
        old[label] = (case["exit"], data)
    assert set(fresh) == set(common) and len(old) == 54
    return old, fresh


original, seeds = load("base")
rev = json.loads((h / "checks-Codex.json").read_text())
assert rev["source"] == control
reference = {r["name"] for r in rev["checks"] if r["historical"]}
result = dict(fixed_seed=control, compared=sorted(original), historical=sorted(reference), trials={})
for name in arms:
    current, fresh = load(name)
    assert current.keys() == original.keys()
    diff = [k for k in current if current[k] != original[k]]
    assert all(not current[k][0] for k in current if k not in reference)
    assert fresh == seeds
    result["trials"][name] = dict(sha256=arms[name]["sha256"], equal=len(current)-len(diff),
                                  changed=diff, own_seed=fresh)
print(json.dumps(result, indent=2))
assert not any(item["changed"] for item in result["trials"].values())
