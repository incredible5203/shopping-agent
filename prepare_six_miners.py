#!/usr/bin/env python3
"""Build two independently implemented review candidates in each family."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import subprocess

import prepare_miners as build
import review_history
from candidate_structure import architecture_hash

MANIFEST = "miners/six-candidates.json"
ALTERNATE_IDS = {
    "single_precision": "single_precision.obligation_graph.v14",
    "multi_optimizer": "multi_optimizer.basket_frontier.v14",
    "mixed_adaptive": "mixed_adaptive.transaction_workflow.v14",
}


def literal(source: bytes, name: str):
    tree = ast.parse(source.decode("utf-8", errors="strict"))
    values = [ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign)
              and any(isinstance(target, ast.Name) and target.id == name for target in node.targets)]
    if len(values) != 1:
        raise ValueError("candidate needs exactly one fixed " + name)
    return values[0]


def main(*, check: bool = False, source_commit: str | None = None) -> dict:
    branch = subprocess.check_output(["git", "symbolic-ref", "--short", "HEAD"], cwd=build.ROOT, text=True).strip()
    if branch != "master":
        raise ValueError("prepare six review candidates on master")
    archive = review_history.preserve(check=True)
    path = build.ROOT / MANIFEST
    build.validate_output_destination(path)
    previous = json.loads(path.read_bytes()) if path.exists() else None
    reference = source_commit or (previous["source_commit"] if previous else "HEAD")
    commit = subprocess.check_output(["git", "rev-parse", "--verify", reference + "^{commit}"], cwd=build.ROOT, text=True).strip()

    active_outputs = build.prepare_outputs()
    for destination, payload in active_outputs.items():
        if not destination.exists() or destination.read_bytes() != payload:
            raise ValueError("rebuild active artifacts with prepare_miners.py and commit inputs first: " + str(destination))
    registry = json.loads(active_outputs[build.ROOT / "miners/registry.json"])
    primary = {row["family"]: row for row in registry["entries"]}
    baselines = build.load_development_baselines()
    control = build.preserved_control("mixed_adaptive")
    inputs = {str(destination.relative_to(build.ROOT)) for destination in active_outputs}
    inputs.update({"prepare_miners.py", "prepare_six_miners.py", "review_history.py", "candidate_structure.py", "miners/baselines.json",
                   "miners/refactor-control.json", review_history.MANIFEST})
    inputs.update(row["path"] for row in archive["files"])
    inputs.update(row["path"] for row in control["files"])
    inputs.add(control["previous_manifest"]["path"])
    inputs.update(row["artifact"] for row in baselines.values())
    candidates, outputs = [], {}
    for family, spec in build.FAMILIES.items():
        folder = build.ROOT / "miners" / spec["directory"]
        for slot, filename, relative, expected_id in (
            ("repaired_primary", "agent.py", build.IMPLEMENTATIONS[family]["sources"][0], build.IMPLEMENTATIONS[family]["id"]),
            ("independent_alternative", "agent_v1.py", f"implementations/{family}/alternate.py", ALTERNATE_IDS[family]),
        ):
            source_path = build.ROOT / relative
            build.validate_output_destination(source_path)
            payload = source_path.read_bytes()
            preflight = build.preflight_source(payload)
            policy = build.validate_model_contract(payload)
            if literal(payload, "BUILD_FAMILY") != family or literal(payload, "IMPLEMENTATION_ID") != expected_id:
                raise ValueError("candidate source identity differs from its fixed family/architecture: " + relative)
            destination = folder / filename
            if slot == "repaired_primary":
                if preflight != primary[family]["preflight"]:
                    raise ValueError("primary registry is stale: " + family)
            else:
                outputs[destination] = payload
            inputs.add(relative)
            candidates.append({"family": family, "slot": slot, "artifact": str(destination.relative_to(build.ROOT)),
                               "source": build.recorded_file(source_path), "implementation_id": expected_id,
                               "development_baseline": baselines[family], "preflight": preflight, "inference_policy": policy,
                               "normalized_architecture_sha256": architecture_hash(payload)})
    if len({row["preflight"]["sha256"] for row in candidates}) != 6:
        raise ValueError("six candidate files must have distinct implementations, not identical copies")
    if len({row["normalized_architecture_sha256"] for row in candidates}) != 6:
        raise ValueError("candidate architectures are structurally identical after identifier/literal normalization")
    bindings = []
    for relative in sorted(inputs):
        input_path = build.ROOT / relative
        build.validate_output_destination(input_path)
        if review_history.blob(commit, relative) != input_path.read_bytes():
            raise ValueError("six-candidate input differs from its committed provenance: " + relative)
        bindings.append(build.recorded_file(input_path))
    record = {"schema_version": 1, "status": "prepared_for_wesley_review", "branch": branch, "source_commit": commit,
              "family_count": 3, "candidate_count": 6, "candidates_per_family": 2,
              "filenames": ["agent.py", "agent_v1.py"], "registered_or_submitted": False,
              "previous_review_preservation": build.recorded_file(build.ROOT / review_history.MANIFEST),
              "source_size_policy": "Readable standalone UTF-8 source strictly below 900000 bytes",
              "originality_scope": "Distinct authored architectures; local static/behavioral evidence is separate from the server's integrity decision.",
              "inputs": bindings, "candidates": candidates}
    outputs[path] = (json.dumps(record, indent=2) + "\n").encode()
    known = {row["original_path"]: row["sha256"] for row in archive["files"]}
    if previous:
        known.update({row["artifact"]: row["preflight"]["sha256"] for row in previous["candidates"]})
    # Validate every destination and local edit before changing any alternate.
    for destination, payload in outputs.items():
        build.validate_output_destination(destination)
        if check:
            if not destination.exists() or destination.read_bytes() != payload:
                raise ValueError("six-candidate artifact/manifest is missing or stale: " + str(destination))
        elif destination.exists() and destination != path and destination.read_bytes() != payload:
            digest = hashlib.sha256(destination.read_bytes()).hexdigest()
            if digest != known.get(str(destination.relative_to(build.ROOT))):
                raise ValueError("unrecognized local edits in generated candidate: " + str(destination))
    if not check:
        for destination, payload in outputs.items():
            if not destination.exists() or destination.read_bytes() != payload:
                destination.write_bytes(payload)
    for row in candidates:
        print(f"{row['artifact']}: {row['preflight']['bytes']:,} bytes, {row['implementation_id']}")
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify all six current files without writing.")
    parser.add_argument("--source-commit", help="Explicit committed source checkpoint for a new build; repeat checks reuse the manifest checkpoint.")
    arguments = parser.parse_args()
    main(check=arguments.check, source_commit=arguments.source_commit)
