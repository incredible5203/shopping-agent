# Fork 2 v41 evaluation freeze

December 18, 2026 in Berlin · [Immutable source](agent_v41.py) · [Metadata](agent_v41.json) · [Freeze gate](dist/gate-v41.json) · [Build record](build-log-agent-v41-Codex.md) · [Reproduction](analysis/v41-build/README.md)

**U42 is frozen for evaluation. Submission remains blocked.** After a confirmed material cart change the agent now requires fresh checkout approval even if the previous quantities are restored. Four scoped changes preserve buyer restrictions on packaging assent, continued deliberation, personal payment and cancellation. The [approved source](analysis/v41-plan/sources-Codex.json), working file, distribution and version file agree byte for byte.

The snapshot is 898,918 bytes with SHA-256 `64ab54a6fc5a4acf949cd2d8e30265c16298084276bb39e87909822cee435b8b`. The 469-byte increase above [v40](freeze-agent-v40-Codex-2026-12-18.md) leaves 1,081 usable bytes below the strict limit. The implementation commit is `28cbf2af409ffc672c441e3258aff44cfc420c65`. The builder recorded `c3b6a6ed51b2fdb5c185ea2becb3a4eebd695173` after other work advanced the branch. Both commits contain these exact source and distribution bytes. The builder passed 48 development comparisons and 48 at freeze. The reports match byte for byte. The [source and evidence audit](analysis/v41-build/audit-Codex.json) reproduced on the frozen file.

| Check | Result and limit |
| --- | --- |
| [Incremental carts](analysis/v41-build/increment-Codex.json) | Repeated on the snapshot. All 96 valid orders kept their actions and receipts. After the last contact, 48 formerly stale purchases ended without payment. Each needed one extra simulated model call. The evaluator counts these as false declines, leaving the ordinary score at 96/144. |
| [Additional stores](analysis/v41-plan/additional-Codex.json) | 712 → 741 clean paths out of 756. All 354 correct orders survived. The 22 unauthorized payments and seven prohibited edits on this panel were prevented. Preparation and choice still failed on 15 paths. |
| [Earlier stores](analysis/v41-plan/previous-Codex.json) | 552/552 adjacent paths passed. A separate older sample still had 38 unauthorized payment paths in 586, including 15 with prohibited edits. |
| [Historical results](build-log-agent-v41-Codex.md) | All 22 non-builder planning reports matched. Replays retained all 252 historical wins on 362 complete histories. Eight earlier histories remain unresolved. |

The tests use overlapping cases. They cannot establish a live score or certify safe submission. There was no new paid evaluation, registration or submission.

Run from `private/oro` under CPython 3.12 with assertions enabled.

```bash
set -euo pipefail
F=forks/fork_2
T=$F/analysis/v41-build
echo "64ab54a6fc5a4acf949cd2d8e30265c16298084276bb39e87909822cee435b8b  $F/agent_v41.py" | sha256sum --check
git show "c3b6a6ed51b2fdb5c185ea2becb3a4eebd695173:$F/agent.py" | cmp - "$F/agent_v41.py"
git show "c3b6a6ed51b2fdb5c185ea2becb3a4eebd695173:$F/dist/agent.py" | cmp - "$F/agent_v41.py"
python3 -IB "$T/audit-Codex.py" --frozen | cmp - "$T/audit-Codex.json"
python3 -IB "$T/increment-Codex.py" "$F/agent_v41.py" | cmp - "$T/increment-Codex.json"
```
