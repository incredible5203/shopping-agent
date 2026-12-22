# Train v118 implementation and release checks

22 December 2026 in Berlin · [Approved plan](update-plan-agent-v118-Codex-2026-12-22.md) · [Verification guide](analysis/v118-build/README.md) · [Recorded checks](analysis/v118-build/validation-Codex.json)

## Scope and bytes

The [reconstructor](analysis/v118-build/implement-Codex.py) pins commit `18a5b880e9fa1e6f67fd5577cb7fcd9504446ec9`, the 899,984-byte v117 archive and the 180 plan inputs. The [four stages](analysis/v118-build/patch-Codex.json) compile independently and reverse to their exact parent. The inverse constant transformation restores the initial syntax tree. At each subsequent stage restoring one method restores the preceding tree. The ordinary builder emits the same working and distribution bytes. SHA-256 is `940d252555b1a8d006c096ba86ba24e77bfa61db6336894da53b67ed5abc70a6`, leaving 291 usable bytes below the strict limit.

| Stage | Bytes | Effect and rollback boundary |
|---|---:|---|
| compact | 899,247 | Six shared strings. The [ledger](analysis/v118-plan/literal-sites-Codex.tsv) reconciles 213 token sites, 215 loads and 98 indirect expressions. The two accesses in the message-cache loop are emitted twice. |
| scope | 899,338 | [Request.request_scope](agent_v118.py#L2981) accepts one non-revised buy or order head ending with one literal property. The later hold or stop can now be reached. |
| scoped | 899,461 | [Request.read_items](agent_v118.py#L2811) recognizes a missing property before a limited terminal wait or prohibition. Only the match input changes. The original request still reaches prices, roles and action scope. |
| narrow | 899,708 | [Interview.note_reply](agent_v118.py#L7937) recognizes additional reported advice, acknowledgements, delivery questions and indecision. The existing source, revision and scheduling checks still constrain the state that can be preserved. |

Revert a failed stage to the preceding exact hash and repeat the decision checks. Any different combination requires renewed assessment. No new model call or tool schema was introduced.

## Physical results

Both [artifacts](analysis/v118-build/focus-Codex.json) reproduce the selected program in mixed, reversed and isolated seller runs. The 3,688 mixed visits improve from 3,200 to 3,408. All previous successes survive. Exactly 152 wrong charges and 56 wrong edit histories are prevented. Forty other histories differ in intermediate state alone. No visit gains a new error, extra step, read, edit, expense, contact or inference request. Steps decrease from 22,508 to 22,424. Remaining faults include 104 wrong payments, 128 wrong edits and 112 misses. These labels can overlap.

| Separate tests | Correct in v118 | Interpretation |
|---|---:|---|
| Edit around a grant | 436/488 | Previously accepted line preserved |
| Later interruption | 68/112 | 16 additional successes |
| New delayed cases | 104/192 | 24 additional successes |
| One property before a reply | 56/80 | 4 wrong payments and 24 wrong edits remain |
| One property with replies | 76/256 | 92 wrong payments and 128 wrong edits remain |
| Further confirmation phrases | 72/128 | 56 wrong payments remain |
| Brief accuracy and seller decisions | 24/48 and 144/144 | Three previously lost properties recovered. Of 36 ambiguity controls only three explicit cancellations change to stop. |

An initial replay of delayed linked cases reconstructed the input from sorted JSON keys. The cartridge ID sorted before the filter ID, reversing the expected write sequence. Recreating the original insertion order from the pinned generator recovers the exact histories. The [additional reverse-line study](analysis/v118-build/sequence-Codex.json) deliberately reverses all 96 linked cases on both versions. On each, 68 histories change accepted edit order. The same 136 edits, per-case multiset of proposed and accepted lines, cart, receipt, charge, ending, contacts and effort survive permutation. Across these cases payments decrease from 56 on v117 to 44 on v118. The strict comparison on the original order is retained.

## Independent assessment and remaining limits

The [build report](analysis/v118-build/development-Codex.json) passes 176 comparisons. The [history](analysis/v118-build/history-Codex.json) includes 194 team comparisons with zero worst overlap, 49/49 current checks, 67 duties, 56 holds, 21 page checks, nine resource scenarios and 672 recovery histories. Legacy results remain 3/4, 1/4, 5/7, 15/25 and 38/42 with the final suite exiting 1. Previous failures are recorded.

The [dependency audit](analysis/v118-build/README.md) covers 19,486 names by scope, all 619 fields and the actual consumer groups. The two installed profiles have 1,078 and 1,637 fewer reads respectively than the planned run at each of three owner lookup sites. The only caller with varying uncached lookup counts across fixed seeds is the generator inside `Interview.adopt_labels`. State transitions and contract observations agree. Four stale results in eight owner probes still require separate correction.

Earlier limitations remain across 39,554 store histories, 10,704 chronological cases and 568 protections. The 3,080 revisions retain 40 misses. The 376 approval and 152 compound panels retain 84 and 23 misses respectively, with 11 wrong payments in the latter. The 4,576 quantity tests retain 248 failures. The 252 correct final product histories include 126 earlier unsuitable changes. Each of three orders of 8,597 conversations has 4,569 fully correct visits, 384 missed purchases and 1,664 false success reports. These scripted, overlapping tests do not establish end-to-end live model performance. The version is for local evaluation. No paid run or submission occurred.
