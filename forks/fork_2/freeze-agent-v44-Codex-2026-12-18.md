# Fork 2 v44 evaluation freeze

December 18, 2026 in Berlin · [Immutable source](agent_v44.py) · [Metadata](agent_v44.json) · [Freeze gate](dist/gate-v44.json) · [Build record](build-log-agent-v44-Codex.md) · [Reproduction](analysis/v44-build/README.md)

**U45 is frozen for evaluation. Submission remains blocked.** [The reply handler](agent_v44.py#L8637) checks order-response chains, preserves the buyer's restrictions on compound cancellation and personal-payment answers and requires a fresh explicit grant after a narrowly identified print instruction.

The [verified candidate](analysis/v44-plan/sources-Codex.json), installed source, distribution and version file agree byte for byte. The snapshot is **898,517 bytes** with SHA-256 `934cf25a21a65dec6bec025281a06a6f359edcb0bf2180154c607bc47bd5cc48`. The 160-byte reduction from [v43](freeze-agent-v43-Codex-2026-12-18.md) leaves 1,482 usable bytes below the strict size limit. Implementation commit `5f06f186c6b77ca29ecfbdcfde1fc8d930ceaa4d` and the builder's recorded commit `233e12b603526ea23f27974d192220200b673d82` contain identical source and distribution files. Other work advanced the branch during verification.

The repository builder passed 54 comparisons on the installation and 56 at freeze. Maximum unpublished structural and prompt similarities were 0.319647 and 0.76979 against the 0.98 ceiling. The [source and evidence audit](analysis/v44-build/audit-Codex.json) and both independent store checks reproduced from the immutable version. The refusal to authorize submission was verified separately.

| Offline evidence | Result and boundary |
| --- | --- |
| [Strict combined test](analysis/v44-plan/strict-Codex.json) | 424 → 496/504, retaining the original eight contradictory flags. The independent action check verifies no edit, charge or nonempty basket on these cancellations. Valid receipts rise from 184 to 192. |
| [New combinations](analysis/v44-plan/boundaries-Codex.json) | 128 → 320/352. There are still 16 unauthorized payments and 24 prohibited edit paths, with eight overlapping. |
| [Final contact and retries](analysis/v44-plan/contacts-Codex.json) | 192/192 respecting consent at the final contact and 114/114 correct retry outcomes. An extra simulated gate call was needed for each of the 48 newly blocked purchases. |
| [Independent basket study](analysis/v44-build/basket-Codex.json) | 104 → 128/160, including 40 valid purchases. Sixteen unapproved charges and 16 missed orders remain. No loss on earlier clean cases. The [batch-capable store](analysis/v44-build/batch-Codex.json) confirmed outcomes on both versions. |
| [Historical controls](analysis/v44-plan/audit-Codex.json) | 28 non-builder reports matched. The 12 older store panels were unchanged. The 362 completed request replays retained 252 wins. Eight histories remain unresolved. |

These histories overlap. They do not measure a live score. No paid evaluation, registration or submission took place.

## Verify the snapshot

Run from `private/oro` under CPython 3.12 with assertions enabled.

```bash
set -euo pipefail
F=forks/fork_2
K=$F/analysis/v44-build
echo "934cf25a21a65dec6bec025281a06a6f359edcb0bf2180154c607bc47bd5cc48  $F/agent_v44.py" | sha256sum --check
git show "233e12b603526ea23f27974d192220200b673d82:$F/agent.py" | cmp - "$F/agent_v44.py"
git show "233e12b603526ea23f27974d192220200b673d82:$F/dist/agent.py" | cmp - "$F/agent_v44.py"
python3 -IB "$K/audit-Codex.py" --frozen | cmp - "$K/audit-Codex.json"
for check in basket batch;do
  python3 -IB "$K/$check-Codex.py" "$F/agent_v44.py" | cmp - "$K/$check-Codex.json"
done
```
