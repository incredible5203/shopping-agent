# Fork 2 v43 evaluation freeze

December 18, 2026 in Berlin · [Immutable source](agent_v43.py) · [Metadata](agent_v43.json) · [Freeze gate](dist/gate-v43.json) · [Build record](build-log-agent-v43-Codex.md) · [Reproduction](analysis/v43-build/README.md)

**U44 is frozen for evaluation. Submission remains blocked.** [Reply processing](agent_v43.py#L8637) now checks an additional business role and the immediate nested reply, retains buyer restrictions through supported compound answers and distinguishes physical packaging assent from checkout. No other method body changed.

The [approved candidate](analysis/v43-plan/sources-Codex.json), working source, distribution and version file agree byte for byte. The snapshot is **898,677 bytes** with SHA-256 `ae1b642cab50d6e7dc8ce8bf603696500366f724c9af58d39778fc14cbf3a537`. The 911-byte increase over [v42](freeze-agent-v42-Codex-2026-12-18.md) leaves 1,322 usable bytes below the strict size limit. The builder recorded implementation commit `f49d80ebe83e9c7c03b32a11065580ef395bb1c9`.

The repository builder passed 52 comparisons on the installation and 54 at freeze. The highest unpublished structural and prompt similarities at freeze were 0.320034 and 0.76979 against the 0.98 ceiling. The inventory includes peer versions added during verification. The [source and evidence audit](analysis/v43-build/audit-Codex.json) and [new last-contact test](analysis/v43-build/channel-Codex.json) reproduced on the immutable file. The release check rejected promotion as expected.

| Offline test | Result and limit |
| --- | --- |
| [Strict combined test](analysis/v43-plan/strict-Codex.json) | 220 → 424 of 504 clean. All 184 valid purchases survived. Of the 80 residuals, 48 involved an unauthorized payment and 56 involved an unauthorized write. These overlap on 32 paths. Eight valid orders were missed. |
| [Earlier challenge](analysis/v43-plan/dialogue-Codex.json) | 512 → 544 of 544 clean, retaining 252 valid orders. A separate public set improved from 36 to 42 of 48. |
| [Final contact after quantity restoration](analysis/v43-build/README.md) | 80 → 144 of 192 respecting actual approval. The candidate kept 48 valid receipts and blocked 64 purchases. Another 48 purchases still lacked consent. Each additional decline required one extra simulated gate call. |
| [Earlier stores](analysis/v43-plan/history-Codex.json) | 541/586 unchanged. Ten unauthorized payments remain, five also involving prohibited edits. |
| [Regression record](build-log-agent-v43-Codex.md) | All 25 non-builder reports matched. The 362 completed historical replays kept 252 prior wins. Eight histories remain unresolved. Automatic re-asking used more contacts in two controlled studies. |

These overlapping histories do not predict a live score. No paid evaluation, registration or submission took place.

## Verify the snapshot

Run from `private/oro` under CPython 3.12 with assertions enabled.

```bash
set -euo pipefail
F=forks/fork_2
T=$F/analysis/v43-build
echo "ae1b642cab50d6e7dc8ce8bf603696500366f724c9af58d39778fc14cbf3a537  $F/agent_v43.py" | sha256sum --check
git show "f49d80ebe83e9c7c03b32a11065580ef395bb1c9:$F/agent.py" | cmp - "$F/agent_v43.py"
git show "f49d80ebe83e9c7c03b32a11065580ef395bb1c9:$F/dist/agent.py" | cmp - "$F/agent_v43.py"
python3 -IB "$T/audit-Codex.py" --frozen | cmp - "$T/audit-Codex.json"
python3 -IB "$T/channel-Codex.py" "$F/agent_v43.py" | cmp - "$T/channel-Codex.json"
```
