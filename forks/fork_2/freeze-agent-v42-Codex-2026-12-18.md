# Fork 2 v42 evaluation freeze

December 18, 2026 in Berlin · [Immutable source](agent_v42.py) · [Metadata](agent_v42.json) · [Freeze gate](dist/gate-v42.json) · [Build record](build-log-agent-v42-Codex.md) · [Reproduction](analysis/v42-build/README.md)

**U43 is frozen for evaluation. Submission remains blocked.** In [reply processing](agent_v42.py#L8637) the agent checks explicit seller roles before acting on an apparent authorization. It keeps existing buyer restrictions on supported product preference turns and recognizes personal payment on a scoped optional question for one item. The scope matches the [approved plan](update-plan-agent-v42-Codex-2026-12-18.md). Only `Interview.note_reply` changed behavior.

## Frozen bytes

The version file, working source, distribution and [approved candidate](analysis/v42-plan/sources-Codex.json) match byte for byte. The snapshot is **897,766 bytes** with SHA-256 `cb501173494ff4cd5293c4498b5718c61126d2fc5c97c58e353ad04683c5843d`. It saves 1,152 bytes from [v41](freeze-agent-v41-Codex-2026-12-18.md), leaving 2,233 usable bytes below the strict limit. Implementation commit `3fd6bc0b9b18c7d21e55cad9156eb703e1ca05fb` and the builder's recorded commit `183bc0bf73ee13d7aaae581cd7f32befa2720031` contain identical source and distribution files. Other work advanced the branch during the freeze.

The builder passed 50 comparisons during development and 51 at freeze. The highest unpublished structural and prompt similarities at freeze were 0.320101 and 0.774782 against the 0.98 ceiling. The only field that changed in the gate report was the comparison count after [fork_5 v7](../fork_5/agent_v7.py) was added. During the freeze the [inventory check](analysis/v42-build/corpus-Codex.py) located both original peer distributions in [fork_4 v21](../fork_4/agent_v21.py) and [fork_5 v6](../fork_5/agent_v6.py). All 50 planning inputs remained covered. The [evidence audit](analysis/v42-build/audit-Codex.json) and the [last-contact experiment](analysis/v42-build/renewal-Codex.json) reproduced on the immutable file.

## What the tests establish

| Offline test | Result and limit |
| --- | --- |
| [Combined restrictions](analysis/v42-plan/challenge-Codex.json) | 268 → 512 of 544 correct with all 252 valid orders retained. Of the 32 residual cases, 28 involved a prohibited payment, 20 involved a prohibited edit and 16 involved both. |
| [Older stores](analysis/v42-plan/historic-Codex.json) | 523 → 541 of 586 clean. The 195 correct purchases survived. Ten unauthorized payments remain, including five cases with unauthorized cart changes. |
| [Last contact after restoration](analysis/v42-build/README.md) | 112/112 respected current consent. Preserved 32 buyer orders and 16 failed deliveries. Blocked 64 orders previously accepted on seller replies. This used 64 more mock requests and no extra contacts. The simulator still scores only 32/112 as successful orders. |
| [Automatic retry](analysis/v42-plan/retry-Codex.json) | 24 → 60 of 60 respecting consent, 18 → 28 authorized orders. Contacts rose from 66 to 108. A competing obligation may need the last message. |
| [Regression and replay](build-log-agent-v42-Codex.md) | All 25 non-builder reports matched. The 362 completed historical replays kept all 252 previous wins. Eight older histories remain unresolved. One separate required-choice case lost its expected preparation when the seller's answer was rejected. |

The panels overlap. They do not predict a live score. The offline release check still refuses promotion. No paid evaluation, registration or submission took place.

## Verify the snapshot

Run from `private/oro` under CPython 3.12 with assertions enabled.

```bash
set -euo pipefail
F=forks/fork_2
B=$F/analysis/v42-build
echo "cb501173494ff4cd5293c4498b5718c61126d2fc5c97c58e353ad04683c5843d  $F/agent_v42.py" | sha256sum --check
git show "183bc0bf73ee13d7aaae581cd7f32befa2720031:$F/agent.py" | cmp - "$F/agent_v42.py"
git show "183bc0bf73ee13d7aaae581cd7f32befa2720031:$F/dist/agent.py" | cmp - "$F/agent_v42.py"
python3 -IB "$B/audit-Codex.py" --frozen | cmp - "$B/audit-Codex.json"
python3 -IB "$B/renewal-Codex.py" "$F/agent_v42.py" | cmp - "$B/renewal-Codex.json"
```
