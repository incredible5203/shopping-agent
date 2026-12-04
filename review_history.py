"""Preserve the exact old review targets before reusing requested filenames."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import prepare_miners as build

REVIEWED_COMMIT = "e66d4db3dd354f1db56e6cfc01be130d0de422b5"
MANIFEST = "miners/reviewed-v1-preservation.json"
OLD_FILES = ("agent.py", "agent_v1.py", "registry.json", "README.md", "REVIEW_Wesley_agent_v1.md")


def blob(commit: str, relative: str) -> bytes:
    result = subprocess.run(["git", "cat-file", "blob", commit + ":" + relative], cwd=build.ROOT, capture_output=True)
    if result.returncode:
        raise ValueError("missing original reviewed Git witness: " + relative)
    return result.stdout


def expected_archive() -> tuple[dict, dict[Path, bytes]]:
    commit = subprocess.check_output(["git", "rev-parse", REVIEWED_COMMIT + "^{commit}"], cwd=build.ROOT, text=True).strip()
    outputs, rows = {}, []
    pairs = [(f"miners/{spec['directory']}/{name}", f"miners/{spec['directory']}/controls/reviewed_agent_v1/{name}")
             for spec in build.FAMILIES.values() for name in OLD_FILES]
    pairs.append(("miners/review-candidates-v1.json", "notes/six-agent-delivery/previous-review-candidates-v1.json"))
    for original, relative in pairs:
        payload = blob(commit, original)
        outputs[build.ROOT / relative] = payload
        rows.append({"original_path": original, "path": relative, "bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()})
    record = {"schema_version": 1, "source_commit": commit,
              "reason": "User explicitly selected agent.py and agent_v1.py for the six new candidates; preserve the earlier reviewed bytes before reusing these names.",
              "files": rows}
    return record, outputs


def preserve(*, check: bool = False) -> dict:
    record, outputs = expected_archive()
    outputs[build.ROOT / MANIFEST] = (json.dumps(record, indent=2) + "\n").encode()
    for path, payload in outputs.items():
        build.validate_output_destination(path)
        if path.exists() and path.read_bytes() != payload:
            raise ValueError("review preservation witness was modified: " + str(path))
        if check and not path.exists():
            raise ValueError("review preservation witness is missing: " + str(path))
    if not check:
        for path, payload in outputs.items():
            if not path.exists():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(payload)
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify the archive without restoring any missing file.")
    arguments = parser.parse_args()
    record = preserve(check=arguments.check)
    print(json.dumps({"preserved_files": len(record["files"]), "source_commit": record["source_commit"]}))
