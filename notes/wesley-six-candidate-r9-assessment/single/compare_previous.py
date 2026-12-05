"""Authenticate previous committed artifacts and replay selected offline probes."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
PRIVATE = HERE.parents[2]
PROBES = PRIVATE / "notes/review-evidence/wesley-probes/round15-5ae4be8/single"
revision = "0e4b26d"
rows = []
artifacts = []
with tempfile.TemporaryDirectory(prefix="oro-r9-single-previous-") as temporary:
    for name in ("agent.py", "agent_v1.py"):
        path = "miners/01_single_precision/" + name
        content = subprocess.run(["git", "show", revision+":"+path], cwd=PRIVATE, capture_output=True, check=True).stdout
        (Path(temporary)/name).write_bytes(content)
        artifacts.append({"revision": revision, "path": path, "bytes": len(content),
                          "sha256": hashlib.sha256(content).hexdigest()})
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", ORO_PARITY_ARTIFACTS="1", SINGLE_TARGET_DIR=temporary)
    env["PYTHONPATH"] = "/tmp/oro-private-test-deps" + (":" + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    for name in ("r15_s3_heldout_property.py", "r15_s3c_heldout_property_reworded.py", "r15_s2_heldout_budget.py", "r15_s1c_heldout_replies_reworded.py"):
        command = [sys.executable, str(PROBES/name)]
        result = subprocess.run(command, cwd=PRIVATE, env=env, capture_output=True, timeout=180)
        out = HERE/(name.removesuffix(".py")+".previous.fresh.stdout")
        err = HERE/(name.removesuffix(".py")+".previous.fresh.stderr")
        out.write_bytes(result.stdout)
        err.write_bytes(result.stderr)
        rows.append({"command": command, "cwd": str(PRIVATE), "exit_code": result.returncode,
                     "artifact_source": revision, "environment": {"SINGLE_TARGET_DIR": "temporary authenticated committed artifacts", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": env["PYTHONPATH"]},
                     "stdout": str(out.relative_to(PRIVATE)), "stderr": str(err.relative_to(PRIVATE)),
                     "stdout_sha256": hashlib.sha256(result.stdout).hexdigest(),
                     "stderr_sha256": hashlib.sha256(result.stderr).hexdigest()})
        print(name, result.returncode, flush=True)
        if result.returncode:
            print(result.stderr.decode(errors="replace"), flush=True)
(HERE/"previous-invocations.json").write_text(json.dumps({"artifacts": artifacts, "invocations": rows}, indent=2)+"\n")
