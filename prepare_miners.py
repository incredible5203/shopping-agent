#!/usr/bin/env python3
"""Build readable single-file agents and enforce conservative byte limits."""
from __future__ import annotations

import ast
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MAX_SOURCE_BYTES = 900_000  # Below both common interpretations of documented 1 MB.
APPROVED_MODEL_ROLES = {
    "LIGHT": "anthropic/claude-haiku-5.5",
    "SPECIALIST": "anthropic/claude-sonnet-5",
    "FALLBACK": "openai/gpt-6-luna",
}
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
            if module in {"profile_support", "strategy_engine", "clarification", "decision_support", "mining_runtime"}:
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


def bundle(family: str) -> bytes:
    nodes = []
    for filename in ("profile_support.py", "strategy_engine.py", "clarification.py", "decision_support.py", "mining_runtime.py"):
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


def main():
    development_baselines = load_development_baselines()
    original = json.loads((ROOT / "winners/manifest.json").read_text())
    sources = {r["agent_version_id"]: {"path": f"winners/agents/{r['agent_version_id']}/agent.py", "sha256": r["sha256"], "name": r["agent_name"]} for r in original["agents"]}
    extra_path = ROOT / "winners/research/additional-source-manifest.json"
    if extra_path.exists():
        for r in json.loads(extra_path.read_text())["records"]:
            if r.get("download_status") == "downloaded":
                sources[r["agent_version_id"]] = {"path": f"winners/research/raw-leaders/{r['agent_version_id']}/agent.py", "sha256": r["sha256"], "name": r["agent_name"]}
    records = []
    prepared = {}
    for family in FAMILIES:
        source = bundle(family)
        prepared[family] = (source, preflight_source(source), validate_model_contract(source))
    for family, spec in FAMILIES.items():
        folder = ROOT / "miners" / spec["directory"]
        folder.mkdir(parents=True, exist_ok=True)
        source, preflight, model_contract = prepared[family]
        (folder / "agent.py").write_bytes(source)
        bases = [{"version": version, **sources[version]} for version in spec["bases"]]
        baseline = development_baselines[family]
        role = "development_baseline" if preflight["sha256"] == baseline["sha256"] else "development_candidate"
        enhancements = spec["enhancements"] + COMMON_ENHANCEMENTS
        record = {"family": family, "title": spec["title"], "artifact": str((folder / 'agent.py').relative_to(ROOT)), "role": role, "development_baseline": baseline, "derivation": "Reviewed winner mechanisms independently reimplemented; original winner files are preserved as research baselines. This is not a literal source fork or a measured performance descendant.", "baseline_sources_role": "historical_research_donors", "baseline_sources": bases, "feature_sources": FEATURE_SOURCES, "mechanisms": spec["donors"], "enhancements": enhancements, "inference_policy": model_contract, "preflight": preflight, "practice_evaluated": False, "submitted": False}
        (folder / "registry.json").write_text(json.dumps(record, indent=2, ensure_ascii=False)+"\n")
        (folder / "README.md").write_text(render_readme(spec, baseline, source, role, enhancements), encoding="utf-8")
        records.append(record)
        print(f"{family}: {len(source):,} bytes, headroom {preflight['headroom_bytes']:,}")
    (ROOT / "miners/registry.json").write_text(json.dumps({"strategy_count": len(records), "development_baseline_registry": "miners/baselines.json", "source_size_policy": "UTF-8 byte length strictly below 900000, no encoding/compression/exec packing", "entries": records}, indent=2, ensure_ascii=False)+"\n")


if __name__ == "__main__":
    main()
