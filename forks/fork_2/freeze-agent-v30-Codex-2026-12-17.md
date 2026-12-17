# Fork 2 v30 evaluation freeze

December 17, 2026 · [Immutable source](agent_v30.py) · [Version record](agent_v30.json) · [Gate](dist/gate-v30.json) · [Development build](build-log-agent-v30-Codex.md) · [Offline audit](analysis/v30-build/audit-Codex.json)

U31 freezes the exact working source and distribution from commit `2f6aaac8b6fd2bcf246066c36b8123997b4bb16e`. The strict UTF-8 artifact has 896,335 bytes and SHA-256 `ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647`. Another 3,664 bytes can fit strictly below 900,000.

The independent build audit reproduced the committed report before freezing. The repository builder passed the local checks. The comparison count increased from 30 to 31 with the additional frozen fork_4 v8. The worst unpublished structural and prompt similarities remained 0.323655 and 0.715408. All gate fields except the comparison list and count matched the development record.

**Evaluation baseline only.** The operation hold protects explicit continuity replies. Property answers, subsequent payment restrictions, amount conditions and multiple-product cancellation still have unsafe cases. The earlier recorded outcomes came from v29 replay. No new paid evaluation, submission or service acceptance is associated with this freeze.

Run in `private/oro` to verify the immutable copy without writing a version.

```bash
set -euo pipefail
F=forks/fork_2
echo "ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647  $F/agent_v30.py" | sha256sum -c -
test "$(wc -c < "$F/agent_v30.py")" -eq 896335
for file in agent.py dist/agent.py
do
    git show "2f6aaac8b:$F/$file" | cmp - "$F/agent_v30.py"
done
```
