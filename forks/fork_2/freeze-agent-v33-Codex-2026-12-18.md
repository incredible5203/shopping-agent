# Fork 2 v33 evaluation freeze

December 18, 2026 · [Immutable source](agent_v33.py) · [Version record](agent_v33.json) · [Local gate](dist/gate-v33.json) · [Build record](build-log-agent-v33-Codex.md) · [Independent evidence](analysis/v33-build/README.md)

**U34 is frozen for evaluation. Submission remains blocked.** The immutable file matches both the working source and distribution at `23776c6ab0c1da04be538db8d4f946cb25ea03ba` and the independently regenerated REOP candidate. All four copies contain 899,995 UTF-8 bytes with SHA-256 `1b2ecaca62aa8976ea81f1a95b13aa10183e1b1f983c98d529da9d5e857f3205`. Four more bytes would fit under the strict limit. [Frozen v32](freeze-agent-v32-Codex-2026-12-17.md) remains unchanged.

The official builder passed all local checks with 34 comparisons. One score changed from the [development report](analysis/v33-build/build-Codex.json). Structural similarity against `other_fork.fork_4.dist` fell from 0.297939 to 0.297254, changing the order of the last two rows. The maximum unpublished structural and prompt similarities stayed at 0.322928 and 0.710493. The separate [development team comparison](analysis/v33-build/team-Codex.txt) found zero additional overlap after accounting for public material.

## Decision evidence

- The [independent stock and price panel](analysis/v33-build/stock-results-Codex.md) improved from 300 to 384 correct outcomes in 548 trials. All 132 previously correct receipts survived. The 164 remaining failures include 72 paths with prohibited payments and 68 with prohibited cart edits. These groups can overlap.
- The [two choice panels](analysis/v33-build/choice-results-Codex.md) improved from 46 to 58 of 62 and from 20 to 36 of 40. They retained all 50 authorized purchases and still produced eight prohibited payments. Each corrected refusal in the first panel required one more simulated model call. Four ungraded ambiguous labels changed from purchase to refusal. Explicit approval restored all four purchases.
- The [entry traces](analysis/v33-build/entry-results-Codex.md) confirm that the new protections depend on the wording and timing of the reply. Prohibited writes persisted for a duty stated in the original request. Both versions paid after a joint prohibition in an earlier optional interview. The [release audit](analysis/v33-build/audit-Codex.json) therefore fails even though the development comparison passes.

These offline panels overlap. They do not measure race performance. There was no new paid evaluation, registration or submission.

## Verify the snapshot

Run from `private/oro`. This reads the immutable file and the two committed copies without rebuilding a version.

```bash
set -euo pipefail
F=forks/fork_2
echo "1b2ecaca62aa8976ea81f1a95b13aa10183e1b1f983c98d529da9d5e857f3205  $F/agent_v33.py" | sha256sum -c -
test "$(wc -c < "$F/agent_v33.py")" -eq 899995
for file in agent.py dist/agent.py
do
    git show "23776c6ab:$F/$file" | cmp - "$F/agent_v33.py"
done
python3 -IB - "$F" <<'PY'
import json, sys
from pathlib import Path
root = Path(sys.argv[1])
dev = json.loads((root / "analysis/v33-build/build-Codex.json").read_bytes())
gate = json.loads((root / "dist/gate-v33.json").read_bytes())
record = json.loads((root / "agent_v33.json").read_bytes())
assert gate["ok"] and gate["compared"] == 34
assert gate["artifact_sha256"] == record["artifact"]["sha256"]
assert record["build_commit"] == "23776c6ab0c1da04be538db8d4f946cb25ea03ba"
for report, expected in [(dev, 0.297939), (gate, 0.297254)]:
    report["similarity"].sort(key=lambda row: row["against"])
    peer = next(r for r in report["similarity"] if r["against"] == "other_fork.fork_4.dist")
    assert peer.pop("structural_jaccard") == expected
assert dev == gate
PY
```
