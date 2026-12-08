"""Generate the R17 assessment replay adaptations with recorded exact diffs (R16 tool copied).

Originals under notes/six-candidate-r17-assessment are never modified. The
adapted SINGLE replay differs only by the listed exact substitutions: the
CURRENT slot reads this paired tree's miners/ file instead of the immutable
`e8bb2e5b` Git object (the `497a90f0` control rows are unchanged). The MIXED
replay-wrapper needs no code change (argv points it at the tree's candidate).
Writes replays/r17_*.py and replay-origins-r17.json (exclusive).
"""
from __future__ import annotations

import difflib
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSESS = HERE.parents[1] / "six-candidate-r17-assessment"
CURRENT = "  # paired: the current slot is this tree's candidate"

SPECS = {
    "r17_single_assessment_replay.py": ("single/replay.py", [
        ("            source = git(repo, \"show\", f\"{commit}:{relative}\")\n",
         "            source = (repo / relative).read_bytes() if role == \"current\" else git(repo, \"show\", f\"{commit}:{relative}\")" + CURRENT + "\n"),
        ("            artifact = {\"role\": role, \"slot\": slot, \"commit\": commit,",
         "            artifact = {\"role\": role, \"slot\": slot, \"commit\": (\"paired-tree\" if role == \"current\" else commit),"),
    ]),
}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main():
    out = HERE / "replay-origins-r17.json"
    assert not out.exists(), "refusing to overwrite replay-origins-r17.json"
    records = {}
    for target, (source, substitutions) in SPECS.items():
        original = (ASSESS / source).read_text()
        text = original
        for old, new in substitutions:
            assert text.count(old) == 1, (source, old[:70])
            text = text.replace(old, new)
        path = HERE / "replays" / target
        with path.open("x") as handle:
            handle.write(text)
        records["replays/" + target] = {
            "original": "notes/six-candidate-r17-assessment/" + source, "original_sha256": sha(original.encode()),
            "adapted_sha256": sha(text.encode()), "substitutions": len(substitutions),
            "diff": "".join(difflib.unified_diff(original.splitlines(True), text.splitlines(True),
                                                 "original/" + source, "adapted/" + target))}
    with out.open("x") as handle:
        json.dump({"scope": __doc__, "adapted": records,
                   "mixed_replay_wrapper": {"original": "notes/six-candidate-r17-assessment/mixed/replay-wrapper.py",
                                            "original_sha256": sha((ASSESS / "mixed/replay-wrapper.py").read_bytes()),
                                            "adaptation": "none: run from the tree's adapted archive copy with argv [repo={root}, scratch={root}/miners, label, 03_mixed_adaptive], so scratch/version is the tree's own candidate"}},
                  handle, indent=1, sort_keys=True)
        handle.write("\n")
    print(json.dumps({k: {"substitutions": v["substitutions"], "adapted_sha256": v["adapted_sha256"][:12]} for k, v in records.items()}))


if __name__ == "__main__":
    main()
