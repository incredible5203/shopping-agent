"""Materialize isolated control/current trees for the R17 paired gate (copied from R16; R17 changes noted below).

Adapted from the R15 materializer (notes/six-candidate-r15-remediation/paired).
R16 differences:

* The control is a recorded parameter. The R16 primary control is the reviewed
  delivery `497a90f0`, bound to its exact source commit `73beee99`: the six
  source objects at the control commit must be byte-equal to the six generated
  artifacts at the artifact commit, and the binding is recorded. `62b7640` (or
  any commit) may be used as an additional historical comparator by passing it
  as `--control-commit` without an artifact binding.
* The current side is a committed source commit (`--current-commit`) or, only
  for diagnostics, a working-tree snapshot.
* `notes/submissions` is an adapted real copy (zero-score analysis probes).
* Restore declarations are materialized, never executed: every
  `git_show <rev>:<implementations path> "$HERE/<dest>"` line of Kevin's
  `restore_old_agents.sh` scripts and the three declared
  `45208916:miners/<family>/agent.py` objects of Anthony's R16
  `restore_submitted.sh` are written from immutable Git objects into the
  adapted archive copy (identical in both trees), with SHA-256 recorded and
  Anthony's printed expected prefixes verified.

Both trees otherwise receive byte-identical snapshots of every shared input
(tests, top-level modules, miners, implementations, adapted reviewer copies,
paired replays). Each tree's six miners/ artifact filenames hold that tree's
source bytes. Each tree has a fresh Git repository reading the real objects via
alternates (the real repository is never opened for writing). Absolute private
root literals in adapted copies are routed through ORO_PAIRED_ROOT, and only
the exact pin rules in adaptation-rules.json apply; every adapted file keeps
its original/adapted SHA-256 and unified diff.
"""
from __future__ import annotations

import ast
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time

HERE = Path(__file__).resolve().parent
REAL = HERE.parents[2]
PUBLIC = REAL.parents[1] / "public/oro"
# R17: primary control = R16 final sources 4519e72f bound to the e8bb2e5b artifacts.
CONTROL_COMMIT = "4519e72f"
CONTROL_ARTIFACT_COMMIT = "e8bb2e5b"
# Optional comparators (pass as --control-commit with --control-artifact-commit none or their own binding).
COMPARATORS = {"r16_control_73beee99": ("73beee9963a367b0ffc55cb0de64e9221fb033b2", "497a90f0"),
               "r15_control_62b7640": ("62b7640d37e4e0712596035dacef3b8df05b1d28", None)}
SIX = {
    "implementations/single_precision/agent.py": "miners/01_single_precision/agent.py",
    "implementations/single_precision/alternate.py": "miners/01_single_precision/agent_v1.py",
    "implementations/multi_optimizer/agent.py": "miners/02_multi_optimizer/agent.py",
    "implementations/multi_optimizer/alternate.py": "miners/02_multi_optimizer/agent_v1.py",
    "implementations/mixed_adaptive/agent.py": "miners/03_mixed_adaptive/agent.py",
    "implementations/mixed_adaptive/alternate.py": "miners/03_mixed_adaptive/agent_v1.py",
}
ADAPTED_NOTES = ("review-evidence", "wesley-six-candidate-r4-assessment", "submissions", "six-candidate-r17-assessment")
ROOT_LITERAL = re.compile(r"""(?<![A-Za-z0-9_'"])(['"])/work/_tensor/oro/private/oro""")
REPLACEMENT = r"__import__('os').environ['ORO_PAIRED_ROOT']+\1"
IGNORE = shutil.ignore_patterns("__pycache__", ".pytest_cache", "*.pyc")
ANTHONY_R17_CONTROLS = {
    "script": "notes/review-evidence/anthony-probes/r17-e8bb2e5b/restore_controls.sh",
    "objects": [("497a90f0", "miners/01_single_precision/agent.py", "single/old/agent_v19.py", "13ac3680eda8"),
                ("497a90f0", "miners/01_single_precision/agent_v1.py", "single/old/agent_v1_v17.py", "1bd6938830b7")],
}
ANTHONY_SUBMITTED = {
    "script": "notes/review-evidence/anthony-probes/r16-497a90f0/restore_submitted.sh",
    "revision": "45208916",
    "families": {"01_single_precision": "05d0da80be7d", "02_multi_optimizer": "b84e1d7dc3e2", "03_mixed_adaptive": "d8087fdaff96"},
}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def tree_digest(folder: Path) -> dict:
    files = sorted(p for p in folder.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    rows = {str(p.relative_to(folder)): sha(p.read_bytes()) for p in files}
    return {"files": len(rows), "sha256": sha(json.dumps(rows, sort_keys=True).encode())}


def git(*args, cwd=REAL):
    return subprocess.check_output(["git", "-c", "safe.directory=" + str(cwd), "-C", str(cwd), *args])


def adapt_text(relative: str, text: str, rules: list[dict]):
    adapted, count = ROOT_LITERAL.subn(REPLACEMENT, text)
    applied = []
    for rule in rules:
        if rule["path"] == relative:
            assert adapted.count(rule["old"]) == 1, ("adaptation rule does not match exactly once", rule["path"], rule["old"][:80])
            adapted = adapted.replace(rule["old"], rule["new"])
            applied.append(rule["reason"])
    return adapted, count, applied


def build_adapted(staging: Path, rules: list[dict]) -> list[dict]:
    records = []
    for child in ADAPTED_NOTES:
        shutil.copytree(REAL / "notes" / child, staging / "notes" / child, ignore=IGNORE, symlinks=True)
        for path in sorted((staging / "notes" / child).rglob("*.py")):
            relative = str(path.relative_to(staging))
            raw = path.read_bytes()
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                continue
            adapted, count, applied = adapt_text(relative, text, rules)
            if adapted == text:
                continue
            try:
                ast.parse(adapted, filename=relative)
            except SyntaxError:
                records.append({"path": relative, "original_sha256": sha(raw), "status": "left_unadapted_syntax",
                                "root_literals": count})
                continue
            path.write_text(adapted, encoding="utf-8")
            diff = "".join(difflib.unified_diff(text.splitlines(True), adapted.splitlines(True),
                                                "original/" + relative, "adapted/" + relative))
            records.append({"path": relative, "original_sha256": sha(raw), "adapted_sha256": sha(adapted.encode()),
                            "root_literals": count, "pin_rules": applied, "status": "adapted", "diff": diff})
    missing = [rule["path"] for rule in rules if not any(rule["path"] == row["path"] and rule["reason"] in row.get("pin_rules", [])
                                                         for row in records)]
    assert not missing, ("unapplied adaptation rules", missing)
    return records


def restore_declarations(staging: Path) -> list[dict]:
    """Write declared immutable restore objects into the adapted archive copy (never run the scripts)."""
    rows = []
    archive = REAL / "notes/review-evidence"
    for shell in sorted((archive / "kevin-probes").rglob("restore_old_agents.sh")):
        for revision, source, destination in re.findall(
                r'^git_show\s+([0-9a-f]{7,40}):([^\s]+)\s+"\$HERE/([^"\n]+)"', shell.read_text(), re.M):
            assert source.startswith("implementations/") and source.endswith(("/agent.py", "/alternate.py")), source
            data = git("show", revision + ":" + source)
            target = staging / shell.parent.relative_to(REAL) / destination
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                assert target.read_bytes() == data, ("conflicting restore", target)
            target.write_bytes(data)
            rows.append({"declared_by": str(shell.relative_to(REAL)), "git_object": revision + ":" + source,
                         "destination": str(target.relative_to(staging)), "sha256": sha(data), "bytes": len(data)})
    script = REAL / ANTHONY_SUBMITTED["script"]
    text = script.read_text()
    assert ('show "' + ANTHONY_SUBMITTED["revision"] + ':miners/$f/agent.py" > "$HERE/submitted/$f.agent.py"') in text
    assert "for f in " + " ".join(ANTHONY_SUBMITTED["families"]) + "; do" in text
    for family, prefix in ANTHONY_SUBMITTED["families"].items():
        data = git("show", ANTHONY_SUBMITTED["revision"] + ":miners/" + family + "/agent.py")
        assert sha(data).startswith(prefix), (family, sha(data))
        target = staging / script.parent.relative_to(REAL) / "submitted" / (family + ".agent.py")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        rows.append({"declared_by": ANTHONY_SUBMITTED["script"], "git_object": ANTHONY_SUBMITTED["revision"] + ":miners/" + family + "/agent.py",
                     "destination": str(target.relative_to(staging)), "sha256": sha(data), "bytes": len(data),
                     "expected_prefix_verified": prefix})
    script = REAL / ANTHONY_R17_CONTROLS["script"]
    text = script.read_text()
    for revision, source, destination, prefix in ANTHONY_R17_CONTROLS["objects"]:
        assert f'show {revision}:{source} > "$HERE/{destination}"' in text, (script, source)
        data = git("show", revision + ":" + source)
        assert sha(data).startswith(prefix), (source, sha(data))
        target = staging / script.parent.relative_to(REAL) / destination
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        rows.append({"declared_by": ANTHONY_R17_CONTROLS["script"], "git_object": revision + ":" + source,
                     "destination": str(target.relative_to(staging)), "sha256": sha(data), "bytes": len(data),
                     "expected_prefix_verified": prefix})
    return rows


LINK_STATS = {"linked": 0, "copied": 0}


def link_or_copy(source, destination):
    """Copy the bytes; never hardlink into the real repository.

    Hardlinks shared inodes with the live checkout: any in-place write by a
    test inside a tree would modify the real file, and builders that refuse
    multiply-linked outputs (prepare_miners.py checks st_nlink) failed inside
    trees and, while a tree existed, in the real checkout too. Independent
    copies keep each tree isolated while still keeping Path.resolve() inside
    the tree. The name is kept so recorded call sites stay unchanged.
    """
    shutil.copy2(source, destination)
    LINK_STATS["copied"] += 1
    return destination


def sources_at(commit: str) -> dict:
    return {path: git("show", commit + ":" + path) for path in SIX}


def binding(control_commit: str, artifact_commit: str | None, sources: dict) -> dict:
    if not artifact_commit:
        return {"artifact_commit": None, "bound": False}
    rows = {}
    for source, artifact in SIX.items():
        data = git("show", artifact_commit + ":" + artifact)
        rows[artifact] = {"sha256": sha(data), "equals_control_source": data == sources[source]}
    assert all(row["equals_control_source"] for row in rows.values()), ("control source/artifact binding failed", rows)
    return {"artifact_commit": git("rev-parse", artifact_commit).decode().strip(), "bound": True, "artifacts": rows}


def materialize(run_dir: Path, *, control_commit: str = CONTROL_COMMIT, control_artifact_commit: str | None = CONTROL_ARTIFACT_COMMIT,
                current_commit: str | None = None) -> dict:
    run_dir = Path(run_dir).resolve()
    run_dir.mkdir(parents=True, exist_ok=False)
    started = time.time()
    rules_doc = json.loads((HERE / "adaptation-rules.json").read_text())
    staging = run_dir / "_staging"
    staging.mkdir()
    control_full = git("rev-parse", control_commit).decode().strip()
    control_sources = sources_at(control_full)
    control_binding = binding(control_full, control_artifact_commit, control_sources)
    if current_commit:
        current_full = git("rev-parse", current_commit).decode().strip()
        current_sources = sources_at(current_full)
    else:
        current_full = None
        current_sources = {path: (REAL / path).read_bytes() for path in SIX}
    shutil.copytree(REAL / "tests", staging / "tests", ignore=IGNORE)
    shutil.copytree(REAL / "implementations", staging / "implementations", ignore=IGNORE)
    shutil.copytree(REAL / "miners", staging / "miners", ignore=IGNORE)
    shutil.copytree(HERE / "replays", staging / "paired_replays", ignore=IGNORE)
    for name in ("paired_tracer.py", "pytest_paired_trace.py"):
        shutil.copy2(HERE / name, staging / "paired_replays" / name)
    for path in REAL.iterdir():
        if path.is_file() and not path.is_symlink():
            shutil.copy2(path, staging / path.name)
    adaptations = build_adapted(staging, rules_doc["rules"])
    restored = restore_declarations(staging)
    head = git("rev-parse", "HEAD").decode().strip()
    trees = {}
    for side, sources in (("control", control_sources), ("current", current_sources)):
        workspace = run_dir / side / "workspace"
        root = workspace / "private/oro"
        (workspace / "public").mkdir(parents=True)
        os.symlink(PUBLIC, workspace / "public/oro")
        subprocess.check_call(["git", "init", "--quiet", "-b", "master", str(root)])
        (root / ".git/objects/info/alternates").write_text(str(REAL / ".git/objects") + "\n")
        subprocess.check_call(["git", "-C", str(root), "update-ref", "refs/heads/master", head])
        for name in ("tests", "implementations", "miners", "paired_replays"):
            shutil.copytree(staging / name, root / name)
        for path in staging.iterdir():
            if path.is_file():
                shutil.copy2(path, root / path.name)
        (root / "notes").mkdir()
        for child in sorted((REAL / "notes").iterdir()):
            if child.name in ADAPTED_NOTES:
                shutil.copytree(staging / "notes" / child.name, root / "notes" / child.name, symlinks=True)
            elif child.is_dir() and not child.is_symlink():
                # R16/R17: real directory of independent copies (root replaced hard links after a
                # builder conflict), so modules that compute their root
                # with Path(__file__).resolve() (e.g. development_matrix.py) stay inside
                # this tree instead of resolving a symlink to the live working tree.
                shutil.copytree(child, root / "notes" / child.name, symlinks=True, copy_function=link_or_copy,
                                ignore=lambda folder, names: [n for n in names if n == "__pycache__"
                                                              or (n == "paired" and Path(folder).name.endswith("-remediation"))])
                for remediation in ("six-candidate-r15-remediation", "six-candidate-r16-remediation", "six-candidate-r17-remediation"):
                    if child.name == remediation and (child / "paired").exists():
                        os.symlink(child / "paired", root / "notes" / child.name / "paired")
            elif child.is_file() and not child.is_symlink():
                link_or_copy(child, root / "notes" / child.name)
            else:
                os.symlink(child, root / "notes" / child.name)
        os.symlink(REAL / "winners", root / "winners")
        for source, artifact in SIX.items():
            (root / source).write_bytes(sources[source])
            (root / artifact).write_bytes(sources[source])
        trees[side] = {"root": str(root), "sources": {path: {"sha256": sha(data), "bytes": len(data)} for path, data in sources.items()}}
    shared = {name: tree_digest(staging / name) for name in ("tests", "implementations", "miners", "paired_replays")}
    manifest = {
        "control_commit": control_full, "control_binding": control_binding,
        "current_commit": current_full,
        "current_sources_from": ("git objects at " + current_full) if current_full else "working tree snapshot read once at run start (diagnostic only)",
        "repository_head_at_start": head,
        "trees": trees, "shared_inputs": shared,
        "shared_inputs_note": "implementations/ and miners/ digests are of the shared staging copy before each tree's six source/artifact files were overwritten.",
        "adaptations": adaptations, "adapted_notes_children": list(ADAPTED_NOTES), "restored_controls": restored,
        "notes_materialization": {"rule": "adapted children: real copies; other notes children: real directories of independent copies (paths resolve inside the tree; never hard links into the checkout); the R15/R16/R17 remediation paired/ output folders: symlinks",
                                  "files_copied_both_trees": LINK_STATS["copied"]},
        "adaptation_rules_sha256": sha((HERE / "adaptation-rules.json").read_bytes()),
        "public_reference": git("rev-parse", "HEAD", cwd=PUBLIC).decode().strip(),
        "public_reference_clean": not git("status", "--porcelain", cwd=PUBLIC).strip(),
        "seconds": time.time() - started,
    }
    shutil.rmtree(staging)
    return manifest
