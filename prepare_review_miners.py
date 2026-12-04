#!/usr/bin/env python3
"""Freeze the three current candidates as versioned files for Wesley review."""
from __future__ import annotations

import argparse
import json
import re
import subprocess

import prepare_miners as build


def git(*arguments: str) -> bytes:
    result = subprocess.run(["git", *arguments], cwd=build.ROOT, capture_output=True)
    if result.returncode:
        raise ValueError("cannot establish review source provenance")
    return result.stdout


def main(version: str = "v1", check: bool = False) -> dict:
    if not re.fullmatch(r"v[1-9][0-9]*", version):
        raise ValueError("review version must be v followed by a positive integer")
    if version == "v1" and (build.ROOT / "miners/reviewed-v1-preservation.json").exists():
        if not check:
            raise ValueError("v1 is an archived historical review; use prepare_six_miners.py for the six current candidates")
        import review_history
        archived = review_history.preserve(check=True)
        print(json.dumps({"historical_review_archive_verified": True, "files": len(archived["files"])}))
        return archived
    branch = git("symbolic-ref", "--short", "HEAD").decode().strip()
    if branch != "master":
        raise ValueError("prepare review candidates on master")
    manifest_path = build.ROOT / "miners" / f"review-candidates-{version}.json"
    build.validate_output_destination(manifest_path)
    previous = json.loads(manifest_path.read_bytes()) if manifest_path.exists() else None
    commit = previous["source_commit"] if previous else git("rev-parse", "HEAD").decode().strip()
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("review source commit must be a full Git identity")

    baselines = build.load_development_baselines()
    control = build.preserved_control("mixed_adaptive")
    registry = json.loads((build.ROOT / "miners/registry.json").read_bytes())
    active = {row["family"]: row for row in registry["entries"]}
    if registry.get("strategy_count") != 3 or len(registry["entries"]) != 3 or set(active) != set(build.FAMILIES):
        raise ValueError("review requires exactly the three active families")
    input_paths = {"prepare_miners.py", "miners/registry.json", "miners/baselines.json", "miners/refactor-control.json"}
    input_paths.update(row["path"] for row in control["files"])
    input_paths.add(control["previous_manifest"]["path"])
    entries, outputs = [], {}
    for family, spec in build.FAMILIES.items():
        folder = build.ROOT / "miners" / spec["directory"]
        source = build.bundle(family)
        preflight = build.preflight_source(source)
        policy = build.validate_model_contract(source)
        implementation = build.implementation_metadata(family)
        current = folder / "agent.py"
        record = active[family]
        if (record.get("artifact") != str(current.relative_to(build.ROOT))
                or current.read_bytes() != source
                or record.get("preflight") != preflight
                or record.get("implementation") != implementation
                or record.get("development_baseline") != baselines[family]
                or record.get("inference_policy") != policy
                or json.loads((folder / "registry.json").read_bytes()) != record):
            raise ValueError("active build is stale; run prepare_miners.py first: " + family)
        artifact = folder / f"agent_{version}.py"
        outputs[artifact] = source
        input_paths.update((record["artifact"], str((folder / "registry.json").relative_to(build.ROOT)), baselines[family]["artifact"]))
        input_paths.update(row["path"] for row in implementation["sources"])
        entries.append({
            "family": family,
            "artifact": str(artifact.relative_to(build.ROOT)),
            "active_artifact": record["artifact"],
            "identical_to_active_artifact": True,
            "implementation": implementation,
            "development_baseline": baselines[family],
            "preflight": preflight,
            "inference_policy": policy,
        })

    inputs = []
    for relative in sorted(input_paths):
        path = build.ROOT / relative
        # Reuse the path guard before reading; it also rejects aliased inputs.
        build.validate_output_destination(path)
        if git("cat-file", "blob", commit + ":" + relative) != path.read_bytes():
            raise ValueError("review input differs from its source commit: " + relative)
        inputs.append(build.recorded_file(path))
    manifest = {
        "schema_version": 1,
        "review_version": version,
        "status": "prepared_for_wesley_review",
        "branch": branch,
        "source_commit": commit,
        "review_packager": build.recorded_file(build.ROOT / "prepare_review_miners.py"),
        "active_family_count": 3,
        "review_file_count": 3,
        "new_functional_variants": 0,
        "source_size_policy": "UTF-8 bytes strictly below 900000; readable standalone source",
        "inputs": inputs,
        "entries": entries,
    }
    outputs[manifest_path] = (json.dumps(manifest, indent=2) + "\n").encode("utf-8")
    # Validate the entire set before writing. A review version is never silently
    # replaced, and matching files are left untouched on a repeat build.
    for path, payload in outputs.items():
        build.validate_output_destination(path)
        if path.exists() and path.read_bytes() != payload:
            raise ValueError("review version already has different bytes; use a new version: " + str(path))
        if check and not path.exists():
            raise ValueError("review file is missing: " + str(path))
    if not check:
        for path, payload in outputs.items():
            if not path.exists():
                path.write_bytes(payload)
    for entry in entries:
        print(f"{entry['artifact']}: {entry['preflight']['bytes']:,} bytes, {entry['preflight']['sha256']}")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", default="v1", help="Review filename suffix, such as v1 or v2.")
    parser.add_argument("--check", action="store_true", help="Verify the complete version without writing files.")
    arguments = parser.parse_args()
    main(arguments.version, arguments.check)
