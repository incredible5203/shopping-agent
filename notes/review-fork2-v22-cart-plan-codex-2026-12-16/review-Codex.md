# fork_2 v22 cart evidence plan review by Codex

16 December 2026 · [Plan reviewed at dfcedd272, now finalized](../../forks/fork_2/update-plan-agent-v22-cart-evidence-2026-12-16.md) · [Anthony's preservation review](../../forks/fork_2/analysis/v22-plan/cart-evidence-preservation-review.md)

**Recommendation — keep the development build on hold. Proceed with the offline repairs after adding three paired controls and a third paid comparison.** The current plan addresses the observed checkout failures. The tests below identify additional ways a build could satisfy the named examples while still spending too much or losing a better offer. The examples use controlled stores. Their frequency in live runs is unknown.

## Scope and evidence

The [December 16 revision](../../forks/fork_2/update-plan-agent-v22-2026-12-16.md) superseded the December 15 draft. The [Q trial](../../forks/fork_2/paid-eval-agent-v22.md#L35) lost one complete KP6 basket and gained none on KL6. Retaining v21's question policy is justified on this evidence. The latest plan keeps all six checkout routes, including emergency finish, current-cart consent, explicit decline, search bounds and provider settings. Its order of work is sound.

1. Independently validate store actions, quote revisions, per-item limits across multiple SKUs, review reasons and record completeness.
2. Keep the ability to verify a full cart write after a price refusal. Reconcile all mandatory charges. Require transaction prices on the lines covered by each restriction.
3. Show plausible alternatives for inspection. Require product, quantity, stock and comparable price or measurement evidence for a binding recommendation or veto.
4. Verify each change separately, then test the combined candidate with unseen combinations and strict replay. Keep paid evaluation, freeze and submission as separate decisions.

The [paid reference](../../forks/fork_2/paid-eval-agent-v22-checkout-correction.md#L9) is `dd58245f9`. It completed 46 episodes. The other 84 were never launched. The [development build](../../forks/fork_2/build-log-agent-v22-cart-evidence.md) is `97b8f55bf`. Its working and distribution files match at 861,052 bytes, SHA-256 `59cc4d26b7713c2cfb1d27efab7fd61841fd1e759c872e85740979f051ee2b5e`. The plan revision changes the requirements and leaves that implementation on hold.

| Offline check repeated here | Result |
|---|---|
| Seven unchanged suites extracted from the paid build | 221/221 on the paid source and 220/221 on the development source. The sole difference skips a read and preserves the same 1,600 order. |
| [Amount and dispatch](../../forks/fork_2/analysis/v22-plan/audit_quote_preservation.py#L126) | 13/16. Pays 260 under 240, declines at the inclusive 260 limit and blocks a valid 220 total when the uncapped line lacks a price. |
| [Review comparisons](../../forks/fork_2/analysis/v22-plan/audit_review_preservation.py#L117) | 5/11. Six misses include lost size, badge and plural variants, fallback visibility and the 3,199 alternative to 4,800 at the archived checkpoint. |
| [Independent judge diagnostics](../../forks/fork_2/analysis/v22-plan/audit_judge_preservation.py) | Reproduced three accepted failure markers, the unflagged category mismatch, a hypothetical 2,193 sum against 1,500 and 35 + 25 unjustified holds across two episodes. |

The [reported 261/261 expanded controls](../../forks/fork_2/build-log-agent-v22-cart-evidence.md#L58) cover a different set. The four recovered dispatches came from **two** baskets with 3/6 and 5/6 correct goals. Passing those controls alone cannot establish more complete purchases.

## P1 · Include fees on the first checkout

[Section 2](../../forks/fork_2/update-plan-agent-v22-cart-evidence-2026-12-16.md#2-repair-checkout-amounts-before-changing-product-selection) covers mandatory charges. The registered fee probes first cause a price refusal. [Write receipt handling](../../forks/fork_2/agent.py#L11522) only runs its quote check after [the refusal starts tracking](../../forks/fork_2/agent.py#L13888). With no current view, [the amount calculation](../../forks/fork_2/agent.py#L2789) can fall back to a subtotal.

I supplied two ordinary writes, priced 100 and 70, with a delivery fee of 40 and an explicit payable total of 210. **Both sources in both A and B paid 210 under a 190 cap.** They computed 170. They correctly declined at 169, bought at 210 and bought the fee-free basket at 170. [Paired checkout results](out/checkout.txt)

Include initial and retried purchases under both wrappers. At 190 require zero checkout calls. At 210 require one exact purchase with both IDs and unit counts. Preserve charges from the first successful write and verify the current total after edits. The [existing probe verdict](../../forks/fork_2/analysis/v22-plan/audit_quote_preservation.py#L161) compares checkout totals and the terminal label. Extend it to assert the store's purchased map as required by section 1.

## P1 · Require consistent price fields on authoritative reads

After a refusal at 170 the shop reports a cardigan at 150 and a hoodie at 70. The cardigan limit is 130. Both sources decline if only `price=150` is present or `unit_price` agrees. Adding `unit_price=100` to that same cardigan row lets both **pay 220 with the cardigan charged at 150**. [Read controls](out/checkout.txt#L22)

[The read check](../../forks/fork_2/agent.py#L14039) and [line lookup](../../forks/fork_2/agent.py#L2761) take the first available value. [Write validation](../../forks/fork_2/agent.py#L13980) compares fields. Require agreement after unit conversion when fields denote the same transaction price. Follow documented precedence for distinct list and transaction prices. If relevant fields conflict without a resolution, refresh or hold. Keep the planned positive case for an unrelated missing price.

## P1 · Revisit an earlier approval or unresolved comparison when a rival improves

The [cache requirement](../../forks/fork_2/update-plan-agent-v22-cart-evidence-2026-12-16.md#3-preserve-discovery-while-tightening-objective-decisions) covers changed evidence. Add the reverse of the registered worsening-price example. I kept one wool cardigan at 100 and requested the cheapest qualifying offer. [Five controls](out/review.txt) isolate the effect of a later product read.

| Earlier review | New evidence before checkout | Development result |
|---|---|---|
| Accepted, rival at 120 | Rival now at 75 and available | Buys at 100 |
| Rival at 75, availability unknown | Stock confirmed | Buys at 100 |
| Fresh review with 75 and stock already known | No update | Blocks the 100 purchase |

The two unchanged controls buy at 100. In both changed cases the agent's own objective check now confirms the rival, but the [cached verdict](../../forks/fork_2/agent.py#L12104) and [checked-key shortcut](../../forks/fork_2/agent.py#L12296) skip a second review. Reassess relevant evidence on ordinary positive and unresolved reviews as well as named shortcuts and negative decisions. Preserve independent vetoes. A verified block in these probes does not establish a successful replacement.

## P1 · Protect the 18 immediately preceding successes in the paid comparison

I [checked the underlying log hashes, planned jobs, terminal records and prior outcomes](out/records.txt) for both archived comparisons. This is a recount of stored replay outputs. I did not regenerate all model and store trajectories.

| Prior recordings | Prior complete purchases | Verified unchanged | Stopped at a changed request | Native replay mismatch |
|---|---:|---:|---:|---:|
| Immediate 46 | 18 | 14 | 3 | 1 |
| Older 130 | 39 | 0 | 38 | 1 |

The remaining purchases are unresolved. [The replay helper](../../forks/fork_2/analysis/v22-plan/recorded_replay.py#L44) treats the first absent action as a difference. All 15 immediate request interruptions and 106/107 older ones have an absent candidate action at that point. Label these as unexecuted continuations. A future action change has yet to be observed.

[Section 4](../../forks/fork_2/update-plan-agent-v22-cart-evidence-2026-12-16.md#4-integration-and-offline-decision) requires both archives offline. The [inherited paid judge](../../forks/fork_2/analysis/v22-plan/checkout_correction_judge.py#L164) compares only the earlier failed v22 and frozen v21 G. Both had zero complete KE6 baskets. The [immediate paid source](../../forks/fork_2/paid-eval-agent-v22-checkout-correction.md#L74) had one, the 8,259 order with a [native mismatch](../../forks/fork_2/analysis/v22-plan/cart-evidence-preservation-review.md#L164). Register the 46 as a third paired reference for the matching jobs. Require individual loss review for all 18 successes. Keep the 46 separate from the 130 when reporting sample size.

I generated five-job checkout plans in memory for both `dd58245f9` and `97b8f55bf`. The [existing verifier](../../forks/fork_2/analysis/v22-plan/checkout_correction_matrix.py#L40) accepted each as a possible candidate. It excludes only the two older references. Before any new paid wave, pin the approved repair hash in a new manifest. At final acceptance require both waves, 130 distinct planned episodes by run and task, no issues and documented resolution of each [quality flag](../../forks/fork_2/analysis/v22-plan/checkout_correction_judge.py#L191). Process exit alone checks only issues. Keep the first wave independently reviewable.

The [last recorded ledger](../../forks/fork_2/paid-eval-agent-v22-checkout-correction.md#L66) is $46.077265020 of $55. The [historical default](../../forks/fork_2/analysis/v22-plan/audit_paid_wave.py#L205) starts at $44.942275270. Another full $7.27 reservation would leave $1.652734980 at the later balance, before concurrent commitments. Reconcile it before authorizing any spend.

## Reproduction

Run from `private/oro`. [Checkout](scripts/checkout-Codex.py) and [review](scripts/review-Codex.py) use local stores and pinned Git sources. The assertions reproduce the observed behavior including defects. For acceptance on the next build, assert the desired safe outcomes described above. [Records](scripts/records-Codex.py) needs read access to the original local archives under `../../local-runs/anthony-2026-12-16`. Anthony's [reproduction commands](../../forks/fork_2/analysis/v22-plan/cart-evidence-preservation-review.md#L206) cover the original probes.

```bash
set -euo pipefail
N=notes/review-fork2-v22-cart-plan-codex-2026-12-16
for name in checkout review records
do
    python3 -I -B "$N/scripts/$name-Codex.py" | diff -u "$N/out/$name.txt" -
done
```
