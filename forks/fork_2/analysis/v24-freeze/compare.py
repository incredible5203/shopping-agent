"""Use the v24 plan's comparison on unmodified verify.py logs. Run after the four checks."""
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import re
import shutil

root = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as work:
    temp = Path(work)
    (temp / "space").mkdir()
    arms, times = {}, {}
    for trial in ("start", "reduced", "plain", "pin"):
        name = "base" if trial == "start" else trial
        key = "baseline" if name == "base" else name
        source = root / (trial + ".py")
        raw = source.read_bytes()
        arms[name] = dict(sha256=sha256(raw).hexdigest(), bytes=len(raw))
        (temp / "space" / (name + ".py")).symlink_to(source)
        shutil.copytree(root / trial, temp / key)
        times[name] = {}
        for case in ("silent_search", "v22_checkout_holdout"):
            log = temp / key / (case + ".log")
            data = log.read_text()
            field = r"""(["']at["']: )([0-9]+[.][0-9]+)"""
            times[name][case] = [value for _, value in re.findall(field, data)]
            log.write_text(re.sub(field, lambda m: m[1] + "TIME", data))
        (temp / (key + ".json")).symlink_to(root / (trial + ".json"))
    (temp / "space.json").write_text(json.dumps(dict(arms=arms)))
    out = subprocess.check_output([sys.executable, "-IB", "forks/fork_2/analysis/v24-plan/space_compare.py", temp], text=True)
    print(json.dumps(dict(**json.loads(out), event_times=times), indent=2))
