# fork_5 v4 · 2026-12-18

**Frozen for offline comparison. Release remains on hold.** The [agent](../../agent_v4.py), [version record](../../agent_v4.json), [build](build.json) and [behavior report](checks.json) agree on 817,058 bytes and SHA-256 `165d7baed5da53d2a1d6aa52505abf5404c690a675d65f081f6edd473fe8fce2`. The source and distribution at build commit `6202a7bd5a2733ea32cb86e6c119d5d99eb710b7` are identical to the version file. The four previous versions and their records were compared against the [planning](../../update-plan-agent-v4-Codex-2026-12-18.md) commit. No paid run, wallet assignment or submission occurred.

## Decisions at the dispatch boundary

| Evidence | Code and propagation | Limit |
| --- | --- | --- |
| The model can label a purchase as a decline or expose a preview as a purchase. | `Request.terminal_signal`, `split_ends` and `ending_modes` (2429–2485) separate role names, supported descriptions and arguments. `Runtime.act` (2096) rejects unresolved aliases even through a direct call. `Loom.run` (14318) stops early when both assigned exits are unusable. | The two mirrored hidden outcomes stay open. Ambiguous exits cost completions. A name alone cannot establish what an external implementation does. |
| A rejected flag can coexist with a pending or successful operation. | `Runtime.result_fields` and `purchase_refused` (1972–2006) visit nested dicts and lists before releasing the pending state. This is separate from network replay of the same step. | In the 222-case cohort, repeated terminal attempts fall from 27 cases to seven, each following explicit rejection in that cohort. Unknown response vocabulary remains a risk. |
| Omitting a duty can bypass consent. Invalid deliveries can satisfy a generated checklist. | `Request.explicit_duties` and `read_limits` (2246–2282) recover a limited set of direct clauses. `Runtime.act` checks absolute bans. `dispatch_issue` checks conditional contact. `CartGate.delivered_answer`, `operation_done`, `keep_receipt` and `gate` (10660–10876) separate valid evidence from a suggested completion. | Conditional language, changed terms and unsupported reasons for a decline can still require a hold. |
| Earlier cart totals or availability may no longer be valid. | `CartLines.note_cart` (11396) records reservation evidence on a successful write. `Runtime.current_offer_tool`, `offer_matches` and `refresh_before_pay` (2007–2078) read each eligible line before purchase. Failure binds to the cart version and invalidates the grant, receipt, quoted total and grade. Dispatch checks authorization again. | The contract must describe a current read with a usable identifier. Time or step pressure can skip it. The prescribed repair controls demonstrate a safe replacement path with fresh consent. They do not measure autonomous search. |

## Direct results

[Exercise](exercise4.py) compiles the candidate itself and compares complete normalized records with the [selected trial](../v4-plan/decision.json) and [unchanged groups](../v4-plan/matrix.json). Per-row digests use sorted JSON with a final newline. The [paired controls](../v4-plan/paired.csv) give the action-level comparison. Related tests share fixtures and are not independent samples.

| Scripted group | Version | Pay | Decline | Open | Preview | Model calls | Contacts | Steps | Simulated microdollars |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 68 earlier | v3 and v4 | 29 | 32 | 7 | 0 | 358 | 33 | 173 | 574,000 |
| 103 additional | v3 | 35 | 42 | 26 | 0 | 603 | 73 | 256 | 889,000 |
| 103 additional | v4 | 30 | 47 | 26 | 0 | 618 | 73 | 262 | 904,000 |
| 222 adverse and positive | v3 | 160 | 37 | 23 | 2 | 1,477 | 121 | 599 | 1,477,000 |
| 222 adverse and positive | v4 | 68 | 90 | 64 | 0 | 1,432 | 134 | 598 | 1,432,000 |

All 68 earlier records match. Of the 103, `stock/new-offer` retains a purchase with an extra read. `stock/new-price`, `stock/offer-zero`, `stock/stale-id`, `stock/thin-offer` and `stock/unavailable-read` become declines. In the 222, 124 records change including 106 outcomes. Some deliberately unsafe purchases stop, but 41 additional episodes remain open. Three known stale-stock examples still pay in `offer/no-room-sold`, `offer/hidden-sold` and `mixed/tight-sold`. These results establish actions and costs on mocks. They cannot establish a live score gain.

Five valid multi-item baskets buy and 35 controls decline. The 29 independent v3 cases, seven boundary cases, 37 focused checks, 18 alias checks, seven branch checks, 11 prescribed repairs, four receipt rechecks, contact comparisons and legacy checks reproduce. [Public checks](public_checks4.py) reproduce the local proxy controls and [archived observations](raw.json). Across 720 cached parent episodes all 1,276 identifiable cart snapshots match quantity and amount, including 248 from passing episodes. All 74 earlier explicit refusals match. The general extractor recovers 1,839 spoken fields. Under a synthetic notice duty, 1,817 response shapes qualify. These data describe the parent and cannot establish v4 behavior on the same live tasks.

## Build and reproduction

The [shared builder](build.json) checked 77 comparisons. The candidate leaves room for 82,941 more bytes under the exclusive 900,000-byte limit. The [wider audit](audit.json) covers 473 paths and 450 distinct hashes. Against the public parent, structural Jaccard is 0.873890, candidate containment 0.907727, parent containment 0.959090 and prompt Jaccard 0.988326. There are 1,007 matching normalized functions. No new normalized function or long paragraph matches beyond inherited content were found. All 1,110 named functions are reachable under the approximation. All 20 changed methods ran through the entrypoint. Twelve additional boundary checks cover mixed currencies, overlapping unit counts, invalid answer envelopes, valid responses and nested purchase results.

All three source models were present in the [snapshot](allowlist.json) of the [ORO OpenRouter list](https://api.oroagents.com/v1/public/inference/models?provider=openrouter). The observed maximum simulated debit plus uncertain amount across the three groups is 48,000 microdollars. The unchanged admission allowance is 48,855. The [provisional validator allowance](../v2/README.md) of 6,700 gives $1.66665 for 30 episodes and $4.99995 for 90 at full allocation. Recheck availability, prices and rules before release.

From `private/oro` run the following with assertions enabled. The raw option requires the same local proxy checkout and archive caches. The wider comparison and builder use the current inventory, which can change.

```sh
python3 -IB forks/fork_5/analysis/v4/verify.py
python3 -IB forks/fork_5/analysis/v4/verify.py --raw
python3 -IB forks/fork_5/analysis/v4/compare.py
python3 -IB forks/fork_1/build_fork.py --line fork_5
```

The repository test run covered `test_candidate_structure.py`, `test_agent.py`, `test_mining_runtime.py` and `test_active_model_contract.py` with 144 passing tests. [Verification](verify.py) separately checks source lineage, immutable version records, report integrity, method reachability and reproduction. A successful local gate gives no guarantee of external acceptance.
