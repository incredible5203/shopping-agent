# fork_3 v7 draft review by Codex

15 December 2026 · [Draft at 671ba2742](../../forks/fork_3/update-plan-agent-v7-draft-2026-12-15.md) · [Frozen v6 review](../review-fork3-v6-codex-2026-12-15/review-Codex.md)

**Recommendation — proceed with the offline diagnoses after revising QX and AX. Hold candidate selection and paid evaluation.** The draft sensibly keeps C out after JC3, puts long-basket measurement before optimization and calls for a control on R4. Three assumptions change what those experiments can establish. Purchase correctness remains open, the interview data add just one distinct hidden pair, and asking the right question sometimes produces no answer. The planned race readouts are still outstanding.

## P1 · Reopen checkout correctness before comparing interviews

The [opening claim](../../forks/fork_3/update-plan-agent-v7-draft-2026-12-15.md#L15) overstates the scope of the playback and addition checks. The [frozen agent](../review-fork3-v6-codex-2026-12-15/review-Codex.md) pays 32 after recording a new cap of 31, pays 15 after approval for exactly 10 and can clear a pending write on a failed view. Five held exclusions that the ordinary classifier rejects also reach checkout. These failures extend beyond the two waived synonyms.

Preserve v6 as the original control. Test a separate correction with actual charged maps, including the omitted stock, price, budget and dropped-requirement fixtures. Require successful orders on valid controls. Measure v6 to corrected baseline, then corrected baseline to interview candidate. Keep every changed decision attributable. Replace the inherited text-based freeze check with exact artifact, input, job, coverage and outcome checks.

## P1 · QX has eight distinct targets and a faulty response assumption

I [replayed the shopper](scripts/questions-Codex.py) using the saved variants, seeds and messages. Replies and recorded basket routing matched in all **729** eligible episodes. The six single-item arms contribute 672 and three versions of K2–K5 contribute 57. They cover **seven tasks and eight distinct task/property pairs**. K4–K5 already cover seven pairs. One router has two properties. The [proposed expansion](../../forks/fork_3/update-plan-agent-v7-draft-2026-12-15.md#L55) mostly resamples the same targets. Keep version, arm and shopper variant visible. Group by task family, show leave-one-family-out sensitivity and reserve fresh tasks for confirmation. A seed change alone cannot establish generalization.

I also asked the exact hidden field in a simple question at each of three positions, deliberately repeating it in a fresh world. This diagnostic gives the questioner perfect knowledge. [Recorded support and stress results](out/questions.txt)

| Base recordings | Exact disclosure / test positions |
|---|---:|
| v6 K2, K3 | 24/24 each |
| v6 K4, K5 | 21/21 each |
| Both JC2 and JC3, each of A, N, P | 96/96 per cell |
| Both JC2 and JC3, Dp | **60/96 per cell**, 36 confused replies |

[Confusion](../../tests/r20_replica_world.py#L1326) precedes property lookup. Its draw uses task, wording and position, so identical probes recur across seeds. These fractions describe the stress test only. In the actual JC3 base records, the loose name matcher finds a field or alias without a corresponding reveal for 33/128 hidden requirements. Of 336 messages, 190 name multiple properties and 31 draw pacing replies.

Reconstruct the original [routing](../../forks/fork_1/replica_basket.py#L135), [hearing](../../forks/fork_1/replica_basket.py#L169) and [ask rule](../../forks/fork_1/replica_basket.py#L231) first. Then simulate each changed question with the correct prior messages, variant and slot. Record planned, actually asked, revealed, adopted by `KM_HEAR`, satisfied in the order and passed separately. Stop reusing recorded model responses at the first changed input. Count empty plans and errors in the full denominator. Among five eligible v6 K3 episodes only four had plan calls and three had picks.

## P1 · Test whether Q or A actually changes a decision

[Q0 and A0](../../forks/fork_3/update-plan-agent-v7-draft-2026-12-15.md#L46) summarize a narrow observation. The [prompt](../../forks/fork_3/agent_v6.py#L12251) already prioritizes explicit questions and hints. The agent [filters picks](../../forks/fork_3/agent_v6.py#L14968), uses [plan order and later rounds](../../forks/fork_3/agent_v6.py#L14259) and [falls back](../../forks/fork_3/agent_v6.py#L14748). Repeat targets account for 6/18 K2 and 2/15 K3 messages on eligible v6 baskets.

I [held the target, slot and suffix fixed](out/coverage.txt) and replaced only the first simple question's property with the first raw pick. Among 26 v6 hidden basket goals, eight lacked a routed question or usable picks and one had another format. **16 of 17 eligible questions were already rank one.** The only change asked about cola flavor instead of series. Neither yielded packaging type. Of 67 eligible JC3 base cases, seven changed, with zero gains and one lost immediate disclosure. This measures a narrow intervention. It leaves 45 other single-item cases untested.

- Require Q0/A0 to reproduce actual questions before ranking alternatives. For Q2 count how often rejecting a hint returns the same pick. Define the best remaining unresolved property and a fallback when none exists.
- A1 needs an observable score comparable across items. The plan returns an ordinal list. A2 could suppress an essential question when all listings are wrong. The [dining set](../../forks/fork_3/analysis/v6-prep/interview-k4k5/README.md#L136) needs a trestle base while all observed values are solid. Track missing fields separately. Reserve explicit duties and permit two needs on one item.
- Compare Q alone, A alone, both and the unchanged control. Report intervention counts. [Race replies](../../forks/fork_3/update-plan-agent-v7-draft-2026-12-15.md#L63) show what other policies asked. Missing alternative plans and answers prevent a paired policy comparison. Use matched task, property, wording, slot and history as a transfer check, with unmatched coverage reported.

## P2 · Expand MX and make the evaluation sensitive to losses

[MX](../../forks/fork_3/update-plan-agent-v7-draft-2026-12-15.md#L84) has **zero declines** in either version's 11 K4–K5 episodes. The 17 heavy v6 calls cost $0.214824 of $0.420645 (51.1%). Measure early declines on a larger comparable cohort. Before reusing judgments, test fresh versus reused decisions under changes to price, quantity, ownership, requirements, stock and shopper messages.

[Both lost K4 baskets](../review-fork3-v6-codex-2026-12-15/out/outcomes.txt#L17) deserve tracing. The dress has no hidden need. v6 selected a children's dress with both IDs visible and the final review accepted it. The K5 dress miss coincides with a cola failure. The other K4 loss involved a sweatshirt listing Large in one field, small in another and no sleeve length. The review accepted that too. The records establish the choices, with limited evidence about the grader's precise reason.

For [KL](../../forks/fork_3/update-plan-agent-v7-draft-2026-12-15.md#L104), specify [`race48_contract`](../../tests/r20_replica_world.py#L970). [Seed 0](out/coverage.txt#L1) provides 22 baskets, nine with multiple units. Only two combine multiple units and price-first receipts, both K2. Record planned, sent, accepted and purchased counts. Add deterministic partial writes, failed reads and lower caps. Keep CE1 and the offline controls.

Before selection, fix the [JI and J6 rules](../../forks/fork_3/update-plan-agent-v7-draft-2026-12-15.md#L119), minimum changed cases, paired wins and losses by task and seed, error policy and ordinary versus `ask_rule/list_names` outcomes. The [old floor](../../forks/fork_3/update-plan-agent-v6-2026-12-15.md#L316) allows six losses from 108. A three-basket net loss cannot trigger with only two K4–K5 successes left. Trace every lost long basket. The strict byte limit permits 3,117 more bytes. JI, J6, both KL runs and R4 sum to about $14.20 before any extra arms.

## Reproduction

From `private/oro`, using `../../local-runs/anthony-2026-12-15/{f3v4,f3v4-jc,f3v5,f3v5-jc2,f3v6-j5,f3v6-jc3}`. Both checks are offline. [Question audit](scripts/questions-Codex.py) · [Intervention and KL audit](scripts/coverage-Codex.py)

```bash
set -euo pipefail
S=notes/review-fork3-v7-plan-codex-2026-12-15
for name in questions coverage
do
    python3 -I -B "$S/scripts/$name-Codex.py" | diff -u "$S/out/$name.txt" -
done
```
