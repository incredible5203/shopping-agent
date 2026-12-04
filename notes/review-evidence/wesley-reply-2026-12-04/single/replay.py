#!/usr/bin/env python3
"""Read-only current-source replay of Wesley's 18 round-four single probes.

Original probes/results remain untouched. Child guards block network access,
subprocesses, writes outside this evidence folder, and execution of winner code.
Only elapsed_seconds telemetry values and hexadecimal memory addresses are
normalized. Imported sibling output is recorded separately, never discarded
as a generic prefix. Controlled hash seeds preserve field-order differences.
"""
from __future__ import annotations

import ast
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PRIVATE = HERE.parents[3]
WORKSPACE = PRIVATE.parents[1]
ORIGINALS = PRIVATE / "notes/review-evidence/wesley-probes/round4-1211214/single"
SOURCE = PRIVATE / "implementations/single_precision/agent.py"
ARTIFACT = PRIVATE / "miners/01_single_precision/agent.py"
EXPECTED = "d4c6b2e66f922a80a68a66a89c6039067e6c19d868ad89083d1c203ed528e4be"
PREFIX_SIBLINGS = {"probe4b": "probe4", "probe5b": "probe5"}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalized(text):
    # No numeric costs, counts, ordering, semantic wording or outcomes change.
    text = re.sub(r'(?P<prefix>"elapsed_seconds"\s*:\s*)-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?', r'\g<prefix>"<TIMING>"', text)
    return re.sub(r'(?<= at )0x[0-9a-fA-F]+(?=>)', '<ADDRESS>', text)


def child(script, stem):
    guards = {"network_attempts": [], "winner_exec_attempts": [], "write_attempts_outside_evidence": [], "subprocess_attempts": []}

    def audit(event, args):
        if event in {"socket.connect", "socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyaddr", "socket.bind"}:
            guards["network_attempts"].append(event)
            raise RuntimeError("network prohibited in offline Wesley replay")
        if event == "exec" and args:
            filename = str(getattr(args[0], "co_filename", ""))
            if "/winners/" in filename.replace("\\", "/"):
                guards["winner_exec_attempts"].append(filename)
                raise RuntimeError("winner source execution prohibited")
        if event in {"subprocess.Popen", "os.system", "os.posix_spawn", "os.spawn"}:
            guards["subprocess_attempts"].append(event)
            raise RuntimeError("probe subprocess prohibited")
        if event == "open" and isinstance(args[0], (str, bytes, os.PathLike)):
            flags = args[2] if len(args) > 2 and isinstance(args[2], int) else 0
            if flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND):
                path = Path(os.fsdecode(args[0])).resolve()
                if not path.is_relative_to(HERE):
                    guards["write_attempts_outside_evidence"].append(str(path))
                    raise RuntimeError("write outside replay evidence prohibited")

    class Tee:
        def __init__(self, original, capture):
            self.original, self.capture = original, capture
        def write(self, text):
            self.capture.write(text)
            return self.original.write(text)
        def flush(self):
            self.capture.flush()
            self.original.flush()
        def __getattr__(self, name):
            return getattr(self.original, name)

    sys.addaudithook(audit)
    sys.path.insert(0, str(ORIGINALS))
    with (HERE / f"{stem}.stdout.txt").open("w") as out, (HERE / f"{stem}.stderr.txt").open("w") as err:
        original_out, original_err = sys.stdout, sys.stderr
        sys.stdout, sys.stderr = Tee(original_out, out), Tee(original_err, err)
        try:
            runpy.run_path(str(script), run_name="__main__")
        finally:
            sys.stdout.flush()
            sys.stderr.flush()
            sys.stdout, sys.stderr = original_out, original_err
            (HERE / f"{stem}.guard.json").write_text(json.dumps(guards, indent=2) + "\n")


def audit_sources(scripts):
    result = []
    for path in [ORIGINALS / "harness.py", *scripts]:
        tree = ast.parse(path.read_text(), filename=str(path))
        imports = []
        risky = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                imports.append(node.module)
            elif isinstance(node, ast.Call):
                target = ast.unparse(node.func)
                if target in {"exec", "eval", "__import__", "open"} or target.startswith(("subprocess.", "socket.", "requests.", "urllib.", "os.system")):
                    risky.append({"line": node.lineno, "call": target})
        result.append({"path": str(path.relative_to(PRIVATE)), "sha256": sha(path), "imports": sorted(set(imports)), "flagged_calls": risky})
    return result


def replay(script, seed, stem):
    env = dict(os.environ, PYTHONPATH="/tmp/oro-private-test-deps", PYTHONDONTWRITEBYTECODE="1",
               PYTHONHASHSEED=str(seed), ORO_PRIVATE_ROOT=str(PRIVATE), ORO_PUBLIC_ROOT=str(WORKSPACE / "public/oro"))
    for key in ("ORO_MINER_MODEL_PIN", "INFERENCE_PROVIDER", "SANDBOX_MODEL"):
        env.pop(key, None)
    process = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--child", str(script), stem],
        cwd=PRIVATE, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=60)
    guard_path = HERE / f"{stem}.guard.json"
    guards = json.loads(guard_path.read_text())
    guard_path.unlink()
    assert not any(guards.values()), guards
    assert process.returncode == 0, (script, process.returncode, process.stdout[-1000:])
    stdout_path, stderr_path = HERE / f"{stem}.stdout.txt", HERE / f"{stem}.stderr.txt"
    stdout, stderr = stdout_path.read_text(), stderr_path.read_text()
    if not stderr:
        stderr_path.unlink()
        stream_order = ["stdout"]
        assert process.stdout == stdout
    elif process.stdout == stderr + stdout:
        stream_order = ["stderr", "stdout"]
    elif process.stdout == stdout + stderr:
        stream_order = ["stdout", "stderr"]
    else:
        raise AssertionError("Unexpected interleaving: retain exact stream framing before compacting")
    return {"script": str(script.relative_to(PRIVATE)), "seed": seed, "exit_code": process.returncode,
            "raw_stdout": stdout_path.name, "raw_stderr": stderr_path.name if stderr else None,
            "comparison_stream_order": stream_order, "guard": guards,
            "raw_comparison_sha256": hashlib.sha256(process.stdout.encode()).hexdigest(),
            "normalized_sha256": hashlib.sha256(normalized(process.stdout).encode()).hexdigest()}, process.stdout


def main():
    # Compact only this task's stale generated files from earlier replay runs.
    for pattern in ("*.combined.out", "*.guard.json"):
        for path in HERE.glob(pattern):
            path.unlink()
    for pattern in ("*.stderr.txt", "*.diff"):
        for path in HERE.glob(pattern):
            if not path.stat().st_size:
                path.unlink()
    scripts = sorted(ORIGINALS.glob("probe*.py"), key=lambda path: (int(re.match(r'probe(\d+)', path.name)[1]), path.name))
    assert len(scripts) == 18
    inputs = [SOURCE, ARTIFACT, *ORIGINALS.glob("*"), PRIVATE / "notes/wesley-round4-reply.md",
              PRIVATE / "notes/review-evidence/wesley-probes/README.md",
              *[path for path in (PRIVATE / "notes/review-evidence/wesley-round4-2026-12-03").iterdir() if path.is_file()]]
    before = {str(path.relative_to(PRIVATE)): sha(path) for path in inputs if path.is_file()}
    assert sha(SOURCE) == EXPECTED == sha(ARTIFACT)
    entries, outputs = [], {}
    for script in scripts:
        label = script.name.split("_", 1)[0]
        entry, output = replay(script, 0, label)
        saved_path = ORIGINALS / (label + ".out")
        saved = saved_path.read_text()
        a, b = normalized(saved), normalized(output)
        entry.update(saved_output=str(saved_path.relative_to(PRIVATE)), saved_sha256=sha(saved_path),
                     normalized_full_match=a == b, normalized_saved_lines=len(a.splitlines()), replay_lines=len(b.splitlines()))
        if a == b:
            entry["classification"] = "exact_after_narrow_timing_address_normalization"
        elif label in PREFIX_SIBLINGS:
            sibling = PREFIX_SIBLINGS[label]
            prefix = normalized(outputs[sibling])
            entry["sibling_prefix"] = {"sibling": sibling, "matches_sibling_replay_exactly": b.startswith(prefix),
                                       "prefix_lines": len(prefix.splitlines()), "remaining_matches_saved": b[len(prefix):] == a}
            entry["classification"] = "exact_after_identified_imported_sibling_prefix" if b.startswith(prefix) and b[len(prefix):] == a else "unexplained_mismatch"
        elif label == "probe7":
            entry["classification"] = "hash_seed_sensitive_pending_controlled_comparison"
        else:
            entry["classification"] = "unexplained_mismatch"
        diff = "".join(difflib.unified_diff(a.splitlines(True), b.splitlines(True), fromfile=str(saved_path.name), tofile=f"{label}.normalized.replay"))
        diff_path = HERE / f"{label}.normalized.diff"
        if diff:
            diff_path.write_text(diff)
            entry["normalized_diff"] = diff_path.name
        elif diff_path.exists():
            diff_path.unlink()
        outputs[label] = output
        entries.append(entry)
    seeds = [{"seed": 0, "raw_stdout": "probe7.stdout.txt", "lines": outputs["probe7"].splitlines()}]
    script7 = next(path for path in scripts if path.name.startswith("probe7_"))
    for seed in range(1, 6):
        entry, output = replay(script7, seed, f"probe7.seed{seed}")
        entry["lines"] = output.splitlines()
        seeds.append(entry)
    original_seed_lines = (ORIGINALS / "probe7_seeds.out").read_text().splitlines()
    selected = []
    for row in seeds:
        flat = next(line for line in row["lines"] if line.startswith("flat record, attributes_path=[]"))
        line = f"seed={row['seed']} {flat}"
        selected.append(line)
        row["saved_seed_line_exact_match"] = line == original_seed_lines[row["seed"]]
        row["flat_whole_record_line"] = flat
    primary7 = next(entry for entry in entries if Path(entry["script"]).name.startswith("probe7_"))
    primary7["controlled_seed_lines_match"] = all(row["saved_seed_line_exact_match"] for row in seeds)
    primary7["normalized_differing_line_numbers"] = [index + 1 for index, (saved, replayed) in enumerate(zip((ORIGINALS / "probe7.out").read_text().splitlines(), outputs["probe7"].splitlines())) if saved != replayed]
    if primary7["controlled_seed_lines_match"] and primary7["normalized_differing_line_numbers"] == [4]:
        primary7["classification"] = "hash_seed_variation_reproduced_all_saved_seed_cases"
    (HERE / "probe7.controlled-seeds.out").write_text("\n".join(selected) + "\n")
    seed_diff = "".join(difflib.unified_diff(original_seed_lines, selected, fromfile="probe7_seeds.out", tofile="controlled seeds", lineterm="\n"))
    if seed_diff:
        (HERE / "probe7.controlled-seeds.diff").write_text(seed_diff)
    after = {str(path.relative_to(PRIVATE)): sha(path) for path in inputs if path.is_file()}
    assert before == after, "Original runtime, probes or prior evidence changed during replay"
    counts = {}
    for entry in entries:
        counts[entry["classification"]] = counts.get(entry["classification"], 0) + 1
    manifest = {"python": sys.version, "replayed_script_count": len(entries), "additional_seed_replays": 5,
        "normalization": ["Only JSON elapsed_seconds numeric values replaced with <TIMING>", "Only object-repr addresses after ' at ' and immediately before '>' replaced with <ADDRESS>; arbitrary hexadecimal literals retained"],
        "comparison_order": "Child tee preserves separate raw stdout and nonempty stderr. comparison_stream_order exactly reconstructs the captured combined process output; all stream concatenations asserted, no heuristic reordering.",
        "audit": audit_sources(scripts), "inputs_unchanged": before == after, "input_sha256": before,
        "counts": counts, "replays": entries, "probe7_controlled_seeds": seeds,
        "controlled_seed_matches": sum(row["saved_seed_line_exact_match"] for row in seeds),
        "limits": "Synthetic scripted model/store probes, not production regression expectations or live correctness/performance. No prior archived agent/winner source is executed."}
    (HERE / "results.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({"scripts": len(entries), "counts": counts, "controlled_seeds_exact": manifest["controlled_seed_matches"], "inputs_unchanged": True}, indent=2))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--child":
        child(Path(sys.argv[2]), sys.argv[3])
    else:
        main()
