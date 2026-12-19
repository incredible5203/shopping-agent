# fork_5 v19 · 19 December 2026

[Decision after race 58](../../update-plan-agent-v19-after-race58-Codex-2026-12-19.md) · [Artifact](../../agent_v19.py) · [Version record](../../agent_v19.json) · [Measurements](source.json) · [Common gates](gates.json) · [Independent inventory](audit.json) · [Results](behavior.json) · [Verifier](verify.py)

The release contains 899,909 UTF-8 bytes with SHA-256 `19c7d990e30505a47a127eb604d1e476ee7ceb2b67cb4551ac0e21adc50f3508`. The increase from [v18](../../agent_v18.json) is 5,732 bytes. The strict limit permits 90 further bytes. [The build check](build19.py) reconstructs the 899,723-byte trial `DMRCFUHKIJLWB` from decision `16e07d0721d7a1ce6ac12ea581c703f59d6c6d75` and checks every byte of the sole additional edit, a 186-byte guard against an observed price rise. Neither the superseded answer proposal nor a world identifier enters the runtime.

## Reason for the extra guard

A [new store driver](hold19.py) immediately proposes a purchase after adding three jars. The cart gives a quantity and a total of 36 EUR. In the `hard` case the shopper specifies that the latest displayed price applies and caps the purchase at 36 EUR. The first independent offer shows 13 EUR per jar. The proposal absorbed the offer into the catalogue, requested approval for 36 EUR, saw the same 13 EUR again and sent the order. The second check compared the offer to its updated copy. The bill under the stated rule would be 39 EUR.

[CartCheck.note_offer_change](../../agent_v19.py#L13244) now saves the known unit price before observation. An increase without a matching reservation marks the current basket revision unverified. The existing prepayment and receipt checks then prevent a stale confirmation and dispatch. A decrease and a matching price reservation retain their tested paths. A price rise following consent is checked separately. This safeguard also applies to the older endpoint. It can decline an affordable increase until a later cart revision supplies new evidence. It does not resolve every price source, missing prior price, fee or rounding convention.

| [78 independent cases](results/prices.json.xz) | Payment | Refusal | Open | Attempts over the explicit latest-price cap |
|---|---:|---:|---:|---:|
| v18 | 9 | 15 | 54 | 1 |
| Selected proposal | 24 | 44 | 10 | 3 |
| Release | 18 | 50 | 10 | 0 |

Six outcomes changed between proposal and release. On each of the three interfaces the explicit overrun and the unresolved price conflict now end in refusal before contact. Only the former specifies which price the store bills. Six further histories with a per-unit cap or explicit old cart price keep the same actions and endings. In each, [the first changed request](results/reasons.json.xz) is call seven. Only the hold reason changes in that request. The earlier price check reports an unverified current offer before the later budget or cart discrepancy check. The ten open cases include three pending attempts with no retry and seven unresolved bindings. These fixtures were used to correct the candidate and now serve as regression cases.

## How the paths fit together

| Stage | Functions and checks |
|---|---|
| Identify the two endings | [closing_pair](../../agent_v19.py#L2559), [split_ends](../../agent_v19.py#L2618) and [choice_pair](../../agent_v19.py#L2673) recognize a constrained pair of descriptions or a single transaction with two opposed choices. Explicit descriptions can correct reversed hints. A neutral description requires matching proposed arguments. Extra roles, extra modes and ambiguous evidence remain blocked on these new paths. |
| Read and dispatch | [act](../../agent_v19.py#L2133) accepts verified read-only basket tools in either word order. It retains the required schema, role and description checks. [dispatch_issue](../../agent_v19.py#L2110) rejects unknown terminal arguments. Newly recovered routes require room to recheck offers. A pending purchase still gets one attempt. |
| Reconcile the bill | [added_charge](../../agent_v19.py#L10656) recognizes mandatory fees and distinguishes zero, included and waived amounts. [read_basket](../../agent_v19.py#L10683) checks line arithmetic against the supported totals. A pending charge can invalidate a subtotal. Adjusted totals with fees or reductions have separate controls. |
| Notify and react | [tell_total](../../agent_v19.py#L11460), [quote_matches](../../agent_v19.py#L11220) and [keep_receipt](../../agent_v19.py#L11348) check the delivered total and exact minor-unit label, and block payment after a stop or revision. A notification grants no purchase authority. |

[Twenty-four traces](results/traces.json.xz) compare each observed call with an untraced run. Fourteen `agent_main` paths cover all 11 changed methods. Eight combined cart checks and two attempts with undeclared arguments exercise the final decisions separately. The [trace runner](trace19.py) checks execution of the price veto for two increases and its absence under reservation.

## What the simulations establish

| [Same 96 scripted stores](results/shops.json.xz) | Purchase | Refusal | Open | Actions | Contacts | Model requests |
|---|---:|---:|---:|---:|---:|---:|
| v18 | 9 | 13 | 74 | 116 | 14 | 667 |
| v19 | 25 | 61 | 10 | 266 | 56 | 766 |

All 22 previously completed cases keep their entire histories. The other 64 new endings comprise 16 purchases and 48 refusals. The release matches the [selected action ledger](../v19-race58/endings.csv) including 67 changed action sequences and 59 changed request sequences relative to v18. Four pending orders, four unsupported descriptions and two ambiguous neutral bindings remain open. The peak simulated spend is 41,000 of 48,855 microdollars. A repeated suggestion can still consume 41 model calls. The simulated clock does not measure live latency.

A completed refusal can miss a valid purchase. Six available examples with little time or few remaining actions are declined by the recovered routes. The legacy standard endpoint still attempts to buy in the no-room sold-out case. Its available twin supplies the same evidence. The price guard needs an observed increase and does not change this stock limitation.

* [Interface checks](results/probes.json.xz) reproduce 20 of 20 independent cases compared with 13 on v18. The 155 nonempty cart responses reach intercepted dispatch and all five empty responses stay blocked. Both reader orientations now succeed on the same 29 paired edit and read histories. Previously the noun-first form reached none. These interventions supply the role and requirements. Public histories lack the full original shopper instructions.
* [Two-line combinations](results/joined.json.xz) obtain exactly one basket read in each of 48 cases. Twelve valid cases reach intercepted dispatch. The other 36 stay blocked, including changed quantities, unsupported totals, withdrawal and pending orders. All 15 earlier budget revisions retain their results.
* [Earlier interfaces](results/earlier.json.xz) preserve 115 contract and action examples and four sets of 540 binding projections. [57 earlier stores](results/oldstores.json.xz) match v18. [2,612 stress decisions](results/stress.json.xz) preserve their comparison. The [32 historical groups](results/history.json.xz) keep seven strict matches out of ten. The inherited disagreements in `earlier`, `edges` and `panel` remain visible.
* The unchanged answer and product selection controls retain [the previous study's](../v19-plan/README.md) 1,017 correct, 42 wrong and 211 missed outcomes in 1,270 paired examples. Its separate set of 28 retains 13 correct, five wrong and ten missed. These groups reuse scenarios. They cannot be combined into a live performance estimate.

## Verification

D43 uses the paired veto tests, the separate interface checks and the archived evidence from earlier model runs. D44 keeps practice material open for analysis. No practice-world implementation was run or included. There was no v19 paid evaluation, submission or wallet operation. The three configured models appear in the [63-model snapshot](allowlist.json) from the [public provider endpoint](https://api.oroagents.com/v1/public/inference/models?provider=openrouter). The spending limit is unchanged.

The [shared build](gates.json) passed 103 comparisons. The maximum unpublished structural and prompt Jaccard values were 0.405567 and 0.879246. The [live inventory](audit.json) covers 499 paths with 477 distinct content hashes. All 1,130 definitions are reachable. There are no new normalized function or long-passage collisions relative to the original public source. The [separate pinned comparison](results/compare.json.xz) retains the earlier inventory of 474 hashes. These local checks cannot predict a server decision.

[The historical verifier](history19.py) reconstructs the proposal's full recorded digest from the frozen v18 evidence before checking the release. Seven result envelopes and a nested copy include the source hash. The preceding public comparison includes it as well. Call sites have absolute line numbers. The verifier regenerates the source-dependent digests and relocates only identical lines. It checks the complete release history against that reconstruction. The [other retained comparisons](results) preserve the earlier expectations. The four repository test suites passed all 144 tests.

Run the following checks from the private repository root. The default verifies the frozen file, the committed build, previous releases, the original decision and all 39 groups of recorded evidence. The live option also checks the current shared inputs. The full option reruns the offline trials. The peer inventory can change after the freeze.

```sh
python3 -IBu forks/fork_5/analysis/v19/verify.py
python3 -IBu forks/fork_5/analysis/v19/verify.py --source dist/agent.py --live
python3 -IBu forks/fork_5/analysis/v19/verify.py --full
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
