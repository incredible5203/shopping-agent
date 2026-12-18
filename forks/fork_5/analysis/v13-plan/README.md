# fork_5 · Frozen v12 investigation · 18 December 2026

[Decision and order of work](../../update-plan-agent-v13-Codex-2026-12-18.md) · [Questions and rejection rules](protocol.md) · [Paired histories](effects.csv) · [Totals and variant hashes](summary.json)

The study pins build `f93c9d528317a0f95f532a5eca620677fe00c9f6` and freeze `4f00ca33ec554310d3c852b5851583659183705d`. [core13.py](core13.py) checks the source, distribution, frozen artifact, manifest and reference evidence against Git. SHA-256 is `c6fb1f4a1736df9ee4b3a1426c406647f1aa4fbc087bdd6b945bf1de2fc57901` for all three 861,743-byte Python files. The [dependency map](dependencies.json.xz) covers 1,126 functions and 518 state names. It includes incoming calls with line numbers, outgoing calls and reads, writes and mutations. Static name matching can overcount dispatch targets and miss indirect calls. The [return traces](traces.json.xz) identify executed branches, source lines, evidence, billing and external actions for 30 cases on each of two programs.

## How to read the data

Compressed files hold UTF-8 JSON in XZ format. The [variant generator](variants13.py) changes the pinned source only in memory. Each test loads a new program or creates isolated store and episode state. A simulated transport answers the current request. The two initial concurrent requests use the established normalized order. No recorded model response is supplied after a changed request. The 43 programs include the frozen control. Programs have different targeted panels. Only like-for-like rows should be compared.

| Driver and output | What it tests |
|---|---|
| [study13.py](study13.py) · [pilot](pilot.json.xz) | Independent switches, broad alternatives and interactions. [probes13.py](probes13.py) supplies 97 approval, 30 material and 23 edit histories, including injected later information, plus the old property, extra-field and guidance checks. |
| [checks13.py](checks13.py) · [second comparison](checks.json.xz) | 40 new unit, wording and field cases. These expose different currencies, contradictory secondary attributes, service requests and material vocabulary limits. |
| [decision13.py](decision13.py) · [last comparison](crossed.json.xz) | Eleven unit combinations and eight catalog variations. Includes mixed casing, different units for the budget and for current offers, conflicting keys and partial descriptions. The control and the last two programs also run the earlier cases. |
| [legacy13.py](legacy13.py) · [losses](legacy.json) | Reproduces an unlabelled currency in an earlier full order and the collision of an invented lowercase requirement with an observed mixed-case field. Both losses remain visible on rejected variants. |
| [spacing13.py](spacing13.py) · [spacing controls](spacing.json.xz) | 33 additional proposals each on v12, the untrimmed combination and the selected program. Exercises lower and mixed-case suffixes, whitespace, optional punctuation, the permission phrase and known units. |
| [residual13.py](residual13.py) · [historical predicates and populations](residual.json) | Rechecks the three previously recorded predicates that differ from v12 and separates earlier paid and stress evidence by source. |
| [regress13.py](regress13.py) · [regression](regression.json.xz) | Full matched runs of the ten earlier comparators, 12 decision schedules, eight entrypoint groups, direct contacts, revision checks, boundary cases, 34 v12 probes and the continuation after the strict early comparison. Also exercises the broad later-information guard in two affected schedules. |
| [projection13.py](projection13.py) · [137 questions](projection.json) | Uses only shop actions up to each historical proposal. Reconstructs two duty labels and captures the outgoing question before sending. Matches the v12 fixed-state results and records alternatives. It tests a predicate on a partial state. |
| [anatomy13.py](anatomy13.py) · [inventory](inventory.json) | Records the executed returns and checks the selected in-memory change against the v12 audit inventory. The live builder and peer set must be checked again for a physical build. |

The initial full replay covered 42 programs. A further pass added the whitespace control and reran all affected comparisons, including the complete selected program on the old schedules, projections, contact tests, instrumented returns and peer checks. The primary ledger retained the same SHA-256 `7d74a22009e1ca3e5adc38379095f9c31b5c6045f3793f8df2e9ba284e825bc3`. Evidence digests that include the source hash changed. The 33 spacing controls remain in a separate table in the summary. They distinguish the two candidates where the primary ledger agrees.

The primary ledger contains 3,559 pairs. Its 564 original and 209 new entrypoint runs include repeated setups, some using deliberately injected state. The remaining 2,786 are downstream scripted decisions. Additional controls and fixed projections stay outside the sum. In the ledger, the first request and first action use one-based indices. Zero means the sequences agree. Property outcomes grade the specified field evidence. Other entrypoint rows record what the store did. A payment alone does not establish compliance. The basic field grader does not assess price minimality, packaging or every hidden preference. Inspect the cart, source words, actual question, latest read and terminal attempt in the raw rows.

## Intervention key

| Switch | Controlled interpretation |
|---|---|
| U, H, Z | Require agreement with an explicit currency code or sign. H preserves the prior behavior when the cart and budget provide no unit. Multiple distinct codes still fail. Z trims trailing whitespace before the local currency scan. |
| C, K, V | C compares the observed textual unit in a live read after ASCII case and space normalization. K includes only common minor-unit spellings alongside three-letter budgets. V reconciles a nonempty stated budget unit whenever the order supplies a unit. It retains the existing fallback with no observed currency. |
| A, D | A accepts only full total-and-approval questions with a constrained purpose and reply. D adds the ordinary spellings of totaling and totalling. Neither changes the shopper reply or receipt rules. |
| F, G | F relies on a matching amount even with unrelated content. G extends guidance to generic duties. Their apparent gains include unsafe or ambiguous cases. |
| W, P, L, J | W interprets any qualifying missing short phrase as a product condition. P restricts the noun. L also bounds the material. J keeps missing evidence local to a listing, allowing a later observed key to retain its exact spelling. |
| N, M | N tests the explicit negative form against one directly observed, single-word alternative. M also holds conflicting sibling evidence. Neither infers absence from a missing key. |
| R, B | R permits an edit suggestion despite a stale value when a supported positive clause states the contrary. B covers the reported affirmative value that the final clause explicitly prohibits. B requires N and M in the selected program. All other obligations still have to match. |
| S, X, T | S relaxes reported packaging and preferences as well. X discards the original model requirements in advice. T checks later information even in the absence of initial requirements. These are comparison programs only. |

The selected program is `UHZVCADLJNMRB`. Its predecessor `UHVCADLJNMRB` missed eleven wrong-unit payments in the separate spacing controls. Letters describe experiment switches and never enter the miner. `UCADLNRB`, `UKCADLNMRB` and `UVCADLJNMRB` record distinct rejected stages. The original expectations remain in the older directories. Two original strict comparisons still reject the v12 behavior. The verifier retains their error locations and checks each changed row independently. The older v6 full question still ends in refusal. The boundary set has one further intentional change on explicit exclusion. The alternative blanket currency check lost a previously accepted cup purchase. The alias test detected a lost field interpretation. The final decision preserves both earlier successes.

## Reproduction

Run from the private repository root with the v12 working tree still pinned. The four private test modules passed 144 tests. The default checks the records and recomputes both tables. Full mode also replays every saved program and the peer comparison. The drivers use the existing offline transports. They do not call a provider. The v10 input was previously paid for and is only historical evidence.

```sh
python3 -IB forks/fork_5/analysis/v13-plan/verify13.py
python3 -IB forks/fork_5/analysis/v13-plan/verify13.py --full
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```

[Verification code](verify13.py) compares contact, revision, charge, step and terminal evidence, preserves negative controls, checks the selected source hash and compares all scheduled decisions. Real model follow-through, latency, cost and score are unmeasured. The review creates no v13 artifact, evaluation or submission.
