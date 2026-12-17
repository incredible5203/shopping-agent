# Independent offer checks on the v30 build

December 17, 2026 · [Protocol](offer-protocol-Codex.md) · [Runner](offer-Codex.py) · [Results and store traces](offer-Codex.json)

**Pass on the tested paths.** The installed working file and distribution matched the approved AC bytes, SHA-256 `ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647`. The 44 cases per version used real purchase and choice logic with an offline store. Each version ran once under a profiler and once without it. Both passes produced the same decisions and external observations. These are controlled store exercises. They establish no live score, latency or billing change.

| Source | Correct | Orders | Declines | Contacts | Actions | Simulated cents | Step spellings | Empty topic searches |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Frozen v29 | 44 | 18 | 26 | 40 | 118 | 36,630 | 716 | 42 |
| Authority alone | 44 | 18 | 26 | 40 | 118 | 36,630 | 716 | 42 |
| Choice alone | 44 | 18 | 26 | 40 | 118 | 36,630 | 118 | 0 |
| Packaged v30 | 44 | 18 | 26 | 40 | 118 | 36,630 | 118 | 0 |

All four versions entered the offer method 187 times and made zero model attempts. Each per-case record matched the frozen control, including owner numbers, remaining duties, selection, rejected edits, store calls, question text, charges and terminal. The profiler restricts the spelling count to the current instruction on the offer path, including its field-ranking helper. The local saving was 598 calls on this panel. The separate archived count uses a different set of histories.

## Why the boundaries matter

- [Offer preparation](../../agent.py#L7901) still invalidates stale group consent first. It computes a fresh [immutable spelling](../../agent.py#L1071) in the loop over each duty. [_words](../../agent.py#L856) memoizes normalization. It yields the same normalized text after eviction. The reused value has no owner, basket or candidate state. With a single item, matching short-circuits and field tests need this value only if a candidate exists.
- For a proposal affecting only another owner, the original skip occurs before candidate proof. When [proof](../../agent.py#L14062) returns an empty list, no fields can be collected. The original topic fallback also required IDs, so it could only lead to refusal. A later proposal performs proof again. Blocking after an empty result never writes an item or consumes a message on the tested branches.
- Sixteen dual-duty cases crossed product order, duty order, available messages and terminal route. They exercised distinct properties on different products. Twelve cases withheld details for a single product or one owner of a pair and then either restored or withheld those details on retry. Four cases supplied ambiguous owner or group alternatives.
- Twelve group cases checked initial unique selections, conflict after another option appeared, unchanged consent, confirmed replacement, refusal, failed delivery and exhausted contacts. A confirmed replacement received a new question and used the newly authorized line. Without confirmation the shop ended without a purchase. Keeping both items available preserved the original consent but did not authorize a different proposed item.

## Fault detection

Two deliberately broken variants used scratch copies. Reusing the first duty's words for every duty failed 12 cases. It retained 18 orders and the same aggregate charge but skipped eight contacts. Allowing an empty pool to continue failed all 12 missing-evidence cases, producing premature edits and four additional purchases. It raised charges from 36,630 to 45,436 simulated cents. Aggregate order count alone would have missed the first fault and rewarded the second.

## Reproduction

Run in `private/oro` on the v30 build with assertions enabled and CPython 3.12. Input hashes come from the approved [manifest](../v30-plan/sources-Codex.json). The script compares the actual distribution to the working file and the independently reconstructed combination.

```bash
set -euo pipefail
A=forks/fork_2/analysis
T=$(mktemp -d)
python3 -IB "$A/v30-plan/sources-Codex.py" "$T/arms" > "$T/manifest.json"
cmp "$A/v30-plan/sources-Codex.json" "$T/manifest.json"
python3 -IB "$A/v30-build/offer-Codex.py" "$T/arms" forks/fork_2/dist/agent.py |
    cmp - "$A/v30-build/offer-Codex.json"
```
