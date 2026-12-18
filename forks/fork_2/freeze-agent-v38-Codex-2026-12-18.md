# Fork 2 v38 evaluation freeze

December 18, 2026 in Berlin · [Immutable source](agent_v38.py) · [Metadata](agent_v38.json) · [Official gate](dist/gate-v38.json) · [Build record](build-log-agent-v38-Codex.md) · [Local verification](analysis/v38-build/README.md)

**U39 is frozen for evaluation. Submission remains blocked.** The source and distribution committed at `b89cf210a6834697a3c2bf49173ba9fc7fdd4517` match the frozen file and the [approved trial](analysis/v38-plan/sources-Codex.json). The official builder recorded `73049d7768a1e7a66052c697d2798442e1e002c3` after a concurrent fork_4 commit. The entire fork_2 tree is identical at both commits. The file is 899,739 bytes with SHA-256 `add1b2d7d7e90b5048821443d629613a93220404cd8fb7691c26e33078ba6aa1`. The strict limit permits 260 additional bytes. The freeze gate passed 40 comparisons and reproduced the official build report byte for byte. [Frozen v37](freeze-agent-v37-Codex-2026-12-18.md) remains unchanged.

All 34 planning reports reproduced on the distribution. The existing 4,156-path comparison remains at 3,519 correct. The five v37 stores improved from 564 to 598 correct out of 598. Across the additional planning cases the result moved from 321 to 459 of 558. Neither these results nor the new comparisons establish live performance.

The [new store study](analysis/v38-build/stores-Codex.json) improved from 283 to 425 of 484. It retained 160 correct orders. Of the 59 remaining failures, 47 paths charged without authorization and seven had prohibited cart edits, including three in both sets. Eight missed a required contact. The [consecutive-question study](analysis/v38-build/sequence-Codex.json) improved from 30 to 60 of 70, preserving 26 correct orders. All ten remaining failures charged after a long color choice lost a prior restriction. Two of them also made prohibited edits. These tests are separate local simulations. No new paid evaluation, registration or submission accompanied the freeze.

Run in Bash from `private/oro` with CPython 3.12 and assertions enabled.

```bash
set -euo pipefail
F=forks/fork_2
T=$F/analysis/v38-build
echo "add1b2d7d7e90b5048821443d629613a93220404cd8fb7691c26e33078ba6aa1  $F/agent_v38.py" | sha256sum --check
git show "b89cf210a:$F/agent.py" | cmp - "$F/agent_v38.py"
git show "b89cf210a:$F/dist/agent.py" | cmp - "$F/agent_v38.py"
git diff --exit-code b89cf210a 73049d776 -- "$F"
cmp "$F/dist/gate-v38.json" "$T/build-Codex.json"
python3 -IB "$T/audit-Codex.py" --snapshot "$F/agent_v38.py" | cmp - "$T/audit-Codex.json"
```
