"""Read-only authentication and shared R9 review checks; new evidence only."""
from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
START = "68e8b5df79bb6b1613fbd349a50e6bb058d1e877"
DELIVERY = "5ae4be863aa0f2271cd84a1e8e48efcf9ee5d190"


def git(*args: str, root: Path = ROOT) -> bytes:
    return subprocess.check_output(["git", "-C", str(root), *args])


def save(name: str, obj) -> None:
    with (OUT / name).open("x", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
        f.write("\n")


def tracked_inventory(commit: str) -> list[dict]:
    rows = []
    for raw in git("ls-tree", "-rz", commit).split(b"\0"):
        if not raw:
            continue
        meta, rawpath = raw.split(b"\t", 1)
        mode, kind, blob = meta.decode().split()
        assert kind == "blob", (mode, kind)
        path = rawpath.decode()
        p = ROOT / path
        data = (str(p.readlink()).encode() if mode == "120000" else p.read_bytes())
        actual = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        assert actual == blob, path
        rows.append({"path": path, "mode": mode, "git_blob": blob,
                     "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    return rows


def run_check(name: str, args: list[str]) -> dict:
    import os
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    result = subprocess.run(args, cwd=ROOT, env=env, capture_output=True)
    for suffix, payload in (("stdout", result.stdout), ("stderr", result.stderr)):
        with (OUT / f"{name}.{suffix}").open("xb") as f:
            f.write(payload)
    return {"argv": args, "cwd": str(ROOT), "exit_code": result.returncode,
            "stdout": f"{name}.stdout", "stderr": f"{name}.stderr"}


def corpus_scan() -> dict:
    path = ROOT / "notes/review-evidence/wesley-probes/round15-5ae4be8/heldout15.py"
    spec = importlib.util.spec_from_file_location("published_r15", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    texts = ([t for t, _ in module.APPROVE + module.CONDITION + module.REJECT]
             + module.INCLUSIVE + module.STRICT
             + [t for group in module.FACT.values() for t in group]
             + [t for t, _ in module.REFUSAL_NEED]
             + module.HIDDEN_LED + module.NO_PREF + list(module.SINGLE_STYLE.values()))
    unique = sorted(set(texts))
    hits = []
    count = 0
    proc = subprocess.Popen(["git", "-C", str(ROOT), "archive", DELIVERY], stdout=subprocess.PIPE)
    with tarfile.open(fileobj=proc.stdout, mode="r|") as archive:
        for member in archive:
            if not member.isfile():
                continue
            data = archive.extractfile(member).read().decode("utf-8", errors="ignore").casefold()
            count += 1
            for text in unique:
                if text.casefold() in data:
                    hits.append({"text": text, "path": member.name})
    assert proc.wait() == 0
    return {"delivery": DELIVERY, "files_read": count, "entries": len(texts),
            "unique_full_texts": len(unique), "case_insensitive_substring_hits": hits,
            "limitation": "No full-text repeat does not prove semantic independence, authorship timing, or race generalization."}


def constants_and_models(manifest) -> dict:
    prior = "0e4b26de57be8548a31923ce86f174501ec97a97"
    by_family = {}
    policies = []
    for row in manifest["candidates"]:
        path = row["artifact"]
        data = (ROOT / path).read_bytes()
        tree = ast.parse(data)
        old_tree = ast.parse(git("show", f"{prior}:{path}"))
        def strings(t):
            return {n.value for n in ast.walk(t) if isinstance(n, ast.Constant)
                    and isinstance(n.value, str) and len(n.value) >= 60}
        model = [ast.dump(n, include_attributes=False) for n in ast.walk(tree)
                 if isinstance(n, ast.ClassDef) and n.name == "InferenceModelPolicy"]
        old_model = [ast.dump(n, include_attributes=False) for n in ast.walk(old_tree)
                     if isinstance(n, ast.ClassDef) and n.name == "InferenceModelPolicy"]
        policies.append({"path": path, "one_policy_class": len(model) == 1,
                         "policy_matches_previous_delivery": model == old_model})
        by_family.setdefault(row["family"], []).append((path, strings(tree), strings(old_tree)))
    comparisons = []
    for family, pair in by_family.items():
        left, right = pair
        current = left[1] & right[1]
        previous = left[2] & right[2]
        comparisons.append({"family": family, "paths": [left[0], right[0]],
                            "current_shared_count": len(current), "previous_shared_count": len(previous),
                            "added_shared_constants": sorted(current - previous),
                            "removed_shared_constants": sorted(previous - current)})
    return {"previous_delivery": prior, "criterion": "unique AST string constants of >=60 characters",
            "comparisons": comparisons, "inference_policies": policies}


def public_contract() -> dict:
    reference = ROOT.parents[1] / "public/oro"
    fixture = reference / "trajectory-viewer/tests/fixtures/oro-episodes/TF5-ranking-200000.json"
    payload = fixture.read_bytes()
    episode = json.loads(payload)["episode"]
    return {"reference_commit": git("rev-parse", "HEAD", root=reference).decode().strip(),
            "reference_tracked_status": git("status", "--porcelain=v1", "--untracked-files=no", root=reference).decode(),
            "fixture": str(fixture), "fixture_sha256": hashlib.sha256(payload).hexdigest(),
            "query": episode["bootstrap"]["policy_view"]["query"],
            "q07_adaptation": {"path": "notes/review-evidence/wesley-probes/round7-5447b8e/multi/q07_pareto.py",
                                "query_unit": "credits", "source_amount": 12599,
                                "injected_budget_value": 20000,
                                "injected_budget_quote": "12599 credits",
                                "omits": "and I'd rather not overspend for size alone"},
            "q12_uses_same_adapted_query_and_injected_budget": True}


def main() -> None:
    assert git("rev-parse", "HEAD").decode().strip() == START
    assert not git("status", "--porcelain=v1", "--untracked-files=no")
    inventory = tracked_inventory(START)
    save("before.json", {"commit": START, "tracked_count": len(inventory), "files": inventory})
    manifest = json.loads((ROOT / "miners/six-candidates.json").read_bytes())
    candidates = []
    for row in manifest["candidates"]:
        data = (ROOT / row["artifact"]).read_bytes()
        source = (ROOT / row["source"]["path"]).read_bytes()
        candidates.append({"artifact": row["artifact"], "source": row["source"]["path"],
                           "implementation_id": row["implementation_id"], "bytes": len(data),
                           "sha256": hashlib.sha256(data).hexdigest(), "source_equal": data == source,
                           "manifest_matches": hashlib.sha256(data).hexdigest() == row["source"]["sha256"],
                           "below_900000_bytes": len(data) < 900000})
    save("targets.json", {"review_commit": START, "delivery": DELIVERY,
                          "build_inputs_commit": manifest["source_commit"], "candidates": candidates})
    save("corpus-scan.json", corpus_scan())
    save("constants-and-models.json", constants_and_models(manifest))
    save("public-tf5-contract.json", public_contract())
    checks = []
    for name, args in [
        ("six-check", ["python3", "prepare_six_miners.py", "--check"]),
        ("history-check", ["python3", "review_history.py", "--check"]),
        ("structure", ["python3", "candidate_structure.py"]),
        ("delivery-check", ["python3", "verify_strategy_delivery.py", "--output",
                            str((OUT / "strategy-delivery-validation.json").relative_to(ROOT))]),
    ]:
        checks.append(run_check(name, args))
    save("shared-checks.json", checks)
    assert all(c["exit_code"] == 0 for c in checks), checks
    print(json.dumps({"authenticated_original_paths": len(inventory), "checks": checks}, indent=2))


if __name__ == "__main__":
    main()
