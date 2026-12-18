"""Build and check the fork_1 artifact (the fork of VENUS v10; formerly forks/venus/).

Reads the working source ``forks/fork_1/agent.py`` and writes the working
artifact ``forks/fork_1/dist/agent.py`` with no transform. With --freeze, after
every gate passes and the source is committed, it writes the line's next
version file ``agent_vN.py`` and its record ``agent_vN.json`` (AGENTS.md,
"Version directories for forks and X agents"). Version files are never edited.

Checks (AGENTS.md, "Public-winner fork submissions"):
  * strict UTF-8, ``ast.parse``, an ``agent_main`` entry point;
  * artifact below 900,000 bytes;
  * ORO security and integrity rules: prohibited imports and calls, writes;
  * no task identity: the public goal ids and goal texts of the local worlds;
  * similarity with ``candidate_structure.py`` metrics against the unmodified
    source, the source's own public ancestor, the six candidates and (with
    --all-public) every public agent archived under winners/. The 0.98 ceiling
    applies to unpublished artifacts only (the six candidates and the other
    forks): AGENTS.md, fork rule 3, counts no public code against a miner and
    records similarity to the source as a measurement (the user, December 14,
    2026, after fork_3 v0 kept its public source's prompts at 0.987).

Usage: python3 -I forks/fork_1/build_fork.py [--all-public] [--json PATH] [--freeze --label BUILD]
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
LINES = {
    "fork_1": {"describe": "fork_1 (fork of VENUS v10)", "control": "forks/fork_1/control/agent.py", "control_slot": "venus_v10",
               "ancestor": "winners/agents/06b048c5-a05b-7694-8000-d7696e869b7a/agent.py", "ancestor_slot": "sarabande_v1"},
    "fork_2": {"describe": "fork_2 (fork of sasu_v8)",
               "control": "winners/research/consistency-2026-12-09/sources/06b18422-cab0-7988-8000-c61201e76116/agent.py",
               "control_slot": "sasu_v8",
               "ancestor": "winners/research/consistency-2026-12-09/sources/06b0b206-c76e-7149-8000-8b5db213d16e/agent.py",
               "ancestor_slot": "sasu_v1"},
    "fork_3": {"describe": "fork_3 (fork of XING v2)",
               "control": "winners/research/xing-lineage-2026-12-14/sources/06b1adc2-b034-7c57-8000-8e1f4caa8b0e/agent.py",
               "control_slot": "xing_v2",
               "ancestor": "winners/research/xing-lineage-2026-12-14/sources/06b18535-f9a0-7a43-8000-965290ec5bd9/agent.py",
               "ancestor_slot": "a_v4"},
    "fork_4": {"describe": "fork_4 (fork of Hero v1)",
               "control": "winners/research/hero-2026-12-17/sources/06b1d486-c5b2-70e7-8000-2336ebb6c310/agent.py",
               "control_slot": "hero_v1", "ancestor": None, "ancestor_slot": None},
    "fork_5": {"describe": "fork_5 (fork of MAGIC v3)",
               "control": "winners/research/magic-2026-12-18/sources/06b1ecfd-1371-786f-8000-5b873eb45357/agent.py",
               "control_slot": "magic_v3", "ancestor": None, "ancestor_slot": None},
}
LINE = "fork_1"
FORK = ROOT / "forks" / LINE
SOURCE = FORK / "agent.py"
CONTROL = ROOT / LINES[LINE]["control"]
DIST = FORK / "dist" / "agent.py"
LIMIT = 900_000
SIMILARITY_CEILING = 0.98
ANCESTOR = ROOT / LINES[LINE]["ancestor"]


def use_line(name: str) -> None:
    global LINE, FORK, SOURCE, CONTROL, DIST, ANCESTOR
    LINE = name
    FORK = ROOT / "forks" / name
    SOURCE, DIST = FORK / "agent.py", FORK / "dist" / "agent.py"
    CONTROL = ROOT / LINES[name]["control"]
    ANCESTOR = ROOT / LINES[name]["ancestor"] if LINES[name]["ancestor"] else None
SIX = ROOT / "miners" / "six-candidates.json"

sys.path.insert(0, str(ROOT))
import candidate_structure as cs  # noqa: E402

BANNED_MODULES = {"os", "posix", "nt", "subprocess", "commands", "socket", "http", "urllib", "requests", "ctypes",
                  "cffi", "pickle", "shutil", "base64", "binascii", "codecs", "zlib"}
ALLOWED_SUBMODULES = {"os.path", "urllib.parse"}
BANNED_CALLS = {"eval", "exec", "__import__", "compile"}


def compact(text: str) -> str:
    tree = ast.parse(text)
    protected = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Constant, ast.JoinedStr)) and getattr(node, "end_lineno", None) and node.end_lineno > node.lineno:
            protected.update(range(node.lineno + 1, node.end_lineno + 1))
    out = []
    for number, line in enumerate(text.splitlines(keepends=True), 1):
        if number in protected:
            out.append(line)
            continue
        body = line.lstrip(" ")
        width = len(line) - len(body)
        out.append(" " * (width // 4 + width % 4) + body)
    return "".join(out)


def same_ast(a: str, b: str) -> bool:
    return ast.dump(ast.parse(a), include_attributes=False) == ast.dump(ast.parse(b), include_attributes=False)


def security(tree: ast.AST) -> list[str]:
    faults = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                top = alias.name.split(".")[0]
                if top in BANNED_MODULES and alias.name not in ALLOWED_SUBMODULES:
                    faults.append(f"import {alias.name} (line {node.lineno})")
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if module.split(".")[0] in BANNED_MODULES and module not in ALLOWED_SUBMODULES:
                if not (module in ("os", "posix") and all(a.name in ("getenv", "environ") for a in node.names)):
                    faults.append(f"from {module} import (line {node.lineno})")
        elif isinstance(node, ast.Call):
            bare = node.func.id if isinstance(node.func, ast.Name) else ""
            name = bare or (node.func.attr if isinstance(node.func, ast.Attribute) else "")
            if bare in BANNED_CALLS:
                faults.append(f"call {name}() (line {node.lineno})")
            if name in ("open", "write_text", "write_bytes", "unlink", "rmdir", "chmod", "symlink_to", "hardlink_to"):
                faults.append(f"file operation {name}() (line {node.lineno})")
    return faults


def dunder_strings(tree: ast.AST) -> list[str]:
    """String constants shaped like dunder names (they can read as dynamic-import evasion)."""
    return [f"dunder-like string {n.value!r} (line {n.lineno})" for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and re.fullmatch(r"__\w+__", n.value)
            and n.value not in ("__main__",)]


def explanatory_text(text: str) -> list[str]:
    """Docstrings, bare string statements and comments: submitted miners carry no text that explains their design or lineage."""
    import io
    import tokenize
    tree = ast.parse(text)
    found = [f"docstring in {getattr(n, 'name', 'module')} (line {n.body[0].lineno})" for n in ast.walk(tree)
             if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and n.body
             and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant) and isinstance(n.body[0].value.value, str)]
    firsts = {id(n.body[0]) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and n.body}
    found += [f"bare string statement (line {n.lineno})" for n in ast.walk(tree)
              if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str) and id(n) not in firsts]
    found += [f"comment (line {t.start[0]})" for t in tokenize.generate_tokens(io.StringIO(text).readline) if t.type == tokenize.COMMENT]
    return found


IDENTITY_LIST = ROOT / "release" / "identity-list.json"
FORK_EXTRA = ("tally",)


def team_identity(tree: ast.AST) -> tuple[list[str], list[str]]:
    """Whole-string and token matches of the approved team identity list (AGENTS.md, December 9 rule).

    Uses release/identity-list.json, the list the X release gate uses, plus this fork's earlier persona
    name. Returns (failures, accepted collisions); a collision counts only for the kinds the list declares.
    """
    data = json.loads(IDENTITY_LIST.read_text())
    entries = {e["value"].casefold(): e for e in data["entries"]}
    for extra in FORK_EXTRA:
        entries.setdefault(extra, {"value": extra, "category": "fork persona", "token": True})
    patterns = [(p["name"], re.compile(p["regex"], re.I), p.get("token")) for p in data.get("patterns", [])]
    collisions = {(c["value"].casefold(), kind) for c in data.get("collisions", []) for kind in c["kinds"]}
    failures, accepted = [], []

    def matches(value: str):
        key = value.casefold()
        found = [entries[key]["value"]] if key in entries else []
        found += [name for name, rx, _ in patterns if rx.fullmatch(value)]
        for entry in entries.values():
            if entry.get("token") and entry["value"].casefold() != key and re.search(
                    r"(?<![A-Za-z0-9])" + re.escape(entry["value"]) + r"(?![A-Za-z0-9])", value, re.I):
                found.append(entry["value"])
        for name, rx, token in patterns:
            if token and re.search(r"(?<![A-Za-z0-9])(?:" + rx.pattern + r")(?![A-Za-z0-9])", value, re.I) and not rx.fullmatch(value):
                found.append(name)
        return found

    for node in ast.walk(tree):
        items = []
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            items.append(("string", node.value.strip()))
        elif isinstance(node, ast.Name):
            items.append(("identifier", node.id))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            items.append(("identifier", node.name))
        elif isinstance(node, ast.Attribute):
            items.append(("identifier", node.attr))
        elif isinstance(node, ast.arg):
            items.append(("identifier", node.arg))
        elif isinstance(node, ast.keyword) and node.arg:
            items.append(("identifier", node.arg))
        for kind, value in items:
            for hit in matches(value):
                line = getattr(node, "lineno", "?")
                text = f"{kind} {value[:40]!r} matches {hit!r} (line {line})"
                (accepted if (hit.casefold(), kind) in collisions else failures).append(text)
    return sorted(set(failures)), sorted(set(accepted))


def new_identity(tree: ast.AST) -> tuple[list[str], list[str]]:
    """Identity matches the fork adds, and those already present in the unmodified public source (its own names)."""
    found, _ = team_identity(tree)
    strip = lambda text: re.sub(r" \(line \d+\)$", "", text)
    inherited = {strip(t) for t in team_identity(ast.parse(CONTROL.read_text()))[0]} if CONTROL.exists() else set()
    return sorted({strip(t) for t in found} - inherited), sorted({strip(t) for t in found} & inherited)


def identities(text: str) -> list[str]:
    sys.path.insert(0, str(ROOT / "tests"))
    import r16_live_worlds as r16
    found = []
    for goal_id in r16.GOAL_SPECS:
        if str(goal_id) in text:
            found.append(f"goal id {goal_id}")
    for spec in r16.GOAL_SPECS.values():
        for value in spec.values():
            for fragment in re.findall(r"[^.!?\n]{40,}", str(value)):
                if fragment.strip() and fragment.strip() in text:
                    found.append("goal text: " + fragment.strip()[:60])
    if re.search(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", text):
        found.append("UUID literal")
    return found


def features(path: Path):
    """The per-file fingerprints of candidate_structure.audit, computed for one file."""
    payload = path.read_bytes()
    tree = ast.parse(payload.decode("utf-8", errors="strict"))
    structures = cs.shingles([type(node).__name__ for node in ast.walk(cs.canonical(payload))], 12)
    functions: dict[str, list[str]] = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and sum(1 for _ in ast.walk(node)) >= 25:
            normalized = cs.CanonicalStructure().visit(cs.copy.deepcopy(node))
            digest = hashlib.sha256(ast.dump(normalized, include_attributes=False).encode()).hexdigest()
            functions.setdefault(digest, []).append(node.name)
    prompts = "\n".join(n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and len(n.value) >= 200)
    return structures, functions, cs.shingles(re.findall(r"\w+", prompts.casefold()), 7)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all-public", action="store_true", help="Also compare against every archived public agent.")
    parser.add_argument("--json", type=Path, help="Write the report here.")
    parser.add_argument("--freeze", action="store_true", help="After every gate passes, write the next version file and its record.")
    parser.add_argument("--label", help="Build name for the version record, for example R5.2.")
    parser.add_argument("--version", type=int, help="With --freeze: the version number to write, only where the user decided a number other than the next (it must exceed every existing one).")
    parser.add_argument("--line", default="fork_1", choices=sorted(LINES), help="Fork line to build (its directory under forks/).")
    args = parser.parse_args()
    use_line(args.line)
    if (FORK / "RETIRED").is_file():
        parser.error(f"{LINE} is retired. Builds and freezes are disabled.")

    raw = SOURCE.read_bytes()
    text = raw.decode("utf-8", errors="strict")
    built = text
    DIST.parent.mkdir(parents=True, exist_ok=True)
    DIST.write_bytes(built.encode("utf-8"))
    payload = DIST.read_bytes()
    tree = ast.parse(payload.decode("utf-8", errors="strict"))
    report = {
        "source_bytes": len(raw), "artifact": str(DIST.relative_to(ROOT)), "artifact_bytes": len(payload),
        "artifact_sha256": hashlib.sha256(payload).hexdigest(), "limit_bytes": LIMIT,
        "size_ok": len(payload) < LIMIT,
        "agent_main": any(isinstance(n, ast.FunctionDef) and n.name == "agent_main" for n in tree.body),
        "security_faults": security(tree) + dunder_strings(tree), "identity_findings": identities(payload.decode()),
        "explanatory_text": explanatory_text(payload.decode()), "team_identity": new_identity(tree)[0], "identity_inherited_from_source": new_identity(tree)[1],
        "identity_collisions_accepted": team_identity(tree)[1],
    }
    rows = [{"artifact": str(DIST.relative_to(ROOT)), "family": "fork", "slot": LINE},
            {"artifact": str(CONTROL.relative_to(ROOT)), "family": "source", "slot": LINES[LINE]["control_slot"]}]
    if ANCESTOR is not None:
        rows.append({"artifact": str(ANCESTOR.relative_to(ROOT)), "family": "public", "slot": LINES[LINE]["ancestor_slot"]})
    for other in sorted(LINES):
        if other == LINE:
            continue
        base = ROOT / "forks" / other
        for path in [base / "dist" / "agent.py"] + sorted(base.glob("agent_v*.py")):
            if path.exists():
                rows.append({"artifact": str(path.relative_to(ROOT)), "family": "other_fork", "slot": f"{other}.{path.stem if path.parent == base else 'dist'}"})
    rows += [{"artifact": c["artifact"], "family": "team", "slot": c["family"] + "." + c["slot"]}
             for c in json.loads(SIX.read_text())["candidates"]]
    if args.all_public:
        seen = {p.resolve() for p in (ANCESTOR, CONTROL) if p is not None}
        for path in sorted((ROOT / "winners").rglob("agent.py")):
            if path.resolve() in seen or "06b14521-bc31-7f42-8000-069331c82c0b" in str(path):
                continue
            seen.add(path.resolve())
            rows.append({"artifact": str(path.relative_to(ROOT)), "family": "public", "slot": path.parent.name})
    pairs = []
    mine = features(ROOT / rows[0]["artifact"])
    for row in rows[1:]:
        try:
            theirs = features(ROOT / row["artifact"])
        except (SyntaxError, UnicodeDecodeError, ValueError):
            continue
        a, fa, pa = mine
        b, fb, pb = theirs
        pairs.append({"against": row["family"] + "." + row["slot"],
                      "structural_jaccard": round(len(a & b) / len(a | b), 6) if a | b else None,
                      "prompt_jaccard": round(len(pa & pb) / len(pa | pb), 6) if pa | pb else None,
                      "identical_functions": sum(len(fa[k]) * len(fb[k]) for k in set(fa) & set(fb))})
    pairs.sort(key=lambda p: -(p["structural_jaccard"] or 0))
    report["compared"] = len(pairs)
    report["similarity"] = pairs[:12]
    unpublished = [p for p in pairs if not p["against"].startswith(("source.", "public."))]
    worst_code = max((p["structural_jaccard"] or 0 for p in unpublished), default=0)
    worst_prompt = max((p["prompt_jaccard"] or 0 for p in unpublished), default=0)
    report["similarity_ceiling_scope"] = "unpublished artifacts only (the team's and the other forks'); source and public values are measured, not binding"
    report["similarity_worst_unpublished"] = {"structural_jaccard": worst_code, "prompt_jaccard": worst_prompt}
    report["similarity_ok"] = worst_code <= SIMILARITY_CEILING and worst_prompt <= SIMILARITY_CEILING
    report["ok"] = bool(report["size_ok"] and report["agent_main"] and not report["security_faults"] and not report["explanatory_text"]
                        and not report["identity_findings"] and not report["team_identity"] and report["similarity_ok"])
    encoded = json.dumps(report, indent=1)
    if args.json:
        args.json.write_text(encoded + "\n")
    print(encoded)
    if args.freeze:
        freeze(report, args)


def freeze(report: dict, args) -> None:
    import datetime
    import subprocess
    if not report["ok"]:
        raise SystemExit("freeze refused: a gate failed")
    if not args.label:
        raise SystemExit("freeze refused: give --label with the build name")
    git = ["git", "-c", f"safe.directory={ROOT}", "-C", str(ROOT)]
    if subprocess.run(git + ["status", "--porcelain", "--", str(SOURCE)], capture_output=True, text=True, check=True).stdout.strip():
        raise SystemExit("freeze refused: commit the working source first")
    commit = subprocess.run(git + ["rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    payload = DIST.read_bytes()
    digest = hashlib.sha256(payload).hexdigest()
    numbers = sorted(int(p.stem[len("agent_v"):]) for p in FORK.glob("agent_v*.py") if p.stem[len("agent_v"):].isdigit())
    for n in numbers:
        if hashlib.sha256((FORK / f"agent_v{n}.py").read_bytes()).hexdigest() == digest:
            raise SystemExit(f"freeze refused: these bytes are already version {n}")
    version = numbers[-1] + 1 if numbers else 0
    if getattr(args, "version", None) is not None:
        if args.version < version:
            raise SystemExit(f"freeze refused: --version {args.version} is not above the existing versions")
        version = args.version
    target, record = FORK / f"agent_v{version}.py", FORK / f"agent_v{version}.json"
    if target.exists() or record.exists():
        raise SystemExit(f"freeze refused: version {version} exists")
    target.write_bytes(payload)
    summary = {k: report[k] for k in ("size_ok", "agent_main", "security_faults", "identity_findings", "team_identity",
                                      "identity_collisions_accepted", "explanatory_text", "similarity_ok", "ok", "compared")}
    record.write_text(json.dumps({
        "version": version, "line": LINES[LINE]["describe"], "build": args.label,
        "completed": datetime.datetime.now(datetime.timezone.utc).date().isoformat(), "build_commit": commit,
        "source": {"path": str(SOURCE.relative_to(ROOT)), "sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                   "same_bytes_as_artifact": SOURCE.read_bytes() == payload},
        "artifact": {"bytes": len(payload), "sha256": digest}, "version_file": str(target.relative_to(ROOT)),
        "gates": dict(summary, report=str(args.json) if args.json else None),
        "paid_evaluations": [], "submissions": [], "status": "not submitted",
        "notes": "This record is never edited. Later paid evaluations and submissions are listed in README.md and in their own records, which name this version file.",
    }, indent=1) + "\n")
    print(f"frozen as version {version}: {target.relative_to(ROOT)} ({len(payload)} bytes, {digest})")


if __name__ == "__main__":
    main()
