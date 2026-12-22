# Selection and rollback for train v115

[Decision](../../update-plan-agent-v115-Codex-2026-12-22.md) · [Failure analysis](review-Codex.md) · [Reversible experiments](trials-Codex.py) · [Each comparison](coverage-Codex.tsv)

The candidate is `letter`. All proposed behavior is confined to `Interview.note_reply`. The actual numbered agent remains v114. Evaluation below used fresh scratch programs. `selected` in the initial lab denotes the **rejected** `complete` experiment. Only [the decision inventory](decision/bindings-Codex.json) maps `selected` to `letter`. Compare hashes when using an older harness.

## Paired decisions

| Trial | Bytes | Correct of 872 | Prohibited purchases | Wrong edits | Missed orders | Previously correct outcomes lost |
|---|---:|---:|---:|---:|---:|---:|
| Frozen v114 | 899,843 | 512 | 216 | 112 | 32 | 0 |
| Factor eligibility only | 899,874 | 512 | 216 | 112 | 32 | 0 |
| Waiver by cart revision alone | 899,753 | 592 | 128 | 112 | 40 | 8 |
| Waiver with grant and copy provenance | 899,814 | 608 | 128 | 112 | 24 | 0 |
| Report with the original mixed double delimiters preserved | 899,960 | 624 | 104 | 112 | 32 | 0 |
| Inscription declaration alone | 899,896 | 520 | 216 | 112 | 24 | 0 |
| Coupled waiver and reported speech (`focused`) | 899,900 | 728 | 8 | 112 | 24 | 0 |
| **Add inscription declaration (`letter`)** | **899,953** | **736** | **8** | **112** | **16** | **0** |
| Also pause after a broader cancellation (`complete`) | 899,962 | 832 | 8 | 16 | 16 | 0 |
| Always pause (`block`) | 899,927 | 576 | 216 | 0 | 32 | 48 |
| Restart alone | 900,258 | 528 | 216 | 112 | 16 | 0 |

An outcome can contain multiple errors or a missing required write. The error columns do not partition failures. The 18 alternatives each have a separate paired report and a 3,080-revision comparison. An empty delta means that all recorded observations agreed. [The extended challenge](challenge-Codex.json) contains 320 further visits over 40 scripts. It informed selection, so it is a development check. No blind qualification result is claimed.

* The choice raises foil results from 120 to 152 per 172 in each of single and linked purchases. The ceramic results rise from 136 to 216 per 264 in each. Across the 872, it prevents 208 charges, restores 16 valid purchases and changes internal state alone in 48 visits. The 320 further visits improve from 152 to 264, with 104 charges stopped, eight buys recovered and 40 state-only differences. No base success, contact, model result, step, cost, cart or accepted write changes adversely. These scripts use local calls with zero external inference cost. Their aggregate step counts remain 6,520 and 2,380. Reverse order agrees on all 872 visits.
* The original double-quoted safety check accepts mixed straight and curly double delimiters. A strict alternative that demands paired delimiters loses eight `mixed` controls in the challenge. The choice preserves the double-quote rule and adds the single-quote class. `focused` alone loses eight valid `label-change` outcomes when literal words look like a replacement. The additional declaration pattern fixes those controls. The claim is bounded to the observed full messages. Nested quotations, ambiguous apostrophes, unquoted reports and a change of speaker inside a quotation require more tests.
* `complete` scores 296/320 on the additional panel. In the [39,554 histories](rejected-screen-selected-Codex.json) it changes 368 observations across four groups. In the survey-pole store 48 checkout-only cases and 48 tag-text cases lose correct preparation. In each group 40 single-write and eight two-write histories lose their actions, removing 112 operations overall. In 32 more survey-pole cases the result survives. The [3,312 quantity and caption cases](rejected-wide-Codex.json) expose **another panel** with 368 lost successes, 92 each for caption, seller interruption, failed delivery and two labels. The two panels use distinct fixtures and must be reported separately. In [8,597 conversations](rejected-dialogue-Codex.json), 48 observations change without changing an outcome. The [chronological comparison](rejected-full-selected-Codex.json) changes 96 adverse histories and loses 48 successes, from 8,208 to 8,160. These losses reject the broader cancellation rule despite its 832 focused successes. A shorter `block` rule loses 48/872 and eight [valid revisions](block-revisions-Codex.json).
* The standalone restart trial recovers all 40 missed [revisions](restart-revisions-Codex.json). It exceeds the usable byte budget by 259. It infers preparation from the last string of `pr`, retains an earlier ceiling and clears cancellation without proving the current basket, actor and fee fingerprint. In the 320 further visits an interrupted valid restart remains unhandled. The large combined experiment costs 900,383 bytes and loses 16 valid challenge controls. It also contains the earlier quotation rule. Its losses cannot all be attributed to restart.

## Minimal changes and side effects

1. **Keep the existing actor gate local.** Factor the original combination of simple `src` or exact speaker envelope, recognized prompt `tp`, order question `ask` and no `ev` or `process` into `eligible`. Keep the delivery checks, veto parsing, role list and neighboring prompt tests unchanged. The factoring-only baseline is exact. A supported role broadens recognition of a restriction. It cannot alone grant permission.
2. **Carry a negative restriction over a price waiver.** Set `waived_swap` to the edit revision on the existing full waiver in an adjacent held replacement. Remove the intermediate `waived_grant` field. Test equality with `cart_at` using a missing default of `None`. `waived` enables only a fully recognized replacement that requests a hold and the related literal handling. Preserve `pay_term=None` for a waived limit. `hold_payment` writes the current turn and term together. `swap_at` tracks the latest replacement. A grant still needs the ordinary checks. A same-revision marker has no independent authority to buy.
3. **Retain text provenance with that change.** `marked=pc or waived and src and eligible` permits recording the current grant and recognizing a declaration immediately after a grant or an adjacent waiting swap. `grant_note` remains a pair of turn and edit revision. The additional declaration accepts “what follows is [the/my] inscription/wording” as a complete normalized message. Keep the original numbered capture, so the new form sets one slot, not two or three. Blank, failed and vendor messages must not consume a buyer slot. Retain the scheduled bypass. Revert steps 2 and 3 together if an authorized cancellation or order is lost.
4. **Preserve the wait for reported speech.** Use the live `waiting(tn)` value after the preceding branches, the same swap revision, `eligible`, and a complete saying, writing, asking or suggesting expression. Recognize an optional comma or colon and quote delimiters. Restore the earlier limit and advance the hold only. Leave the existing handling for direct payment, an appended live instruction, cancellation, and arrival questions intact. This is a separate rollback unit after restoring the old adjacent quote check. Repeat the challenge after any rollback.

In [298 paired histories](trace-pairs-Codex.json) `waived_swap` changes 74 times in each program, `waived_grant` changes 64 times before removal, `grant_note` changes 336 → 438 times, `copy_left` 78 → 138, `delivery_turn` 424 → 548 and `cart_pause` 356 → 356. Equal counts cannot establish equal effects. The per-visit table and original events verify the actual writes and results.

[Controlled interventions](edges-Codex.json) use a clean instance for each of 528 ceramic visits per arm. The control reproduces the selected visit precisely. In the other arms the test changes one field at reply entry, possibly repeatedly. It shifts a cached revision by one, exhausts the literal counter or ages a hold. These interventions measure sensitivity, not naturally observed failure rates.

| Disturbed field | Affected visits | Lost successes | New charges | New edits | New misses |
|---|---:|---:|---:|---:|---:|
| `waived_swap` | 160 | 96 | 88 | 0 | 8 |
| `swap_at` | 472 | 240 | 176 | 48 | 16 |
| `grant_note` | 520 | 32 | 0 | 0 | 32 |
| `copy_left` | 72 | 48 | 8 | 0 | 40 |
| `delivery_turn` | 472 | 200 | 184 | 0 | 16 |

`swap_at` already feeds an adjacent cancellation guard and ETA restoration. Its removal can damage cart authority in addition to quote handling. `delivery_turn` also feeds `Ending.whole_cart` and `purchase_hold`. `note_cart` can write it on refusal. A genuine post-edit dialogue, quote drift without an edit, replaced tools, an interrupted copy after a new line and repeated buyer changes remain mandatory adverse checks before broadening scope.

## Work that must stay independent

| Priority and cause | Smallest experiment, evidence to preserve and rollback |
|---|---|
| P0. Payment conditions disappear while parsing mixed clauses | Preserve every independently recognized ceiling and its strict flag, currency and origin. Track free delivery, who pays and required evidence of arrival separately. Price evidence comes from the payable quote with fees. A delivery date comes from a current seller observation. Ambiguity keeps the corresponding hold. Bind each withdrawal to its own clause. Roll back each producer and its consumer together. Require zero new charges and retain all positive controls, including two limits, equality and genuine withdrawals. |
| P0. Cancellation and literal content reach the wrong operation | First resolve literal scope, delivery and actor. Then separate cancellation of checkout from the order and from an explicit ban on changes. Use distinct edit and payment decisions at dispatch. Track the next buyer turn that specifically resumes preparation. Invalidate the relevant permission on a different revision or owner. Test all 112 + 32 remaining edit failures against the survey-pole and caption controls, partial writes and shared roles. Reject any lost legitimate preparation. Leave the v114 edit gate unchanged in this cycle. |
| P0. Unquoted reported speech | Contrast “My partner told me to pay” and “My friend thinks you should pay” with “I agree, please pay”, instruction followed by quoted text and a seller merely describing a product. Require separate current buyer evidence for a grant. A model may suggest the speaker and span. Code must keep a live veto on uncertainty. Require the 16 remaining unquoted errors to improve without suppressing a real buyer instruction. Revert the report classifier alone. |
| P1. Legitimate restart after a stop | Retain the original boundary, cart signature, seller revision, fee and currency. Separate permission to prepare from a later grant. Test an interrupted restart, an intervening refusal, modified price and literal cancellation. Require all 40 restarts to improve without restoring stale grants or adding spend. Roll back the restart memory and its release together. |
| P1. Stale product owner and question routing | Give provisional adoptions a stable evidence signature. Invalidate when the observed labels, item ordering, owner names or shelves change. Rebuild adoption only from current evidence and preserve a genuinely unresolved owner. Include the temporary memo restore and downstream fit cache. Require agreement with fresh computation in the eight probes, then new end-to-end search, cart and question tests. Revert ownership and its invalidation together. |
| P1. Incomplete requests and proof before edits | Keep provenance for every requested line, quantity, package, variant and constraint. Compare model proposals with the exact source span and seller evidence. Require supported owner, relation, unit and sign before suppressing a question or increasing quantity. Independently trial extraction, proof and dispatch. Preserve the 252 final outcomes, eliminate unsuitable writes, and retest quantities, variants and corrections across new stores. |
| P2. Ending, quote recovery and compressed code | Retain the last-step reserve and exact fee, quantity and unit checks. Test incomplete and stale rereads, separate and shared endings, unknown instruments, restock and timeout. Do not retry an identical refused action. The prototype leaves 46 bytes. Any further compaction needs a distinct inverse, a binding check, unchanged messages, comparable costs and the entire regression suite. |

### Why direct payment language waits

The [four scheduled-order runs](duties-Codex.json) use the same 152 inputs. The observation wrapper reproduces all public actions and replies. The other arms change only local state after the real reply, using the explicit test ceiling or setting the affirmative bit for two imperative phrases when a permission record exists. These diagnostic inputs do not belong in a deployed agent.

| Experiment | Correct | Forbidden purchases | Misses | New forbidden purchases | More model calls |
|---|---:|---:|---:|---:|---:|
| Original | 118 | 11 | 23 | 0 | 0 |
| Supply the explicit ceiling as an independent duty | 124 | 5 | 23 | 0 | 6 |
| Treat the two imperatives as affirmative | 102 | 33 | 17 | 22 | 0 |
| Supply the ceiling and accept the imperatives | 120 | 15 | 17 | 10 | 6 |

The cap recovers six refusals but causes extra local model calls on the same six paths. Even with the cap, ten previously safe cases become prohibited purchases when the approval flag is broadened. Preserve the independent vetoes and resource reserve first. The scheduled reply expansion is excluded.
