"""Read-only checks for the R16 planning record; never builds or runs miners."""

import argparse
import ast
import datetime
import hashlib
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DOCS = [
    REPO / "notes/six-candidate-r16-assessment.md",
    REPO / "notes/kevin-wesley-anthony-r16-feedback.md",
    REPO / "notes/six-candidate-r16-update-plan.md",
]


def command(args, cwd=REPO):
    result = subprocess.run(args, cwd=cwd, capture_output=True, check=False)
    return result


def verify(pending_output=None):
    checks = []

    def check(name, passed, detail):
        checks.append({"check": name, "passed": bool(passed), "detail": detail})

    inventory = json.loads((HERE / "review-inputs.json").read_text())
    start = inventory["assessment_starting_commit"]
    errors = []
    for row in inventory["input_files"]:
        data = (REPO / row["path"]).read_bytes()
        original = command(["git", "show", f"{start}:{row['path']}"])
        if (len(data) != row["bytes"]
                or hashlib.sha256(data).hexdigest() != row["sha256"]
                or original.returncode or data != original.stdout):
            errors.append(row["path"])
    check("bound_inputs_unchanged", not errors,
          {"inputs": len(inventory["input_files"]), "errors": errors})

    tracked = command(["git", "diff", "--name-only", start, "--"])
    changed = tracked.stdout.decode().splitlines()
    allowed = {str(p.relative_to(REPO)) for p in DOCS}
    unexpected = [p for p in changed if p not in allowed
                  and not p.startswith("notes/six-candidate-r16-assessment/")]
    check("no_existing_source_or_evidence_changes", not unexpected and not tracked.returncode,
          {"unexpected": unexpected})

    files = sorted(p for p in HERE.rglob("*") if p.is_file())
    errors = []
    parsed = 0
    for path in files:
        try:
            if path.suffix == ".json":
                json.loads(path.read_text())
                parsed += 1
            elif path.suffix == ".jsonl":
                for line in path.read_text().splitlines():
                    if line.strip():
                        json.loads(line)
                parsed += 1
            elif path.suffix == ".py":
                ast.parse(path.read_text(), filename=str(path))
        except Exception as exc:
            errors.append({"path": str(path.relative_to(REPO)), "error": str(exc)})
    check("structured_evidence_and_python_syntax", not errors,
          {"structured_files": parsed, "errors": errors})

    errors = []
    link_count = 0
    pending_links = []
    for path in DOCS + [p for p in files if p.suffix == ".md"]:
        for target in re.findall(r"\]\(([^)]+)\)", path.read_text()):
            if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith("#"):
                continue
            local = unquote(target.strip("<>").split("#", 1)[0])
            link_count += 1
            target_path = (path.parent / local).resolve()
            if local and not target_path.exists():
                if pending_output is not None and target_path == pending_output:
                    pending_links.append(str(target_path.relative_to(REPO)))
                else:
                    errors.append({"path": str(path.relative_to(REPO)), "target": target})
    check("local_markdown_links", not errors,
          {"local_links": link_count, "pending_self_output_links": pending_links,
           "errors": errors})

    expected = {}
    for family in ("single", "multi", "mixed"):
        for row in json.loads((HERE / family / "findings.json").read_text())["findings"]:
            expected[(family, row["id"])] = row["status"]
    coverage = json.loads((HERE / "plan-coverage.json").read_text())["findings"]
    actual = {(r["family"], r["finding_id"]): r["disposition"] for r in coverage}
    plan = DOCS[2].read_text()
    valid_packages = all(re.search(r"^## " + p + r"\b", plan, re.M)
                         for r in coverage for p in r["plan_packages"])
    check("complete_plan_coverage", len(coverage) == len(actual) == 72
          and expected == actual and valid_packages, {"findings": len(actual)})

    manifest = json.loads((HERE / "checksums.json").read_text())
    errors = []
    manifest_paths = set()
    for row in manifest["files"]:
        path = REPO / row["path"]
        data = path.read_bytes()
        manifest_paths.add(path.resolve())
        if len(data) != row["bytes"] or hashlib.sha256(data).hexdigest() != row["sha256"]:
            errors.append(row["path"])
    expected_paths = {p.resolve() for p in files + DOCS
                      if p.name != "checksums.json" and p.resolve() != pending_output}
    check("assessment_manifest_integrity", not errors and manifest_paths == expected_paths,
          {"files": len(manifest_paths), "hash_errors": errors,
           "inventory_matches": manifest_paths == expected_paths,
           "pending_self_output": str(pending_output.relative_to(REPO))
           if pending_output is not None else None})

    for args in (["python3", "prepare_six_miners.py", "--check"],
                 ["python3", "review_history.py", "--check"]):
        result = command(args)
        check(" ".join(args), not result.returncode,
              {"exit_code": result.returncode,
               "stdout": result.stdout.decode(), "stderr": result.stderr.decode()})

    public = REPO.parent.parent / "public/oro"
    pub_head = command(["git", "rev-parse", "HEAD"], cwd=public)
    pub_status = command(["git", "status", "--porcelain"], cwd=public)
    check("public_reference_pinned_clean", not pub_head.returncode and not pub_status.returncode
          and pub_head.stdout.decode().strip() == inventory["public_reference_commit"]
          and not pub_status.stdout.strip(),
          {"commit": pub_head.stdout.decode().strip(), "status": pub_status.stdout.decode()})

    secret_pattern = re.compile(rb"(?:sk-or-v1-[0-9a-fA-F]{40,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)")
    suspect = [str(p.relative_to(REPO)) for p in files + DOCS
               if p.name != Path(__file__).name and secret_pattern.search(p.read_bytes())]
    check("no_matching_credentials_in_new_record", not suspect, {"suspect_paths": suspect})
    head = command(["git", "rev-parse", "HEAD"])
    return {
        "schema_version": 1,
        "recorded_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "assessment_starting_commit": start,
        "checked_head": head.stdout.decode().strip(),
        "implementation_performed": False,
        "full_test_suite_rerun": False,
        "paid_or_live_validation_performed": False,
        "all_checks_passed": all(row["passed"] for row in checks),
        "checks": checks,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = verify(args.output.resolve() if args.output else None)
    if args.output:
        with args.output.open("x", encoding="utf-8") as handle:
            json.dump(report, handle, indent=2)
            handle.write("\n")
    print(json.dumps({"all_checks_passed": report["all_checks_passed"],
                      "checks": [{"check": r["check"], "passed": r["passed"]}
                                 for r in report["checks"]]}, indent=2))
    raise SystemExit(0 if report["all_checks_passed"] else 1)


if __name__ == "__main__":
    main()
