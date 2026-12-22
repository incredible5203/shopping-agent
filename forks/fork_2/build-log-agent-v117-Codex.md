# Train v117 build review

22 December 2026 in Berlin · [Decision](update-plan-agent-v117-Codex-2026-12-22.md) · [Implementation and replay instructions](analysis/v117-build/README.md) · [Validation](analysis/v117-build/validation-Codex.json)

## Scope and reconstruction

Commit `86669b0f5f110f7a0626652d2c35aa26aaa51c8d` pins v116 and the v117 decision. [Reconstruction](analysis/v117-build/implement-Codex.py) checks every recorded plan input, applies the [edits](analysis/v117-build/patch-Codex.json) in order, compiles each stage and verifies the inverse edit byte for byte. Restoring the compacted `Interview.note_reply` produces the same syntax tree throughout. There is no change to dispatch, catalog interpretation, tool formats, prompts or prices.

| Stage | Bytes | Correct of 2,440 | Change |
|---|---:|---:|---|
| Frozen v116 | 899,864 | 2,088 | Control |
| factor | 899,679 | 2,088 | Share PROOF, ALNUM and CONFIRMED |
| compact | 899,709 | 2,088 | Bind reported speech once in the reply method |
| words | 899,845 | 2,272 | Recognize additional speakers, verbs, negation, punctuation and qualified endings |
| both | 899,883 | 2,376 | Preserve an existing edit pause on advice or acknowledgement |
| bounded | 899,984 | 2,384 | Honor a cancellation adjacent to approval even across a cart revision |

The ordinary builder emitted the identical source and distribution with SHA-256 `443608483b663620abac522cc8b841aede5de61b841e75874f266094277fe038`. The strict limit leaves 15 usable bytes. Revert through the reviewed v116 control if any gate fails. Do not mix individual regenerated files from separate stages.

## Effects and limits

[Reply handling](agent.py#L7931) uses the delivered buyer's normalized text and current turn. A reported suggestion can carry forward an existing wait tied to the same replacement and cart. It cannot grant payment. The pause branch checks the same report only for an existing cancellation. `recent` tests the previous turn of `grant_note`, defaulting to a negative index. It permits normalized cancellation matching and a pause after an intervening edit. The original revision check, checkout-only exclusion and resumption check remain. The test on the old turn is used for revocation only. A wider rule tied to any historical grant failed the interleaved controls.

Both installed files reproduce the [reviewed observations](analysis/v117-build/focus-Codex.json) in both orders and in isolated groups. There are 184 payment-only gains, 104 edit-only gains and eight with both, plus 56 state-only differences. All earlier successes survive, with zero extra contacts, reads, steps, edits, expense or model calls on the main set. Steps fall from 15,928 to 15,760. The remaining 56 are missed orders. These scripted visits do not estimate competition scores.

| Other tests, overlapping | v116 correct | v117 correct | v117 wrong payments / wrong edits / misses |
|---|---:|---:|---:|
| Edits between turns | 280/488 | 436/488 | 0 / 12 / 40 |
| Other wording | 80/256 | 200/256 | 40 / 8 / 8 |
| Separate wording | 96/192 | 128/192 | 40 / 32 / 8 |
| Later interruption | 52/112 | 52/112 | 24 / 44 / 8 |
| Isolated messages | 192/256 | 200/256 | 24 / 40 / 16 |

The unchanged controls include 21 complete interpretations in 48 brief tests, 144 seller decisions and four stale cached owners across eight probes. These failures limit deployment confidence. The [historical record](analysis/v117-build/history-Codex.json) includes 3,040/3,080 revisions, 118/152 compound cases, 292/376 approval cases, 4,328/4,576 quantity checks and 252 correct final product outcomes with 126 earlier unsuitable edits. In the 34,640 physical controls 16 still have an edit error. The wider 39,554 store histories retain previous limitations, including 8,208/10,704 correct chronological visits with 24 unfinished and 552/568 protection cases. The three orderings of 8,597 conversations include 4,569 fully correct and 384 missed orders per ordering. Counts across families cannot be summed.

## Independent checks

The [builder](analysis/v117-build/development-Codex.json) checked 175 peers. The team comparison checked 193 with worst overlap zero. Current independent checks pass 49/49, with 67 duties, 56 holds, 21 page and nine resource checks. Legacy results remain 3/4, 1/4, 5/7, 15/25 and 38/42, including the last suite's exit status 1. These are retained failures. The 672 recovery cases retain their traces.

The [index](analysis/v117-build/README.md) follows all 19,356 compiled scope and name pairs. The working and distribution profiles vary in only three read counters inside `CatalogRows.owner_of`. Two fixed seeds isolate that variation to short-circuit traversal in `Interview.adopt_labels`. Neither the accepted effects nor the recorded ownership decisions differ. No submission, paid run or live account operation was performed.
