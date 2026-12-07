"""Generate the R16 assessment replay adaptations with recorded exact diffs.

Originals under notes/six-candidate-r16-assessment are never modified. Each
adapted copy differs only by the listed exact substitutions (each must match
once): the repository root comes from ORO_PAIRED_ROOT, and the CURRENT
candidate slot reads this paired tree's miners/ file instead of the immutable
`497a90f0` Git object. Control (`62b7640`) and submitted (`4520891`) objects are
unchanged. Writes replays/r16_*.py and replay-origins-r16.json (exclusive).

The SINGLE assessment `reproduce.py` is not copied: it only redirected Anthony's
and Kevin's archive scripts to temporary immutable `497a90f0` controls and ran
them. In a paired tree the archive copies already load the tree's candidate, so
those scripts run directly as replay cases (see replays/cases.py).
"""
from __future__ import annotations

import difflib
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSESS = HERE.parents[1] / "six-candidate-r16-assessment"
CURRENT = "  # paired: the current slot is this tree's candidate"

SPECS = {
    "r16_multi_reproduce.py": ("multi/reproduce.py", [
        ("ROOT = Path('/work/_tensor/oro/private/oro')\n", "ROOT = Path(os.environ['ORO_PAIRED_ROOT'])\n"),
        ("    raw = subprocess.check_output(['git','show',f'{commit}:miners/02_multi_optimizer/{file}'],cwd=ROOT)\n",
         "    raw = (ROOT/'miners/02_multi_optimizer'/file).read_bytes() if name.startswith('current') else subprocess.check_output(['git','show',f'{commit}:miners/02_multi_optimizer/{file}'],cwd=ROOT)" + CURRENT + "\n"),
        ("    provenance[name] = {'git':commit,",
         "    provenance[name] = {'git':('paired-tree' if name.startswith('current') else commit),"),
    ]),
    "r16_multi_unit_mislabel.py": ("multi/reproduce_unit_mislabel.py", [
        ("root = Path('/work/_tensor/oro/private/oro')\n", "root = Path(os.environ['ORO_PAIRED_ROOT'])\n"),
        ("        path.write_bytes(subprocess.check_output(['git','show','497a90f0:miners/02_multi_optimizer/'+file],cwd=root))\n",
         "        path.write_bytes((root/'miners/02_multi_optimizer'/file).read_bytes())" + CURRENT + "\n"),
    ]),
    "r16_mixed_probe.py": ("mixed/probe.py", [
        ("ROOT = Path(__file__).resolve().parents[3]\n", "ROOT = Path(os.environ['ORO_PAIRED_ROOT'])\n"),
        ("                value = git_bytes(commit, path)\n",
         "                value = (ROOT / path).read_bytes() if label == 'current' else git_bytes(commit, path)" + CURRENT + "\n"),
        ("print(json.dumps({'record': 'provenance', 'label': label, 'git': commit,",
         "print(json.dumps({'record': 'provenance', 'label': label, 'git': ('paired-tree' if label == 'current' else commit),"),
    ]),
    "r16_single_focused_unit.py": ("single/focused-unit-probe.py", []),
}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main():
    out = HERE / "replay-origins-r16.json"
    assert not out.exists(), "refusing to overwrite replay-origins-r16.json"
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
            "original": "notes/six-candidate-r16-assessment/" + source, "original_sha256": sha(original.encode()),
            "adapted_sha256": sha(text.encode()), "substitutions": len(substitutions),
            "diff": "".join(difflib.unified_diff(original.splitlines(True), text.splitlines(True),
                                                 "original/" + source, "adapted/" + target))}
    reproduce = ASSESS / "single/reproduce.py"
    with out.open("x") as handle:
        json.dump({"scope": __doc__, "adapted": records,
                   "single_reproduce": {"original": "notes/six-candidate-r16-assessment/single/reproduce.py",
                                        "original_sha256": sha(reproduce.read_bytes()),
                                        "replaced_by_direct_tree_cases": [
                                            "anthony-probes/r16-497a90f0/single/a04_compile_deviations.py",
                                            "anthony-probes/r16-497a90f0/single/a05_live_signature.py",
                                            "anthony-probes/r16-497a90f0/single/a06_post_compile.py",
                                            "anthony-probes/r16-497a90f0/single/a07_reply_templates.py",
                                            "kevin-probes/r16-497a90f0/review-single/probes/r16_gates2.py",
                                            "kevin-probes/r16-497a90f0/review-single/probes/r16_quote_control.py",
                                            "kevin-probes/r16-497a90f0/review-single/probes/live_indiff.py",
                                            "replays/r16_single_focused_unit.py <tree>/notes/review-evidence/anthony-probes/r16-497a90f0/single"]}},
                  handle, indent=1, sort_keys=True)
        handle.write("\n")
    print(json.dumps({k: {"substitutions": v["substitutions"], "adapted_sha256": v["adapted_sha256"][:12]} for k, v in records.items()}))


if __name__ == "__main__":
    main()
