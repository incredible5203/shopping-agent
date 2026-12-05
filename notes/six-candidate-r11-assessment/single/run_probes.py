"""Read-only replay of inspected R11 SINGLE review probes; outputs stay here."""
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K = ROOT / "notes/review-evidence/kevin-probes/r11-7a65782"
W = ROOT / "notes/review-evidence/wesley-probes/round17-7a65782/single"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inputs():
    paths = [ROOT / "AGENTS.md", ROOT / "miners/01_single_precision/REVIEW_Kevin_six_candidates_r11.md", ROOT / "miners/01_single_precision/REVIEW_Wesley_six_candidates_r11.md"]
    paths += [ROOT / "implementations/single_precision" / name for name in ("agent.py", "alternate.py")]
    paths += [ROOT / "miners/01_single_precision" / name for name in ("agent.py", "agent_v1.py")]
    for folder in (K/"S0", K/"S1", W):
        paths += [path for path in folder.rglob("*") if path.is_file()]
    paths += [ROOT / "tests" / name for name in ("r3_tf6_world.py", "test_single_r3_remediation.py", "test_single_r10_remediation.py", "test_single_specialization_policy.py")]
    return {str(path.relative_to(ROOT)): {"sha256": sha(path), "bytes": path.stat().st_size} for path in sorted(set(paths))}


def main():
    report = {"head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(), "before": inputs(), "commands": []}
    scripts = sorted((K/"S0").glob("s[1-8]_*.py")) + sorted((K/"S1").glob("exp*.py")) + sorted(W.glob("r17_s[1-7]_*.py"))
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONPATH="/tmp/oro-private-test-deps", ORO_PARITY_ARTIFACTS="1")
    for key in ("INFERENCE_PROVIDER", "SANDBOX_MODEL", "ORO_MINER_MODEL_PIN", "SINGLE_TARGET_DIR"):
        env.pop(key, None)
    def run(path):
        group = "wesley" if path.parent == W else "kevin-"+path.parent.name.lower()
        stem = group+"-"+path.stem
        command = [sys.executable, str(path)]
        with (HERE/(stem+".stdout")).open("w") as stdout, (HERE/(stem+".stderr")).open("w") as stderr:
            result = subprocess.run(command, cwd=ROOT, env=env, stdout=stdout, stderr=stderr, timeout=180)
        return {"script": str(path.relative_to(ROOT)), "command": command, "exit_code": result.returncode, "stdout": stem+".stdout", "stderr": stem+".stderr"}
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        for result in pool.map(run, scripts):
            report["commands"].append(result)
            print(json.dumps(result), flush=True)
    report["after"] = inputs()
    report["protected_inputs_unchanged"] = report["before"] == report["after"]
    assert report["protected_inputs_unchanged"]
    (HERE/"replay-manifest.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps({"commands": len(report["commands"]), "nonzero": [r["script"] for r in report["commands"] if r["exit_code"]], "protected_inputs_unchanged": True}))


if __name__ == "__main__":
    main()
