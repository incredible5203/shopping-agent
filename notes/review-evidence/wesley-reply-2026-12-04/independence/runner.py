"""Reproduce Wesley's published AST metrics without executing miner sources.

Run only the two reviewed analysis scripts. Current, historical and archived
agent files are data: they are hashed or parsed with ast, never imported.
All persistent output stays beside this runner; the historical single source
is extracted by git show into a temporary directory and then removed.
"""
from __future__ import annotations

import ast
import contextlib
import difflib
import hashlib
import io
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import time


HERE = Path(__file__).resolve().parent
ROOT = next(parent for parent in HERE.parents if (parent / "prepare_miners.py").is_file())
PROBES = ROOT / "notes/review-evidence/wesley-probes/round4-1211214/independence"


def sha(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def describe(path: Path) -> dict:
    payload = path.read_bytes()
    return {"path": str(path.relative_to(ROOT)), "bytes": len(payload), "sha256": sha(payload)}


def run_script(name: str, arguments: list[str]) -> dict:
    command = [sys.executable, str(PROBES / name), *arguments]
    print(f"Running AST-only {name}", flush=True)
    start = time.monotonic()
    environment = dict(os.environ, ORO_PRIVATE_ROOT=str(ROOT))
    result = subprocess.run(command, cwd=ROOT, env=environment, capture_output=True, check=False, timeout=300)
    stem = Path(name).stem
    (HERE / f"{stem}.stdout").write_bytes(result.stdout)
    (HERE / f"{stem}.stderr").write_bytes(result.stderr)
    if result.returncode:
        raise RuntimeError(f"{name} exited with {result.returncode}; see saved stderr")
    return {"script": describe(PROBES / name), "arguments": arguments,
            "exit_code": result.returncode, "elapsed_seconds": round(time.monotonic() - start, 3),
            "stdout_sha256": sha(result.stdout), "stderr_sha256": sha(result.stderr)}


def prompts(path: Path) -> str:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return "\n".join(node.value for node in ast.walk(tree)
                     if isinstance(node, ast.Constant) and isinstance(node.value, str)
                     and len(node.value) >= 200)


def structure_core(compared: dict[str, Path]) -> dict:
    """Use the published exact APIs without its unbounded optional near search."""
    original_argv = sys.argv
    try:
        sys.argv = [str(PROBES / "structure.py")]
        with contextlib.redirect_stdout(io.StringIO()):
            api = runpy.run_path(str(PROBES / "structure.py"))
    finally:
        sys.argv = original_argv
    data = {}
    for label, path in compared.items():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        normalized = api["Normalize"]().visit(ast.parse(ast.unparse(tree)))
        data[label] = {"shingles": api["shingles"](api["tokens"](normalized)),
                       "functions": api["functions"](tree),
                       "nodes": sum(1 for _ in ast.walk(tree)), "prompts": prompts(path)}
    report = {"method": "Exact published structure.py Normalize/tokens/shingles/functions APIs. Optional near-function search omitted; full original invocation did not complete.",
              "script": describe(PROBES / "structure.py"), "k": api["K"],
              "min_function_nodes": api["MIN_NODES"],
              "files": {label: {"ast_nodes": row["nodes"], "functions_considered": len(row["functions"]),
                                  "prompt_chars": len(row["prompts"])} for label, row in data.items()},
              "pairs": {}}
    labels = list(compared)
    for index, left in enumerate(labels):
        for right in labels[index + 1:]:
            first, second = data[left]["shingles"], data[right]["shingles"]
            intersection = len(first & second)
            matches = {}
            for name, size, digest, norm in data[right]["functions"]:
                matches.setdefault(digest, []).append(name)
            exact = [(name, size, matches[digest]) for name, size, digest, norm in data[left]["functions"] if digest in matches]
            report["pairs"][f"{left} vs {right}"] = {
                "structural_containment_a_in_b": round(intersection / len(first), 3),
                "structural_containment_b_in_a": round(intersection / len(second), 3),
                "structural_jaccard": round(intersection / len(first | second), 3),
                "identical_normalized_functions": len(exact),
                "identical_function_names_sample": exact[:12],
                "near_identical_functions": None,
                "near_search_status": "not_completed_not_claimed",
            }
    (HERE / "structure.stdout").write_text(json.dumps(report, indent=2) + "\n")
    (HERE / "structure.stderr").write_text("")
    return report


def main() -> None:
    artifacts = {
        "new_single": ROOT / "miners/01_single_precision/agent.py",
        "new_multi": ROOT / "miners/02_multi_optimizer/agent.py",
        "mixed": ROOT / "miners/03_mixed_adaptive/agent.py",
    }
    tracked = [*artifacts.values(), *PROBES.glob("*.py")]
    archives = sorted([*ROOT.glob("winners/agents/*/agent.py"),
                       *ROOT.glob("winners/research/raw-leaders/*/agent.py")])
    protected = {str(path): path.read_bytes() for path in [*tracked, *archives]}
    report = {
        "method": "Exact committed Wesley scripts; AST/text/hash reads only. No miner imports or execution, network, inference, practice, wallet or submission.",
        "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "python": sys.version,
        "artifacts": {key: describe(path) for key, path in artifacts.items()},
        "archive_sources": [describe(path) for path in archives],
    }
    for label, path in artifacts.items():
        historical = subprocess.check_output(["git", "show", f"1211214:{path.relative_to(ROOT)}"], cwd=ROOT)
        assert historical == path.read_bytes(), f"{label} differs from reviewed commit"
    assert artifacts["new_single"].read_bytes() == (ROOT / "implementations/single_precision/agent.py").read_bytes()
    assert artifacts["new_multi"].read_bytes() == (ROOT / "implementations/multi_optimizer/agent.py").read_bytes()
    with tempfile.TemporaryDirectory(prefix="oro-independence-") as temporary:
        old = Path(temporary) / "old_single.py"
        payload = subprocess.check_output(["git", "show", "9fff25e:miners/01_single_precision/agent.py"], cwd=ROOT)
        old.write_bytes(payload)
        report["historical_single"] = {"commit": "9fff25e", "path": "miners/01_single_precision/agent.py",
                                       "bytes": len(payload), "sha256": sha(payload), "extracted_in_temporary_directory": True}
        compared = {**artifacts, "old_single": old}
        structure = structure_core(compared)
        report["full_structure_invocation"] = {"status": "interrupted_by_review_agent",
                                                "exit_code": 130,
                                                "reason": "Optional normalized-function SequenceMatcher search did not complete. No full-invocation result claimed; only completed exact API checks and separately completed prompt checks are reported."}
        report["structure_metrics"] = structure
        report["long_literal_overlap"] = {}
        for left, right in [("new_single", "new_multi"), ("new_single", "mixed"), ("new_multi", "mixed")]:
            first, second = prompts(compared[left]), prompts(compared[right])
            matcher = difflib.SequenceMatcher(None, first, second, autojunk=False)
            block = matcher.find_longest_match(0, len(first), 0, len(second))
            report["long_literal_overlap"][f"{left} vs {right}"] = {
                "method": "Raw string literals of at least 200 characters, concatenated with newline in ast.walk order; exact contiguous Unicode character match; SequenceMatcher autojunk=False.",
                "left_characters": len(first), "right_characters": len(second),
                "longest_common_run_characters": block.size,
                "sequence_ratio": round(matcher.ratio(), 6),
                "matching_text_sha256": sha(first[block.a:block.a + block.size].encode("utf-8")),
            }
    if "--reuse-completed-winner" in sys.argv:
        receipt = json.loads((HERE / "winner-receipt.json").read_text())
        assert receipt["script_sha256"] == describe(PROBES / "winners_scan.py")["sha256"]
        assert receipt["source_manifest"] == report["archive_sources"]
        assert receipt["artifacts"] == report["artifacts"]
        assert receipt["stdout_sha256"] == sha((HERE / "winners_scan.stdout").read_bytes())
        report["winner_run"] = {"status": "reused_completed_same_input_invocation", "receipt": receipt}
    else:
        report["winner_run"] = run_script("winners_scan.py", [])
    report["protected_sources_unchanged"] = all(path.read_bytes() == payload for key, payload in protected.items() for path in [Path(key)])
    assert report["protected_sources_unchanged"]
    report["winner_output"] = (HERE / "winners_scan.stdout").read_text()
    (HERE / "results.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"output": str(HERE / "results.json"), "archives": len(archives),
                      "protected_sources_unchanged": True}), flush=True)


if __name__ == "__main__":
    main()
