"""Materialize isolated control/current trees for the R15 paired gate.

Both trees receive byte-identical copies of the repository inputs taken once at
run start (tests, top-level modules, miners, implementations, adapted reviewer
probe copies and the paired replays). Only the six candidate sources differ:

* control: `git show 62b7640:<source>` (immutable Git objects);
* current: one snapshot of the six working-tree sources read at run start.

Each tree's six generated artifact filenames under miners/ receive that tree's
source bytes, so reviewer helpers that load `miners/<family>/agent*.py` execute
the same candidate as source-mode tests. Each tree has its own fresh Git
repository whose object store reads the real objects through alternates, with
`master` set to the real HEAD (the real repository is never opened or written
by Git; a local clone is avoided because its transport rejects the differently
owned repository). `notes/` children are symlinks to the real read-only notes,
except the adapted directories, which are real copies whose absolute private
root literals are routed through `ORO_PAIRED_ROOT` (identical bytes in both
trees) and whose recorded version pins are relaxed by exact rules. Every
adaptation keeps the original SHA-256, adapted SHA-256 and a unified diff.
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
CONTROL_COMMIT = "62b7640d37e4e0712596035dacef3b8df05b1d28"
SIX = {
    "implementations/single_precision/agent.py": "miners/01_single_precision/agent.py",
    "implementations/single_precision/alternate.py": "miners/01_single_precision/agent_v1.py",
    "implementations/multi_optimizer/agent.py": "miners/02_multi_optimizer/agent.py",
    "implementations/multi_optimizer/alternate.py": "miners/02_multi_optimizer/agent_v1.py",
    "implementations/mixed_adaptive/agent.py": "miners/03_mixed_adaptive/agent.py",
    "implementations/mixed_adaptive/alternate.py": "miners/03_mixed_adaptive/agent_v1.py",
}
ADAPTED_NOTES = ("review-evidence", "wesley-six-candidate-r4-assessment")
ROOT_LITERAL = re.compile(r"""(?<![A-Za-z0-9_'"])(['"])/work/_tensor/oro/private/oro""")
REPLACEMENT = r"__import__('os').environ['ORO_PAIRED_ROOT']+\1"
IGNORE = shutil.ignore_patterns("__pycache__", ".pytest_cache", "*.pyc")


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
            assert adapted.count(rule["old"]) == 1, ("adaptation rule does not match exactly once", rule)
            adapted = adapted.replace(rule["old"], rule["new"])
            applied.append(rule["reason"])
    return adapted, count, applied


def build_adapted(staging: Path, rules: list[dict]) -> list[dict]:
    """Copy each adapted notes child once into staging and rewrite its Python files."""
    records = []
    for child in ADAPTED_NOTES:
        source = REAL / "notes" / child
        target = staging / "notes" / child
        shutil.copytree(source, target, ignore=IGNORE, symlinks=True)
        for path in sorted(target.rglob("*.py")):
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
                compiled = True
            except SyntaxError:
                compiled = False
            if not compiled:
                records.append({"path": relative, "original_sha256": sha(raw), "status": "left_unadapted_syntax",
                                "root_literals": count})
                continue
            path.write_text(adapted, encoding="utf-8")
            diff = "".join(difflib.unified_diff(text.splitlines(True), adapted.splitlines(True),
                                                "original/" + relative, "adapted/" + relative))
            records.append({"path": relative, "original_sha256": sha(raw), "adapted_sha256": sha(adapted.encode()),
                            "root_literals": count, "pin_rules": applied, "status": "adapted", "diff": diff})
    missing = [rule for rule in rules if not any(rule["path"] == row["path"] and rule["reason"] in row.get("pin_rules", []) for row in records)]
    assert not missing, ("unapplied adaptation rules", missing)
    return records


def materialize(run_dir: Path, *, control_commit: str = CONTROL_COMMIT, current_commit: str | None = None) -> dict:
    run_dir = Path(run_dir).resolve()
    run_dir.mkdir(parents=True, exist_ok=False)
    started = time.time()
    rules = json.loads((HERE / "adaptation-rules.json").read_text())["rules"]
    staging = run_dir / "_staging"
    staging.mkdir()
    # One snapshot of every shared input, then identical copies into both trees.
    if current_commit:
        # Null/diagnostic mode: "current" also comes from immutable Git objects.
        current_sources = {path: git("show", current_commit + ":" + path) for path in SIX}
    else:
        current_sources = {path: (REAL / path).read_bytes() for path in SIX}
    control_sources = {path: git("show", control_commit + ":" + path) for path in SIX}
    shutil.copytree(REAL / "tests", staging / "tests", ignore=IGNORE)
    shutil.copytree(REAL / "implementations", staging / "implementations", ignore=IGNORE)
    shutil.copytree(REAL / "miners", staging / "miners", ignore=IGNORE)
    shutil.copytree(HERE / "replays", staging / "paired_replays", ignore=IGNORE)
    for name in ("paired_tracer.py", "pytest_paired_trace.py"):
        shutil.copy2(HERE / name, staging / "paired_replays" / name)
    for path in REAL.iterdir():
        if path.is_file() and not path.is_symlink():
            shutil.copy2(path, staging / path.name)
    adaptations = build_adapted(staging, rules)
    head = git("rev-parse", "HEAD").decode().strip()
    trees = {}
    for side, sources in (("control", control_sources), ("current", current_sources)):
        workspace = run_dir / side / "workspace"
        root = workspace / "private/oro"
        (workspace / "public").mkdir(parents=True)
        os.symlink(PUBLIC, workspace / "public/oro")
        # Fresh repository whose object store reads the real objects through
        # alternates: `git show <commit>:<path>` works, and the real repository
        # is never opened for writing (nor cloned through a transport).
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
            else:
                os.symlink(child, root / "notes" / child.name)
        os.symlink(REAL / "winners", root / "winners")
        for source, artifact in SIX.items():
            (root / source).write_bytes(sources[source])
            (root / artifact).write_bytes(sources[source])
        trees[side] = {"root": str(root), "sources": {path: {"sha256": sha(data), "bytes": len(data)} for path, data in sources.items()}}
    shared = {name: tree_digest(staging / name) for name in ("tests", "implementations", "miners", "paired_replays")}
    manifest = {
        "control_commit": control_commit, "repository_head_at_start": head,
        "current_sources_from": ("git objects at " + current_commit) if current_commit else "working tree snapshot read once at run start",
        "trees": trees, "shared_inputs": shared,
        "shared_inputs_note": "implementations/ and miners/ digests are of the shared staging copy before each tree's six source/artifact files were overwritten.",
        "adaptations": adaptations, "adapted_notes_children": list(ADAPTED_NOTES),
        "adaptation_rules_sha256": sha((HERE / "adaptation-rules.json").read_bytes()),
        "public_reference": git("rev-parse", "HEAD", cwd=PUBLIC).decode().strip(),
        "public_reference_clean": not git("status", "--porcelain", cwd=PUBLIC).strip(),
        "seconds": time.time() - started,
    }
    shutil.rmtree(staging)
    return manifest


if __name__ == "__main__":
    import sys
    print(json.dumps({k: v for k, v in materialize(Path(sys.argv[1])).items() if k != "adaptations"}, indent=2))
