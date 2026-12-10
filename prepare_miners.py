#!/usr/bin/env python3
"""Build readable single-file agents and enforce conservative byte limits."""
from __future__ import annotations

import ast
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MAX_SOURCE_BYTES = 900_000  # Below both common interpretations of documented 1 MB.
APPROVED_MODEL_ROLES = {
    "LIGHT": "anthropic/claude-haiku-5.5",
    "SPECIALIST": "anthropic/claude-sonnet-5",
    "FALLBACK": "openai/gpt-6-luna",
}
IMPLEMENTATIONS = {
    "single_precision": {"id": "single_precision.verification_fsm.v27", "kind": "independent", "sources": ["implementations/single_precision/agent.py"]},
    "multi_optimizer": {"id": "multi_optimizer.constraint_table.v22", "kind": "independent", "sources": ["implementations/multi_optimizer/agent.py"]},
    "mixed_adaptive": {"id": "mixed_adaptive.orchestrator.v40", "kind": "orchestration", "sources": ["implementations/mixed_adaptive/agent.py"], "manifest": "miners/refactor-control.json"},
}
LEGACY_MODULES = ("profile_support.py", "strategy_engine.py", "clarification.py", "decision_support.py", "mining_runtime.py")
FAMILIES = {
    'single_precision': {'directory': '01_single_precision', 'title': 'Single-attribute precision', 'bases': ['06ab8109-0710-7746-8000-ecd14be745d1', '06aa2d6f-df02-7958-8000-680be7bc9809'], 'donors': ['C.RONALDO: observation-driven retrieval', 'hioro: per-attribute verification'], 'enhancements': ['Preserve every hard constraint independently from ranking', 'Runtime fields and source provenance', 'Three initial samples with verification priority']},
    'multi_optimizer': {'directory': '02_multi_optimizer', 'title': 'Multi-attribute optimization', 'bases': ['06abd4ae-ccb0-7c12-8000-e2827802cc51', '06ab8109-0710-7746-8000-ecd14be745d1'], 'donors': ['Destroyer: constraint, ranking and evidence stages', 'C.RONALDO: retrieval coverage'], 'enhancements': ['Request-derived lexicographic and Pareto objectives', 'Unknown units remain unresolved', 'Exact basket arithmetic and scoped payable evidence', 'Four initial samples with comparison priority']},
    'mixed_adaptive': {'directory': '03_mixed_adaptive', 'title': 'Mixed adaptive strategy', 'bases': ['06b105ae-7172-74b7-8000-55560959112a', '06b09b00-4a6a-7ea4-8000-24cdb7213321'], 'donors': ['REIGN: observed search, changes and final checks', 'Ken: question planning, exclusions and references'], 'enhancements': ['Separate request, procedure and basket revisions', 'Fresh evidence required to clear stale facts', 'Exact approval snapshots and question reserves', 'Five initial samples with change and clarification priority']},
}

FEATURE_SOURCES = [{"version": "06b04862-d027-72e3-8000-e940138627b3", "name": "child", "path": "winners/research/raw-leaders/06b04862-d027-72e3-8000-e940138627b3/agent.py", "sha256": "b4261eed9381afbdbf7db3f58e88300ebbea701e5bd0e53c9dd1e670c1d5e74c", "review": "winners/notes/child-hidden-needs-ko.md", "adoption": "Independent observed-field question ledger, one-property questions and item fairness. No learned winner coefficients or claim of established hidden-needs superiority."}]
COMMON_ENHANCEMENTS = ['Observed-field clarification with per-property answer provenance', 'Current item, SKU, quantity and payable-cost eligibility', 'Persistent revisions, explicit field binding and semantic uncertainty', 'Positive product-kind membership and discovered inventory coverage', 'Separate hard-exclusion and optimality evidence', 'Objective-specific dominance, final-total and bounded joint search', 'Canonical requirement/procedure fingerprints and exact approval snapshots', 'Atomic critical patches with field-specific repair diagnostics', 'Dependency-aware queues, bounded inference and identical-envelope recovery', 'Ken-inspired Haiku director, bounded non-thinking Sonnet 5 specialist and Luna recovery', 'Explicit OpenRouter thinking controls and actual usage telemetry', 'Context limits and record-only latency telemetry; no measured performance claim']


def validate_model_contract(source: bytes) -> dict:
    """Check the final current bundle without importing or executing it.

    Frozen v1 sources are verified separately as historical bytes. This check
    applies to current delivery candidates and intentionally rejects old policy.
    Runtime request/response guards and integration tests remain necessary.
    """
    tree = ast.parse(source.decode("utf-8", errors="strict"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store) and node.id == "InferenceModelPolicy" or isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "InferenceModelPolicy":
            raise ValueError("model policy cannot be rebound")
        if not isinstance(node, ast.Constant) or not isinstance(node.value, str):
            continue
        value = node.value
        if re.search(r"deepseek|chutes|gpt-6-sol", value, re.I):
            raise ValueError("unsupported model/provider reference in current submission")
        if re.fullmatch(r"(?:anthropic|openai|deepseek|moonshotai|qwen|z-ai|google|mistralai|x-ai|meta-llama)/[^\s]+", value) and value not in APPROVED_MODEL_ROLES.values():
            raise ValueError("model literal is outside the approved roles")
    policies = [node for node in ast.walk(tree) if isinstance(node, ast.ClassDef) and node.name == "InferenceModelPolicy"]
    if len(policies) != 1 or policies[0] not in tree.body:
        raise ValueError("current submission requires one model policy")
    assignments = {}
    for node in policies[0].body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if isinstance(target, ast.Name):
                    if target.id in assignments:
                        raise ValueError("duplicate model policy assignment")
                    assignments[target.id] = node.value
    for role, expected in APPROVED_MODEL_ROLES.items():
        try:
            value = ast.literal_eval(assignments[role])
        except (KeyError, ValueError, TypeError) as error:
            raise ValueError("model role is not a fixed approved literal") from error
        if value != expected:
            raise ValueError("model role differs from the approved selection")
    controls = assignments.get("OPENROUTER_CONTROLS")
    if not isinstance(controls, ast.Dict) or len(controls.keys) != 3:
        raise ValueError("model controls must contain exactly the three approved roles")
    resolved = {}
    for key, value in zip(controls.keys, controls.values):
        if not isinstance(key, ast.Name) or key.id not in APPROVED_MODEL_ROLES or key.id in resolved:
            raise ValueError("model controls contain an unsupported or duplicate role")
        expected = {"effort": "none"} if key.id == "FALLBACK" else {"enabled": False}
        try:
            actual = ast.literal_eval(value)
        except (ValueError, TypeError) as error:
            raise ValueError("model off control must be a fixed literal") from error
        if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
            raise ValueError("model control does not explicitly disable thinking")
        resolved[key.id] = actual
    return {"provider": "openrouter", "roles": dict(APPROVED_MODEL_ROLES),
            "reasoning_controls": {APPROVED_MODEL_ROLES[role]: value for role, value in resolved.items()},
            "model_override": "approved_roles_only"}


def preflight_source(source: bytes, limit: int = MAX_SOURCE_BYTES) -> dict:
    if len(source) >= limit:
        raise ValueError(f"source is {len(source)} bytes, must be below {limit}")
    text = source.decode("utf-8", errors="strict")
    tree = ast.parse(text)
    prohibited = {"os", "posix", "nt", "subprocess", "commands", "socket", "http", "urllib", "requests", "ctypes", "cffi", "pickle", "shutil", "base64", "binascii", "codecs", "zlib"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import) and any(alias.name.split(".")[0] in prohibited for alias in node.names):
            raise ValueError("unsupported agent import")
        if isinstance(node, ast.ImportFrom):
            module = node.module or ""
            allowed = module == "os" and all(a.name in {"getenv", "environ"} for a in node.names) or module in {"os.path", "urllib.parse"}
            if module.split(".")[0] in prohibited and not allowed:
                raise ValueError("unsupported agent import-from")
            if module in {"profile_support", "strategy_engine", "clarification", "decision_support", "mining_runtime"} or module.startswith("implementations"):
                raise ValueError("submission still depends on private workspace modules")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec", "__import__", "open"}:
            raise ValueError("unsupported dynamic-code/file call")
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if any(isinstance(t, ast.Name) and t.id in {"_DOMAINS", "_DOMAIN_ROUTES", "KNOWN_COLOURS", "NEVER_COLOURS"} for t in targets):
                raise ValueError("fixed product/attribute tables must not enter submission")
    entries = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "agent_main"]
    if len(entries) != 1:
        raise ValueError("submission requires one synchronous agent_main")
    return {"bytes": len(source), "sha256": hashlib.sha256(source).hexdigest(), "safety_limit_bytes": limit, "headroom_bytes": limit-len(source), "utf8": True, "syntax": True, "single_entry_point": True, "local_static_checks": True, "server_acceptance_guaranteed": False}


def legacy_bundle(family: str) -> bytes:
    """Rebuild the original common engine for preservation-fixture checks only."""
    nodes = []
    for filename in LEGACY_MODULES:
        tree = ast.parse((ROOT / filename).read_text())
        for node in tree.body:
            if isinstance(node, ast.ImportFrom) and (node.module == "__future__" or node.module in {"profile_support", "strategy_engine", "clarification", "decision_support"}):
                continue
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                continue
            if isinstance(node, (ast.Assign, ast.AnnAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                if any(isinstance(t, ast.Name) and t.id in {"BUILD_FAMILY", "__all__"} for t in targets):
                    continue
            nodes.append(node)
    header = '"""Private ORO submission. Runtime-derived evidence; no archived agent imports."""\nfrom __future__ import annotations\nBUILD_FAMILY = ' + repr(family) + "\n"
    return (header + ast.unparse(ast.Module(body=nodes, type_ignores=[])) + "\n").encode("utf-8")


def recorded_file(path: Path) -> dict:
    payload = path.read_bytes()
    return {"path": str(path.relative_to(ROOT)), "bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()}


def preserved_control(family: str) -> dict:
    """Verify the original control at its active or migrated immutable path.

    Version two retains the original manifest as a Git-bound witness. Updating
    a snapshot's expected digest cannot silently bless changed control bytes.
    """
    spec = IMPLEMENTATIONS[family]
    manifest_path = ROOT / spec["manifest"]
    record = json.loads(manifest_path.read_text(encoding="utf-8"))
    commit = record.get("source_commit", "")
    version = record.get("schema_version")
    if version not in {1, 2} or record.get("family") != family or not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("invalid preserved control identity")
    expected = {f"miners/{FAMILIES[family]['directory']}/{name}" for name in ("agent.py", "registry.json", "README.md")}
    field = "original_path" if version == 2 else "path"
    if len(record.get("files", [])) != 3 or {row.get(field) for row in record.get("files", [])} != expected:
        raise ValueError("preserved control file set is invalid")
    originals = {}
    if version == 2:
        witness = record.get("previous_manifest", {})
        snapshot = f"miners/{FAMILIES[family]['directory']}/controls/preserved_round3"
        if record.get("snapshot_root") != snapshot or witness.get("path") != snapshot + "/refactor-control.v1.json" or witness.get("original_path") != spec["manifest"] or not re.fullmatch(r"[0-9a-f]{40}", witness.get("source_commit", "")):
            raise ValueError("invalid preserved control migration")
        witness_path = ROOT / witness["path"]
        if witness_path.is_symlink() or not witness_path.resolve().is_relative_to(ROOT.resolve()) or recorded_file(witness_path) != {key: witness[key] for key in ("path", "bytes", "sha256")}:
            raise ValueError("preserved control witness was modified")
        stored = subprocess.run(["git", "cat-file", "blob", witness["source_commit"] + ":" + witness["original_path"]], cwd=ROOT, capture_output=True, check=False)
        if stored.returncode or stored.stdout != witness_path.read_bytes():
            raise ValueError("preserved control witness differs from its committed identity")
        previous = json.loads(witness_path.read_text())
        if previous.get("schema_version") != 1 or previous.get("family") != family or previous.get("source_commit") != commit or previous.get("implementation_id") != record.get("implementation_id"):
            raise ValueError("preserved control migration changes original identity")
        originals = {row["path"]: row for row in previous.get("files", [])}
        if set(originals) != expected or len(previous.get("files", [])) != 3:
            raise ValueError("preserved control witness file set is invalid")
    for row in record["files"]:
        path = ROOT / row["path"]
        identity = {key: row[key] for key in ("path", "bytes", "sha256")}
        original_path = row[field]
        if version == 2:
            prior = originals[original_path]
            if row["path"] != snapshot + "/" + Path(original_path).name or any(row[key] != prior[key] for key in ("bytes", "sha256")):
                raise ValueError("preserved control migration changes original bytes")
        if path.is_symlink() or not path.resolve().is_relative_to(ROOT.resolve()) or recorded_file(path) != identity:
            raise ValueError("preserved control was modified: " + row["path"])
        stored = subprocess.run(["git", "cat-file", "blob", commit + ":" + original_path], cwd=ROOT, capture_output=True, check=False)
        if stored.returncode or stored.stdout != path.read_bytes():
            raise ValueError("preserved control differs from its committed identity")
    return record


def implementation_metadata(family: str) -> dict:
    spec = IMPLEMENTATIONS[family]
    if spec["kind"] == "preserved":
        control = preserved_control(family)
        return {"id": spec["id"], "kind": spec["kind"], "manifest": spec["manifest"], "source_commit": control["source_commit"]}
    metadata = {"id": spec["id"], "kind": spec["kind"], "sources": [recorded_file(ROOT / name) for name in spec.get("sources", LEGACY_MODULES)]}
    if "manifest" in spec:
        control = preserved_control(family)
        metadata["preserved_control"] = {"manifest": spec["manifest"], "implementation_id": control["implementation_id"], "source_commit": control["source_commit"]}
    return metadata


def validate_output_destination(path: Path) -> None:
    """Keep generated writes from aliasing controls or escaping the workspace."""
    if not path.is_relative_to(ROOT) or not path.resolve().is_relative_to(ROOT.resolve()):
        raise ValueError("unsafe generated output destination: " + str(path))
    for ancestor in (path, *path.parents):
        if ancestor.is_symlink():
            raise ValueError("generated output destination contains a symlink: " + str(path))
        if ancestor == ROOT:
            break
    if path.exists() and (not path.is_file() or path.stat().st_nlink != 1):
        raise ValueError("generated output destination is not a single-link regular file: " + str(path))


def bundle(family: str) -> bytes:
    spec = IMPLEMENTATIONS[family]
    if spec["kind"] == "preserved":
        control = preserved_control(family)
        path = next(row["path"] for row in control["files"] if row["path"].endswith("/agent.py"))
        return (ROOT / path).read_bytes()
    if spec["kind"] == "legacy_modules":
        return legacy_bundle(family)
    if spec["kind"] not in {"independent", "orchestration"} or len(spec["sources"]) != 1 or spec["kind"] == "orchestration" and family != "mixed_adaptive":
        raise ValueError("unsupported family source recipe")
    path = ROOT / spec["sources"][0]
    if path.is_symlink() or not path.resolve().is_relative_to(ROOT.resolve()):
        raise ValueError("implementation source must be local")
    payload = path.read_bytes()
    tree = ast.parse(payload.decode("utf-8", errors="strict"))
    policies = [ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "BUILD_FAMILY" for t in node.targets)]
    if policies != [family]:
        raise ValueError("independent implementation has the wrong family")
    if spec["kind"] == "independent" and any(isinstance(node, ast.ClassDef) and node.name in {"LivePlan", "StrategyEngine", "DecisionEvidence"} for node in ast.walk(tree)):
        raise ValueError("independent implementation still embeds the common runtime")
    return payload


def load_development_baselines() -> dict[str, dict]:
    """Verify user-designated frozen baselines without replacing their bytes."""
    manifest = json.loads((ROOT / "miners/baselines.json").read_text())
    rows = manifest.get("entries", [])
    commit = manifest.get("selected_from_commit", "")
    if manifest.get("schema_version") != 1 or len(rows) != len(FAMILIES):
        raise ValueError("development baseline registry must contain exactly three entries")
    if not isinstance(commit, str) or len(commit) != 40 or any(c not in "0123456789abcdef" for c in commit):
        raise ValueError("development baselines require their original full Git commit")
    baselines = {}
    for row in rows:
        family = row.get("family")
        if family not in FAMILIES or family in baselines:
            raise ValueError("development baseline families must be unique and complete")
        folder = Path("miners") / FAMILIES[family]["directory"]
        expected = folder / "baselines/v1/agent.py"
        if row.get("baseline_id") != family + ".v1" or row.get("artifact") != str(expected) or row.get("original_artifact") != str(folder / "agent.py") or row.get("source_commit") != commit:
            raise ValueError("development baseline identity/path does not match its family")
        path = ROOT / expected
        if path.is_symlink() or not path.resolve().is_relative_to(ROOT.resolve()):
            raise ValueError("development baseline must be a local preserved file")
        payload = path.read_bytes()
        if len(payload) != row.get("bytes") or hashlib.sha256(payload).hexdigest() != row.get("sha256"):
            raise ValueError("development baseline was modified: " + family)
        preflight_source(payload)
        tree = ast.parse(payload)
        policies = [ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "BUILD_FAMILY" for target in node.targets)]
        if policies != [family]:
            raise ValueError("development baseline contains the wrong family policy")
        baselines[family] = dict(row)
    return baselines



def render_readme(spec, baseline, source, role, enhancements):
    mechanisms = "\n".join("- " + item for item in spec["donors"] + enhancements)
    return f"""# {spec['title']}

The designated development base is **`{baseline['baseline_id']}`**. Its exact
original bytes are preserved in [baselines/v1/agent.py](baselines/v1/agent.py),
selected from `{baseline['source_commit']}` with SHA-256 `{baseline['sha256']}`.

The current standalone submission candidate is `agent.py`: **{len(source):,}
UTF-8 bytes**, strictly below {MAX_SOURCE_BYTES:,}. Status: `{role}`. Develop
shared sources and rebuild; preserve the frozen base and compare changes with
it. See the [baseline workflow](../../notes/development-baselines-ko.md).

{mechanisms}

The [implementation record](../../notes/wesley-remediation.md) documents the
review fixes, protocol, regression results and remaining semantic limits.
The [model-routing update](../../notes/ken-model-routing-update.md) describes
the default OpenRouter Haiku 5.5 director, bounded Sonnet 5 specialist and
GPT-6 Luna recovery, with explicit thinking OFF on every request. An explicit
non-OpenRouter configuration is rejected before inference. Supported OpenRouter
`SANDBOX_MODEL` overrides pin the model and do not waive specialist limits.
Only those three role models are allowed. The builder and delivery verifier
check the final bundle's model IDs and explicit off controls; responses with
reported model mismatches, errors, refusals or truncated choices are rejected.
These are experimental development candidates. No practice score, paid
inference, live submission or automatic baseline promotion is claimed.

`registry.json` distinguishes the actual `development_baseline`, historical
`baseline_sources`, and independently reviewed `feature_sources`. Winner code
is archived research and is never imported. Child's hidden-needs superiority
remains unproved; no learned winner coefficients are copied. The current
profile guides work and never proves eligibility. There are no fixed product,
attribute or unit tables, or race/validator/calendar switches.

Unknown membership, revised intent, cost, authority or competitive alternatives
remain pending until supported evidence resolves them. Global objectives need
appropriate coverage; bounded joint search may remain unresolved. Static and
offline checks do not certify server acceptance or race performance.
"""


def render_independent_readme(spec, baseline, source, role, implementation):
    mechanism = "verification state machine" if implementation["id"].startswith("single_precision") else "candidate-table constraint and optimization engine" if implementation["kind"] == "independent" else "broad evidence and procedure orchestrator"
    origin = "an independent" if implementation["kind"] == "independent" else "a separately versioned"
    alternate = ROOT / "implementations" / baseline["family"] / "alternate.py"
    alternatives = ""
    if alternate.is_file():
        alternatives = """\n## Two current review candidates\n\n[agent.py](agent.py) retains this repaired architecture.\n[agent_v1.py](agent_v1.py) is the independent alternative, built from\n`implementations/""" + baseline["family"] + """/alternate.py`. The filename was explicitly\nselected by the user; it is not the earlier reviewed v1 snapshot. That original\nis preserved under `controls/reviewed_agent_v1/` with Git witnesses.\nThe [six-candidate manifest](../six-candidates.json) identifies the six current\nreview targets across three families. See the [current repair and validation record](../../notes/six-candidate-r18-remediation.md).\nBuild/check both slots with `python3 prepare_six_miners.py` after the active\nsource/artifact inputs are committed. Neither slot is automatically registered.\n"""
    return f"""# {spec['title']}

Current implementation: **`{implementation['id']}`**, {origin} {mechanism}.
The standalone submission candidate is [agent.py](agent.py): **{len(source):,}
UTF-8 bytes**, strictly below 900,000. Status: `{role}`.

The designated development base remains **`{baseline['baseline_id']}`**;
[baselines/v1/agent.py](baselines/v1/agent.py) retains its original bytes and
SHA-256 `{baseline['sha256']}`. This update reimplements its behavioral
requirements; it does not promote or overwrite the frozen base.

Source provenance and exact hashes are in [registry.json](registry.json).
Edit this family's source under `implementations/`, then rebuild this family:

```bash
python3 prepare_miners.py --families {baseline['family']}
python3 verify_strategy_delivery.py
```

The original mixed adaptive artifact and metadata are preserved in an immutable
snapshot bound by [refactor-control.json](../refactor-control.json). The builder
verifies that snapshot before any active output changes. Single and multi keep
their independent engines; the separately versioned mixed source retains its
own broad orchestration design. There are exactly three active families.

OpenRouter only; approved Haiku 5.5, Sonnet 5 and GPT-6 Luna roles, thinking OFF.
`ORO_MINER_MODEL_PIN` is the explicit approved-model pin for this implementation.
The reference agent's `SANDBOX_MODEL` does not select this miner's models.
Unsupported explicit miner pins/providers stop before calls. The historical
mixed control retains its original configuration contract and known defects.

See the [round-three plan](../../notes/wesley-round3-decisions.md) and
[implementation and validation record](../../notes/round4-remediation.md)
for earlier behavioral coverage, measurements and limitations. The
[semantic and recovery update](../../notes/semantic-recovery-update.md)
records grouped requirements, scoped revisions, result contracts and earlier
validation. The [branch-count decision](../../notes/miner-branch-counts.md)
records three families with two current review options in each family.
Offline checks do not
establish race performance, multi-hotkey originality clearance or server
acceptance. No live submission or automatic baseline promotion is implied.
{alternatives}
""".rstrip() + "\n"


def prepare_outputs(families: list[str] | None = None) -> dict[Path, bytes]:
    """Render and validate selected active outputs without changing any file."""
    selected = list(families) if families is not None else [family for family in FAMILIES if IMPLEMENTATIONS[family]["kind"] != "preserved"]
    if not selected or len(set(selected)) != len(selected) or any(family not in FAMILIES for family in selected):
        raise ValueError("select distinct supported families")
    if any(IMPLEMENTATIONS[family]["kind"] == "preserved" for family in selected):
        raise ValueError("the mixed refactor control is preserved; it cannot be rebuilt")
    development_baselines = load_development_baselines()
    # Verify controls before preparing any selected output. A shared-source
    # update cannot accidentally rewrite or silently bless a modified control.
    for family in FAMILIES:
        if "manifest" in IMPLEMENTATIONS[family]:
            preserved_control(family)
    registry_path = ROOT / "miners/registry.json"
    prior = json.loads(registry_path.read_text(encoding="utf-8")) if registry_path.exists() else {}
    entries = {row["family"]: row for row in prior.get("entries", [])}
    original = json.loads((ROOT / "winners/manifest.json").read_text())
    sources = {r["agent_version_id"]: {"path": f"winners/agents/{r['agent_version_id']}/agent.py", "sha256": r["sha256"], "name": r["agent_name"]} for r in original["agents"]}
    extra_path = ROOT / "winners/research/additional-source-manifest.json"
    if extra_path.exists():
        for r in json.loads(extra_path.read_text())["records"]:
            if r.get("download_status") == "downloaded":
                sources[r["agent_version_id"]] = {"path": f"winners/research/raw-leaders/{r['agent_version_id']}/agent.py", "sha256": r["sha256"], "name": r["agent_name"]}
    prepared = {}
    for family in selected:
        source = bundle(family)
        preflight = preflight_source(source)
        implementation = implementation_metadata(family)
        if implementation["kind"] in {"independent", "orchestration"} and implementation["sources"][0]["sha256"] != preflight["sha256"]:
            raise ValueError("implementation changed while preparing the build: " + family)
        prepared[family] = (source, preflight, validate_model_contract(source), implementation)
    for family in set(FAMILIES) - set(selected):
        existing = entries.get(family)
        folder = ROOT / "miners" / FAMILIES[family]["directory"]
        if existing is None or json.loads((folder / "registry.json").read_text()) != existing:
            raise ValueError("unselected family registry is missing or inconsistent: " + family)
        if IMPLEMENTATIONS[family]["kind"] != "preserved":
            if existing.get("implementation") != implementation_metadata(family) or (folder / "agent.py").read_bytes() != bundle(family):
                raise ValueError("unselected implementation changed; include it in the build: " + family)
    outputs = {}
    for family in selected:
        spec = FAMILIES[family]
        folder = ROOT / "miners" / spec["directory"]
        source, preflight, model_contract, implementation = prepared[family]
        bases = [{"version": version, **sources[version]} for version in spec["bases"]]
        baseline = development_baselines[family]
        role = "development_baseline" if preflight["sha256"] == baseline["sha256"] else "development_candidate"
        enhancements = spec["enhancements"] + COMMON_ENHANCEMENTS
        record = {"family": family, "title": spec["title"], "artifact": str((folder / 'agent.py').relative_to(ROOT)), "role": role, "development_baseline": baseline, "derivation": "Reviewed winner mechanisms independently reimplemented; original winner files are preserved as research baselines. This is not a literal source fork or a measured performance descendant.", "baseline_sources_role": "historical_research_donors", "baseline_sources": bases, "feature_sources": FEATURE_SOURCES, "mechanisms": spec["donors"], "enhancements": enhancements, "inference_policy": model_contract, "preflight": preflight, "practice_evaluated": False, "submitted": False}
        record["implementation"] = implementation
        if implementation["kind"] in {"independent", "orchestration"}:
            record["inference_configuration"] = {"pin_environment": "ORO_MINER_MODEL_PIN", "reference_model_environment_ignored": True}
            record["enhancements"] = ["Versioned " + implementation["id"], "Observed store profiling and per-item evidence", "Hard conditions, objectives and duties remain separate", "Grouped eligibility, item choices, fallback and scoped relations", "Typed source-grounded revisions and nonterminal action outcomes", "Current payable costs, revisions and fresh approval", "Approved non-thinking model roles and bounded recovery"]
            readme = render_independent_readme(spec, baseline, source, role, implementation)
        else:
            readme = render_readme(spec, baseline, source, role, enhancements)
        entries[family] = record
        outputs[folder / "agent.py"] = source
        outputs[folder / "registry.json"] = (json.dumps(record, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        outputs[folder / "README.md"] = readme.encode("utf-8")
    if set(entries) != set(FAMILIES):
        raise ValueError("all unselected families need existing registry records")
    combined = {**prior, "strategy_count": len(entries), "development_baseline_registry": "miners/baselines.json", "source_size_policy": "UTF-8 byte length strictly below 900000, no encoding/compression/exec packing", "entries": [entries[family] for family in FAMILIES], "implementations": {family: implementation_metadata(family) for family in FAMILIES}}
    outputs[registry_path] = (json.dumps(combined, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    for family, (_, _, _, implementation) in prepared.items():
        if implementation_metadata(family) != implementation:
            raise ValueError("implementation changed while preparing the build: " + family)
    # All selected sources, contracts, metadata and rendered outputs have been
    # prepared successfully before any current candidate is changed.
    for path in outputs:
        validate_output_destination(path)
    return outputs


def main(families: list[str] | None = None):
    outputs = prepare_outputs(families)
    for path, payload in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
    for family, spec in FAMILIES.items():
        path = ROOT / "miners" / spec["directory"] / "agent.py"
        if path in outputs:
            size = len(outputs[path])
            print(f"{family}: {size:,} bytes, headroom {MAX_SOURCE_BYTES-size:,}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--families", nargs="+", choices=list(FAMILIES), help="Build selected active families; the archived mixed control is immutable.")
    arguments = parser.parse_args()
    main(arguments.families)
