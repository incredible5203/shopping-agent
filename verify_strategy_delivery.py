#!/usr/bin/env python3
"""Verify private submission artifacts and research provenance offline.

Archived agents are read as bytes only. The imported builder uses AST parsing;
this verifier never imports an archived source or a generated submission.
A success report is written only after every check passes.
"""
from __future__ import annotations

import ast
import argparse
import hashlib
import json
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import prepare_miners


ROOT = Path(__file__).resolve().parent
WINNERS = ROOT / "winners"
RESEARCH = WINNERS / "research"
REPORT = ROOT / "notes" / "strategy-delivery-validation.json"
EXPECTED_STATUSES = {"original_archive": 122, "downloaded": 152, "unavailable": 3}
EXPECTED_FAMILIES = {"single_precision", "multi_optimizer", "mixed_adaptive"}


class ValidationError(ValueError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValidationError(message)


def relative_path(base: Path, value: Any) -> Path:
    require(isinstance(value, str) and bool(value), f"missing relative path under {base}")
    raw = Path(value)
    require(not raw.is_absolute(), f"absolute path is not a recorded relative path: {value}")
    path = (base / raw).resolve()
    require(path.is_relative_to(base.resolve()), f"path escapes its recorded root: {value}")
    return path


def source_info(path: Path) -> dict[str, Any]:
    require(path.is_file(), f"missing file: {path.relative_to(ROOT)}")
    payload = path.read_bytes()
    return {"path": str(path.relative_to(ROOT)), "sha256": hashlib.sha256(payload).hexdigest(), "bytes": len(payload), "line_count": len(payload.splitlines())}


def structure_info(payload: bytes) -> dict[str, Any]:
    """Detect an accidental return to one bundle with only a family flag changed.

    This is not a substitute for ORO's integrity review or a similarity score.
    Behavioral and provenance reviews remain separate acceptance conditions.
    """
    tree = ast.parse(payload.decode("utf-8", errors="strict"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "BUILD_FAMILY" for target in node.targets):
            node.value = ast.Constant(value="<family>")
    normalized = ast.dump(tree, include_attributes=False).encode("utf-8")
    return {"normalized_ast_sha256": hashlib.sha256(normalized).hexdigest(), "classes": sorted(node.name for node in tree.body if isinstance(node, ast.ClassDef)), "functions": sorted(node.name for node in tree.body if isinstance(node, ast.FunctionDef)), "server_integrity_acceptance_guaranteed": False}


def verify() -> dict[str, Any]:
    inputs: dict[str, str] = {}
    source_cache: dict[Path, dict[str, Any]] = {}

    def info(path: Path) -> dict[str, Any]:
        if path not in source_cache:
            source_cache[path] = source_info(path)
        return source_cache[path]

    def load(path: Path) -> Any:
        item = info(path)
        inputs[item["path"]] = item["sha256"]
        return json.loads(path.read_text(encoding="utf-8"))

    original = load(WINNERS / "manifest.json")
    original_rows = original["agents"]
    originals = {row["agent_version_id"]: row for row in original_rows}
    require(len(original_rows) == len(originals) == 181, "original immutable archive must contain 181 distinct versions")

    raw_manifest = load(RESEARCH / "raw-leader-source-manifest.json")
    raw_rows = raw_manifest["records"]
    raw_by_id = {row["agent_version_id"]: row for row in raw_rows}
    statuses = dict(Counter(row["status"] for row in raw_rows))
    require(raw_manifest.get("complete") is True, "raw-leader source manifest is not marked complete")
    require(raw_manifest.get("expected_versions") == len(raw_rows) == len(raw_by_id) == 277, "raw-leader manifest must contain 277 distinct versions")
    require(statuses == EXPECTED_STATUSES, f"unexpected raw-leader availability counts: {statuses}")
    archived_sources = []
    unavailable = []
    downloaded = set()
    analyses: dict[str, dict[str, Any]] = {}
    for version, row in raw_by_id.items():
        status = row["status"]
        require(row.get("identity", {}).get("agent_version_id") == version, f"raw identity/version mismatch: {version}")
        require(isinstance(row.get("races"), list) and bool(row["races"]), f"raw leader has no cited races: {version}")
        if status == "unavailable":
            require(not row.get("source_path") and not row.get("sha256"), f"unavailable version claims a source/hash: {version}")
            require(isinstance(row.get("error"), dict), f"unavailable version has no recorded retrieval failure: {version}")
            for folder in (WINNERS / "agents" / version, RESEARCH / "raw-leaders" / version):
                require(not (folder / "agent.py").exists(), f"unavailable version has a counterfeit source: {version}")
            unavailable.append({"agent_version_id": version, "recorded_error": row["error"]})
            continue
        path = relative_path(WINNERS, row.get("source_path"))
        expected = WINNERS / "agents" / version / "agent.py" if status == "original_archive" else RESEARCH / "raw-leaders" / version / "agent.py"
        require(path == expected.resolve(), f"source path does not bind to its declared version/status: {version}")
        item = info(path)
        require(item["sha256"] == row.get("sha256"), f"raw-leader source hash mismatch: {version}")
        archived_sources.append({"agent_version_id": version, "status": status, **item})
        if status == "original_archive":
            require(version in originals and originals[version].get("sha256") == item["sha256"], f"original-archive provenance mismatch: {version}")
            continue
        downloaded.add(version)
        require(row.get("bytes") == item["bytes"], f"downloaded source byte count mismatch: {version}")
        analysis_path = path.with_name("analysis.json")
        analysis = load(analysis_path)
        markdown = path.with_name("analysis.md")
        require(markdown.is_file() and bool(markdown.read_bytes()), f"missing/nonempty Markdown analysis: {version}")
        require(analysis.get("agent_version_id") == version, f"analysis version mismatch: {version}")
        require(analysis.get("sha256") == item["sha256"], f"analysis source hash mismatch: {version}")
        require(analysis.get("line_count") == item["line_count"], f"analysis line count mismatch: {version}")
        require(isinstance(analysis.get("findings"), list), f"analysis findings are not a list: {version}")
        markdown_text = markdown.read_text(encoding="utf-8")
        require(version in markdown_text and item["sha256"] in markdown_text, f"Markdown analysis lacks exact version/source provenance: {version}")
        for finding in analysis["findings"]:
            for evidence in finding.get("evidence", []):
                line = evidence.get("line")
                require(isinstance(line, int) and not isinstance(line, bool) and 1 <= line <= item["line_count"], f"analysis evidence line is outside source: {version}: {line}")
        analyses[version] = analysis
    actual_downloaded = {path.parent.name for path in (RESEARCH / "raw-leaders").glob("*/agent.py")}
    require(actual_downloaded == downloaded, "downloaded source directory set differs from raw-leader manifest")

    review_summary = load(RESEARCH / "raw-leader-review-summary.json")
    reviews = review_summary["reviews"]
    review_by_id = {row["agent_version_id"]: row for row in reviews}
    require(review_summary.get("raw_leader_versions") == 277, "review summary raw-leader count is stale")
    require(review_summary.get("statuses") == statuses, "review summary availability counts are stale")
    require(review_summary.get("additional_sources_reviewed") == len(reviews) == len(review_by_id) == 152, "review summary must contain 152 distinct additional analyses")
    require(set(review_by_id) == downloaded, "review summary version set differs from downloaded sources")
    for version, review in review_by_id.items():
        expected = RESEARCH / "raw-leaders" / version / "analysis.md"
        require(relative_path(WINNERS, review.get("review")) == expected.resolve(), f"review summary path mismatch: {version}")
        require(review.get("findings") == len(analyses[version]["findings"]), f"review finding count mismatch: {version}")

    # Validate advertised research totals against their actual records. These
    # are public evidence classifications, not inferred hidden-task labels.
    taxonomy = load(RESEARCH / "strategy-taxonomy.json")
    taxonomy_rows = taxonomy["races"]
    taxonomy_ids = {row["race_id"] for row in taxonomy_rows}
    original_races = original["races"]
    original_race_ids = {row["race_id"] for row in original_races}
    require(len(taxonomy_rows) == len(taxonomy_ids) == len(original_races) == len(original_race_ids) == 232, "race taxonomy does not contain 232 unique snapshot races")
    require(taxonomy_ids == original_race_ids, "race taxonomy and original manifest race sets differ")
    coverage = dict(Counter(row["macro_classification"] for row in taxonomy_rows))
    require(taxonomy.get("coverage") == coverage, "race taxonomy coverage totals are stale")
    public = load(RESEARCH / "public-request-taxonomy.json")
    requests = public["tasks"]
    require(len(requests) == len({row["task_id"] for row in requests}) == 30, "public request taxonomy must contain 30 unique qualifying requests")
    require(public.get("counts") == dict(Counter(row["visible_attribute_shape"] for row in requests)), "public visible-attribute totals are stale")
    require(public.get("strategy_counts") == dict(Counter(row["prepared_strategy"] for row in requests)), "public prepared-strategy totals are stale")
    require(set(public["strategy_counts"]) == EXPECTED_FAMILIES, "public taxonomy refers to an unexpected prepared family")

    child_review = load(RESEARCH / "child-hidden-needs.json")
    require(child_review["identity"]["agent_version_id"] == "06b04862-d027-72e3-8000-e940138627b3", "child review identity mismatch")
    require(all(child_review["conditional_hidden_need_detection"][key] is None for key in ("numerator", "denominator", "rate")), "unobservable conditional detection rate must remain unknown")
    feedback = []
    public_paths = set()
    for row in child_review["public_files"]:
        path = relative_path(WINNERS, row["path"])
        item = info(path)
        require(item["sha256"] == row["sha256"] and item["bytes"] == row["bytes"], f"child public evidence checksum mismatch: {row['path']}")
        public_paths.add(path)
        if path.parent.name == "feedback":
            feedback.append(json.loads(path.read_text()))
    require(public_paths == {path.resolve() for path in (RESEARCH / "child-public").rglob("*.json")}, "child evidence inventory differs from its manifest")
    require(len(feedback) == len({row["episode_result_id"] for row in feedback}) == 180, "child public feedback coverage is incomplete")
    require(all(row.get("query") is None and row.get("family") == "world" for row in feedback), "child public visibility assumptions changed")
    verdicts = dict(Counter("passed" if row["passed"] else "failed" for row in feedback))
    failures = dict(Counter(row["failure_category"] for row in feedback if not row["passed"]))
    require(verdicts == child_review["public_feedback"]["verdict_counts"] and failures == child_review["public_feedback"]["failure_categories"], "child public feedback aggregates mismatch")

    registry = load(ROOT / "miners" / "registry.json")
    development_manifest = load(ROOT / "miners" / "baselines.json")
    development_baselines = prepare_miners.load_development_baselines()
    require(registry.get("development_baseline_registry") == "miners/baselines.json", "development baseline registry link is missing")
    require({row["family"] for row in development_manifest["entries"]} == EXPECTED_FAMILIES, "development baseline registry family set is invalid")
    entries = registry["entries"]
    require(registry.get("strategy_count") == len(entries) == 3, "submission registry must contain exactly three strategies")
    require({entry["family"] for entry in entries} == EXPECTED_FAMILIES, "submission registry family set is invalid")
    require(set(prepare_miners.FAMILIES) == EXPECTED_FAMILIES, "builder family set differs from the delivery contract")
    expected_directories = {prepare_miners.FAMILIES[family]["directory"] for family in EXPECTED_FAMILIES}
    directories = {p.name for p in (ROOT / "miners").iterdir() if p.is_dir() and p.name != "__pycache__" and not p.name.startswith(".")}
    require(directories == expected_directories, f"miners directory set is not exactly the three family folders: {sorted(directories)}")
    require(prepare_miners.MAX_SOURCE_BYTES == 900_000, "builder safety limit differs from the delivery contract")
    implementations = {family: prepare_miners.implementation_metadata(family) for family in EXPECTED_FAMILIES}
    require(registry.get("implementations") == implementations, "implementation source manifests differ from the current sources")
    control = prepare_miners.preserved_control("mixed_adaptive")
    load(ROOT / prepare_miners.IMPLEMENTATIONS["mixed_adaptive"]["manifest"])
    artifacts = []
    development_sources = []
    feature_sources = {}
    baseline_sources: dict[str, dict[str, Any]] = {}
    for entry in entries:
        family = entry["family"]
        spec = prepare_miners.FAMILIES[family]
        path = relative_path(ROOT, entry.get("artifact"))
        require(path == (ROOT / "miners" / spec["directory"] / "agent.py").resolve(), f"artifact path does not match family: {family}")
        payload = path.read_bytes()
        preflight = prepare_miners.preflight_source(payload, limit=900_000)
        model_contract = prepare_miners.validate_model_contract(payload)
        require(entry.get("inference_policy") == model_contract, f"model contract differs from the current approved roles: {family}")
        require(preflight == entry.get("preflight"), f"stored preflight/hash is stale for {family}; rebuild with prepare_miners.py")
        require(prepare_miners.bundle(family) == payload, f"artifact differs from the current source bundle for {family}; rebuild with prepare_miners.py")
        implementation = implementations[family]
        if implementation["kind"] in {"independent", "orchestration"}:
            require(entry.get("implementation") == implementation, f"independent source provenance is stale: {family}")
            require(entry.get("inference_configuration") == {"pin_environment": "ORO_MINER_MODEL_PIN", "reference_model_environment_ignored": True}, f"independent inference configuration is stale: {family}")
            for source in implementation["sources"]:
                item = info(ROOT / source["path"])
                inputs[item["path"]] = item["sha256"]
        require(load(path.with_name("registry.json")) == entry, f"per-family registry differs from aggregate registry: {family}")
        development = development_baselines[family]
        require(entry.get("development_baseline") == development, f"development baseline identity is stale: {family}")
        frozen_path = relative_path(ROOT, development["artifact"])
        frozen_info = info(frozen_path)
        frozen = frozen_path.read_bytes()
        selected = subprocess.run(["git", "cat-file", "blob", development["source_commit"] + ":" + development["original_artifact"]], cwd=ROOT, capture_output=True, check=False)
        require(selected.returncode == 0 and selected.stdout == frozen, f"frozen baseline differs from its selected Git commit: {family}")
        expected_role = "development_baseline" if preflight["sha256"] == development["sha256"] else "development_candidate"
        require(entry.get("role") == expected_role, f"development baseline/candidate role is incorrect: {family}")
        require(entry.get("baseline_sources_role") == "historical_research_donors", f"research donors are not distinguished from development baselines: {family}")
        development_sources.append({**development, "verified_source": frozen_info, "matches_selected_commit": True})
        require(entry.get("feature_sources") == prepare_miners.FEATURE_SOURCES, f"feature source registry is inconsistent: {family}")
        for feature in entry.get("feature_sources", []):
            feature_path = relative_path(ROOT, feature["path"])
            item = info(feature_path)
            provenance = raw_by_id.get(feature["version"]) or originals.get(feature["version"])
            require(provenance is not None and provenance.get("sha256") == item["sha256"] == feature["sha256"], f"feature source hash mismatch: {feature['version']}")
            require(relative_path(ROOT, feature["review"]).is_file(), f"feature source review is missing: {feature['version']}")
            feature_sources[feature["version"]] = feature
        baselines = entry.get("baseline_sources", [])
        require([base.get("version") for base in baselines] == spec["bases"], f"baseline version list differs from builder: {family}")
        for baseline in baselines:
            version = baseline["version"]
            baseline_path = relative_path(ROOT, baseline.get("path"))
            expected_path = WINNERS / "agents" / version / "agent.py" if version in originals else RESEARCH / "raw-leaders" / version / "agent.py"
            require(baseline_path == expected_path.resolve(), f"baseline path/version mismatch: {family}: {version}")
            item = info(baseline_path)
            require(item["sha256"] == baseline.get("sha256"), f"baseline source hash mismatch: {family}: {version}")
            provenance = originals.get(version) or raw_by_id.get(version)
            require(bool(provenance) and provenance.get("sha256") == item["sha256"], f"baseline is not bound to a known immutable/download manifest: {version}")
            baseline_sources[version] = {"agent_version_id": version, **item}
        artifacts.append({"family": family, "path": str(path.relative_to(ROOT)), **preflight, "role": entry["role"], "implementation": implementation, "structure": structure_info(payload), "development_baseline_id": development["baseline_id"], "baseline_versions": [base["version"] for base in baselines]})
    require(len({artifact["sha256"] for artifact in artifacts}) == 3, "submission artifacts are byte-identical across families")
    require(len({artifact["structure"]["normalized_ast_sha256"] for artifact in artifacts}) == 3, "family implementations differ only by a selector or text formatting")
    for name in ("profile_support.py", "strategy_engine.py", "clarification.py", "decision_support.py", "mining_runtime.py", "prepare_miners.py", "verify_strategy_delivery.py"):
        item = info(ROOT / name)
        inputs[item["path"]] = item["sha256"]

    return {
        "valid": True,
        "verified_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "Offline file/hash consistency, AST preflight, exact source rebuild, research record counts and provenance. No archived agent or submission was imported/executed; no network, paid inference, practice evaluation or submission occurred. This is not a benchmark or server-acceptance guarantee.",
        "stats": {"prepared_families": 3, "designated_development_baselines": len(development_sources), "artifact_bytes": sum(a["bytes"] for a in artifacts), "strict_artifact_limit_bytes": 900_000, "original_archive_versions": 181, "raw_leader_versions": 277, "raw_leader_statuses": statuses, "verified_raw_leader_sources": len(archived_sources), "additional_source_analyses": len(analyses), "distinct_baseline_sources": len(baseline_sources), "snapshot_races": 232, "race_taxonomy_coverage": coverage, "public_qualifying_requests": 30, "public_visible_attribute_counts": public["counts"], "public_prepared_strategy_counts": public["strategy_counts"]},
        "input_sha256": dict(sorted(inputs.items())),
        "artifacts": sorted(artifacts, key=lambda a: a["family"]),
        "preserved_refactor_control": control,
        "baseline_sources": sorted(baseline_sources.values(), key=lambda s: s["agent_version_id"]),
        "development_baselines": sorted(development_sources, key=lambda s: s["family"]),
        "feature_sources": sorted(feature_sources.values(), key=lambda s: s["version"]),
        "child_review": {"public_files_verified": len(public_paths), "episodes": len(feedback), "verdicts": verdicts, "failure_categories": failures, "conditional_detection_rate": None},
        "raw_leader_sources": sorted(archived_sources, key=lambda s: s["agent_version_id"]),
        "unavailable_sources": sorted(unavailable, key=lambda s: s["agent_version_id"]),
    }


def main(output: Path | None = None) -> int:
    try:
        destination = (ROOT / output).resolve() if output is not None else REPORT
        require(destination.is_relative_to(ROOT.resolve()), "report must remain inside private/oro")
        report = verify()
    except (ValidationError, OSError, KeyError, TypeError, ValueError, SyntaxError) as error:
        print(json.dumps({"valid": False, "error": str(error), "success_report_written": False}, ensure_ascii=False))
        return 1
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"valid": True, "report": str(destination.relative_to(ROOT)), "stats": report["stats"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Save new evidence under private/oro without overwriting an earlier report.")
    sys.exit(main(parser.parse_args().output))
