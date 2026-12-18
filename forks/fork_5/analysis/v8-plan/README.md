# Evidence for the fork_5 v7 review · 18 December 2026

[Decision and rollback](../../update-plan-agent-v8-Codex-2026-12-18.md) · [Hypotheses and rejection rules](protocol.md) · [Summary](summary.json) · [Changed functions](comparison.json)

All experiments are offline. Run from the private ORO checkout with v7 still working and frozen.

```sh
python3 -IB forks/fork_5/analysis/v7/verify.py --full
python3 -IB forks/fork_5/analysis/v8-plan/verify8.py
python3 -IB forks/fork_5/analysis/v8-plan/coverage8.py
python3 -IB forks/fork_5/analysis/v8-plan/verify8.py --full
```

The regular verification pins the build and freeze, reconstructs the dependency inventory, checks each decision against the independent shop, reproduces the summary and case tables, verifies 2,157 shared v7 records, reruns the price, refusal, receipt, question and page controls and checks the 540 v5 action histories. The coverage command traces the previously missed partial cases and exercises the earlier notice. Full verification additionally regenerates all arms, stores, coverage comparisons, preservation and the static comparison. It can take several minutes. Use assertions. The static comparison needs access to the v7 peer inventory or the corresponding local fingerprint cache. It never writes an agent or calls a provider.

## Reading the evidence

- [observe8.py](observe8.py) verifies the original bytes and frozen artifacts. [dependencies.json](dependencies.json) maps callers, callees, source ranges, state reads, writes and container mutations in v7. Its static links can include several possible methods with the same name.
- [trial8.py](trial8.py) applies unique transformations to strings. Arm names concatenate independent switches in experiment order. The selected string is `SAPMETQCBN`. Its digest and those of the controls are in [summary.json](summary.json). The selected string is a feasibility experiment. A build must implement the behavior independently of these switches and meet the release checks.
- [panel.csv.xz](panel.csv.xz) contains 49,092 individual decisions across 48 driver and arm combinations. [panel8.py](panel8.py) uses a fresh shop, a fixed brief, real reads, the pending edit path, gate and final dispatch. [base8.py](base8.py) imports the shared historical drivers. Independent code supplies the original cart proposal. The shopper's hidden information is available only through the shop response. For the typed brief, the driver repeats only already visible literal terms. Approval and neutral hearing responses are scripted against the active request. No transcript continues through a changed request.
- [effects.csv](effects.csv) gives 8,091 paired rows. Join on `driver`, `task` and `proposal`. Each row has original and resulting identifiers, budget, outcome, gain and loss flags, action digest change and signed resource differences. The E, T and ET columns apply to the sparse full-menu control only. [residual.csv](residual.csv) shows the two independent tests on every one of the original 50 residuals. [coverage.csv](coverage.csv) records the first failed condition for each of the 143 later-notice failures. [coverage.json](coverage.json) and [earlier.csv.xz](earlier.csv.xz) measure the intervention against the same proposals.
- [stores8.py](stores8.py) runs `agent_main` with 57 independently scripted GBP notebook stores and 31 arms. [stores.csv](stores.csv) contains all 1,767 outcomes. [stores.json.xz](stores.json.xz) preserves the action and response sequence, model request hashes, contacts, receipts, offered choices and resulting cart. The two independent opening requests follow the earlier harness's normalized ordering. `open` means the terminal action was attempted once without conclusive confirmation. A raw `pay` in an adversarial control can be a failure.
- [limits8.py](limits8.py) adds 13 other receipt forms across nine arms, plus 14 question-selection states on three arms. See [limits.json.xz](limits.json.xz). [boundaries8.py](boundaries8.py) tests nine explicit-read variants, six refusal shapes, four earlier conversation histories and nine continuation states on relevant arms. See [boundaries.json](boundaries.json). [notice8.py](notice8.py) compares 17 resource and authority checks and five more entrypoint stores across five arms in [notice.json](notice.json).
- [preserve8.py](preserve8.py) reuses the original archive tests with the in-memory bytes. [preserved.json](preserved.json) records the original expectations and their reproduced digests. [compare8.py](compare8.py) uses the pinned [v7 peer inventory](../v7/audit.json), with normalized functions and paragraphs measured relative to the original fork. It cannot certify the eventual build against future peers.
- [verify8.py](verify8.py) recomputes classifications and aggregates and checks the unfavorable controls too. All experimental effects refer to local simulated behavior. The [historical exposure](../v7-plan/exposure.csv) and [historical totals](../v7-plan/exposure.json) are observations from v5. They do not measure v7 or v8 performance.

## Trial and driver keys

| Switch | Intervention |
|---|---|
| S, A, B, P | Explicit status check, incremental line check, incomplete positive receipt check and unambiguous unit-price check. |
| M, E, T | Recognize duplicate exact duties, explicit empty details and eligible equal-price alternatives. |
| Q | Prefer one unresolved shopper question inside an existing interview. |
| C, CN | Signal a remaining page after current alternatives qualify, or before rejecting an empty or unaffordable observed menu. N changes the position of C. |
| R, U | Overbroad refusal status handling and removal of the grouped status safeguard. |
| X, Y, Z, F | Ignore every brief duty, treat any missing detail as evidence, select the first tied id, or override the original first question unconditionally. |
| D | Suppress the advice silently while an explicit continuation remains. |
| `SAPMETQ`, `SAPMETQC`, `SAPMETQCB` | Wider suggestions without coverage, a late notice before supplemental receipt checks, and a late notice with those checks. |

| Driver | Observable inputs and buyer behavior |
|---|---|
| `follow` | Read the entire paged menu and detail batches. Ask the named property directly when required. Reconsider using the first offered choice. |
| `typed` | Repeat the explicit requirements in the brief, retaining the direct question. |
| `interview` and `aligned` | Start with the typed brief. Exercise one real question choice with packaging first or the requested key first. The rest of the discretionary interview is outside this test. |
| `ignore` and `limited` | Repeat the disputed edit after a suggestion or inspect only the proposed products. Both use the 539 conflicts. |
| `last` | Take the last offered candidate on each conflict. The paired comparison is against the v7 `follow` conflicts. |
| `prefix` and `resume` | Use the typed brief, first page and proposed products. On a page notice, either repeat the original choice without additional evidence or complete the remaining reads and reconsider. Without a notice these policies behave identically. |

The full schedules each contain 1,079 initial proposals including 180 appropriate refusals. Each smaller conflict-only schedule contains 539 proposals including 90 appropriate refusals. The 48 configurations reuse 540 underlying tasks. The shopping driver itself incurs no model charge. `calls` and `paid` cover scripted model calls and simulated microdollars. `reads` counts cart snapshots only. All environment reads and edits count toward `steps`. `notices` and `hints` count page notices and product suggestions separately. A blank first-change field means the model request sequences or actions matched. Otherwise its one-based index records the first divergence. The decision panel uses hashes of the live requests and the action and observation history. The store ledger also keeps the raw actions.
