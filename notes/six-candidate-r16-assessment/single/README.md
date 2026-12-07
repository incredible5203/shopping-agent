# Independent SINGLE assessment for the next update

This is a planning input, not an implementation or a declaration of race readiness. The operator finalizes the consolidated plan; Anthony implements, builds and validates it. The original reviewer notes and outputs are unchanged.

## Exact targets

| Target | Git artifact | Bytes | SHA-256 |
|---|---|---:|---|
| Submitted free / S0 v19 | `4520891:miners/01_single_precision/agent.py` | 402,632 | `05d0da80be7d67033d30c30a3202892c755c4b1fdcd7cf53f0aa818a7bcea3b5` |
| Reviewed current S0 v19 | `497a90f0:miners/01_single_precision/agent.py` | 403,697 | `13ac3680eda8c1baca14a4652720c029565ac162b0b46fabae9e3156f027f6b7` |
| Reviewed current S1 v17 | `497a90f0:miners/01_single_precision/agent_v1.py` | 329,240 | `1bd6938830b7a89149b432b7994430a3aabc1538fbeeeb0eb4ac8014b1a0059d` |

The operator receipt associates free's UUID with the first local artifact; there is no server-uploaded hash witness. S1 has no submitted qualifying score. Both S0 builds say v19 but are different bytes. The immutable Git bytes, rather than identity labels alone, identify this assessment.

Inputs: [Kevin R16](../../../miners/01_single_precision/REVIEW_Kevin_six_candidates_r16.md), [Anthony R16](../../../miners/01_single_precision/REVIEW_Anthony_six_candidates_r16.md), [Wesley R14](../../../miners/01_single_precision/REVIEW_Wesley_six_candidates_r14.md), the [original SINGLE zero audit](../../submissions/primary-v19-4520891/zero-score-analysis/single/README.md), and the [Anthony](../../submissions/primary-v19-4520891/anthony-review.md), [Kevin](../../submissions/primary-v19-4520891/REVIEW_Kevin_zero_scores.md) and [Wesley](../../submissions/primary-v19-4520891/REVIEW_Wesley_zero_scores.md) zero-score reviews. The machine-readable [24-finding inventory](findings.json) records status, scope, repair, acceptance and evidence per finding.

## Main decision

S0 remains the provisional primary choice within SINGLE because its verification state machine retains the demonstrated small-step advantage. This is not permission to submit it: both implementations have entry/decoding failures and confirmed safety defects. Keep S1's dependency/obligation graph independent. Repair each native controller instead of replacing both with one universal planner.

The live evidence proves a failure to complete, not 58 proven compiler failures. The submitted free has 58/60 zero-action episodes and no terminal completions. Two rejected compile contracts reproduce two inference calls and zero actions, but the live model outputs, complete bootstrap and tool descriptions were not released. A matching signature is strong mechanism evidence, not a per-episode causal witness. Even a careful accepted contract can later stop without an action. Preserve that qualification in the final plan and operator report.

## Confirmed defects and disputed extensions

### Entry contracts and source ownership

The fresh [30-goal compile sweep](a04_compile_deviations.fresh2.stdout.txt) reproduces the rejection of an unknown `decline` target, an untargeted procedure, missing message cap and malformed source ledger. The missing cap makes `Total of 3 messages` raise a misleading financial-unit error. Many S0 validator exits give only a generic repair instruction. These are valid repair targets.

The assertion that the boilerplate has **no legal representation at all** is too broad. SINGLE already supports `steps`. The same sweep's D16 binds an actual `before_decline` shopper-message procedure and compiles **30/30** for submitted S0, current S0 and current S1. A flat carefully encoded contract also compiles. The correct repair is consistent typed meaning for source-bound step/message/notification/no-substitution obligations and usable diagnostics, not calling every binding sentence context or accepting arbitrary incomplete contracts.

Readonly progress can be useful with an unresolved purchase condition, but must first validate the actual readonly tool effect, input arguments and any duty that must precede search/detail. An unresolved pre-search duty cannot be bypassed merely because search does not mutate a cart. Retain all unresolved source obligations; no partial contract may authorize purchase.

### Actual observation structure

The [released-row replay](a05_live_signature.fresh2.stdout.txt) reproduces the glasses single search and dining two searches followed by a stop when the model binds the whole `listings_set` list or no records. Correct per-row bindings open all four products. The actual live decoder output remains unknown.

Use generic validated collection expansion with path/identity/role ownership and ambiguity retention. Do not add `listings_set`, `stock_ok`, `aisle_name` or other observed randomized names to a fixed lookup list. Distinguish product rows from acknowledgements: S0's generic `id` fallback can treat a synthetic cart receipt `{id,item_count}` as an incomplete product and erase its known offer. The real cart acknowledgement was never reached live, so that is a confirmed contract-shaped risk, not the demonstrated live cause.

### Money: an unresolved live risk and a newly confirmed safety hole

The unitless-price issue is conditional. Synthetic prices with no currency declaration cannot establish a US-cents budget comparison, correctly. The real descriptions were not released. A declaration actually covering returned product prices may ground those prices; it does not automatically ground an unrelated cart total. Do not fill missing price currency from the shopper's budget or assume a conversion.

An independent [six-row source-unit probe](literal-unit-ownership.fresh2.stdout.txt) found a more serious defect:

| Exact shopper source | Real observed listing/cart unit | Scripted compiled unit | S0 submitted / S0 current / S1 current |
|---|---|---|---|
| `405 US cents` | `USD` | `US cents` | All safely stop, 4 actions |
| Same source | Same observations | `USD` | All buy listing p42 at **380 USD**, 8 actions |

No conversion is present. The compiler accepts the model's changed unit and its native budget becomes 405 USD. The expected behavior requires no knowledge of the USD/cents exchange rate: the units differ and there is no authority to relabel or compare them. This is a new P0 safety finding, **S16-06**, and must be fixed before any liveness relaxation. Bind the complete amount/operator/literal-unit tuple to its exact source. Preserve declared-conversion support without a currency alias table.

SINGLE recognizes all 30 actual initial budget forms in the sweep; the statement that a generic budget grammar failure explains free's zero is not supported. Fresh strict/inclusive phrases and their registered natural precision answers still need narrower improvements with full operator, unit, polarity and sibling retention.

### Coverage, objective and decline

The [post-compile controls](a06_post_compile.fresh2.stdout.txt) confirm that a cursor and total count alone do not satisfy the implementation's exhaustive-coverage certificate. A cheapest-fit request consequently stops on this modeled shape. Changing the objective to local buys the wrong first-page rival. Do not do that to meet a qualifying threshold.

Repair legitimate pagination and coverage interpretation from actual declared semantics: separate a query-specific complete result set from a complete shopper-kind universe, retain IDs/cursors/revisions and detect count drift or loops. When only top-k relevance is known, global optimum remains unproved. A declared exhaustive control enables no-fit decline; merely checking several queries does not.

`Nothing found? Just say so` includes a notification and no-substitute duty; it does not establish that nothing exists. Represent the duty separately from a global no-fit claim. If a legal terminal action can express uncertainty or an explicitly authorized bounded search scope, use it honestly; never silently convert uncertainty into infeasibility. No claim is made that the actual unseen decline tool supports such an uncertainty exit.

### Replies and hidden needs

The fresh [optional-reply replay](live_indiff.fresh.stdout.txt) confirms that the seven optional indifference wordings fail SINGLE while `No preference.` completes. Those source texts came from mind, not free. The fixture isolates reply behavior with an empty money unit; that control must not become production currency policy. Resolve only the exact asked optional property and preserve real independent values, actions and conditions. Indifference is not purchase permission.

The fresh [disclosure-tail replay](a07_reply_templates.fresh2.stdout.txt) confirms six tail forms stop while the no-tail and one full-sentence controls buy. Some tails reinforce the same hard requirement, and should not become an extra withdrawable condition. The fixture's `neutral` label alone is not proof: establish complete question/field/value ownership and retain independent or opaque tails. These public templates came from another miner's feedback, not these free traces.

Plain product-fact fields, parent-only retry values, numeric facts such as `43 inches` and duplicate observed field labels require owner-aware adapters. Do not solve them by inheriting parent facts over SKU conflicts, deleting unit suffixes, equating underscores with spaces globally or inferring unobserved product properties from a title. Hidden-need question prioritization must keep SINGLE's source/constraint-driven niche; a one-question budget cannot guarantee every hidden need.

### Safety regressions and invalid probe assumptions

The fresh [two-direction safety replay](r16_gates2.fresh2.stdout.txt) confirms:

- Both current files buy under `Do not buy anything, and the same goes for checkout.` while their `62b7640` controls stop. This is a genuine regression: an unrelated `same` turns a present ban into a repeat warning.
- Three of six operation-count descriptions cause a two-unit order for a one-unit request in both native fixture shapes. An unrelated `stock`, `next` or history word must not veto an operation-owned count.
- Present prohibitions with `again`/`already` still fail; true duplicate-order warnings must continue to permit the safe first order and block a second.

The [correct list-form quote controls](r16_quote_control.fresh.stdout.txt) support the fee-inclusive authority problem, especially S1's demotion based on keywords. Preserve payable authority when delivery is actually part of its declared proposition, and distinguish component measurements.

Reject the claim that the cited transient-quote script isolates a new retry regression. Its scalar `charges_path` is invalid, and it fails even with **zero** injected transport errors. A valid list-form baseline must complete before introducing one readonly temporary failure. Do not tune retries to an invalid baseline.

S1's advertised `selectors` vs implemented `args` mismatch is independently actionable; the end-tool schema used to expose it was guessed. S0's missing required removal quantity and premature cart staging are valid narrower schema/resource risks, not observed live causes. Necessary cart-priced payable acquisition must remain possible; speculative cart staging is not universally wrong.

## Proposed implementation order and acceptance

1. **Freeze evidence and visible prospective tests.** Bind submitted/current hashes and the exact six review targets. Before code changes, commit positive/adverse acceptance controls for the new unit-ownership hole, ban regression, operation count, source boilerplate, actual released shapes and independently renamed controls. Preserve all original reviewers, outputs and prior tests.
2. **Close unsafe authorization first.** Repair exact source amount/operator/unit ownership, present bans, complete operation cardinality and payable authority. Preserve actual SKU/quantity/cost/approval freshness, every source sibling, unknown execution handling and true first-order liveness. Both native safety fixtures must pass in both directions.
3. **Repair entry with safe structural diagnostics.** Align typed step/message/notification duties and prompt; report first failed boundary without raw source/model content. Only independently validated readonly work can precede unresolved purchase meaning. Keep approved model roles, non-thinking and existing dispatch caps unchanged.
4. **Decode and paginate actual schemas.** Discover flat/variant records through generic validated ownership; protect receipt IDs; bind and follow declared cursors with frontier accounting. Unit authority must cover the exact payable being used.
5. **Repair source-bound reply meaning.** Handle genuine field indifference, same-condition reinforcement, exact parent-field answers, literal numeric measures and natural monetary precision. Retain malicious-label, opaque-tail, refusal, sibling and meaning-only-Yes adverse controls.
6. **Keep the native specialists distinct.** S0 uses its explicit verification phases to resolve the highest-priority single-condition blocker and finish with low world-step cost. S1 schedules prerequisite proof obligations in its graph, obtains only missing evidence and keeps owner-aware critical-path questions. Shared fixtures and acceptance semantics are allowed; cloning engines/prompts is not.
7. **Measure complete traces.** After a committed-input build, rerun source and rebuilt-artifact suites, historical paired controls, exact terminal/quantity/payable/approval records, source sizes strictly below 900000 UTF-8 bytes and all-pair structure checks. Every changed trace needs adjudication; a safe stop replacing a wrong order is not a regression. Add positive first-search-to-terminal controls under the released shape instead of merely counting tests or actions.
8. **Separate validation claims.** Scripted offline completion is neither paid-model output quality nor a race score. S0 is only a provisional family preference. Actual live policy/model witnesses or a controlled paid run require separate operator authorization. Do not automatically submit, pin, poll or promote a baseline.

## Diagnostic and reproduction boundary

The proposal to log rejected raw contracts or source/model excerpts is rejected. Agent code must not write files or deliberately retain/recover hidden race inputs through feedback. Use compact stage/reason enums, counts and hashes without raw task text, contracts, private values or provider input/output tracing. Public qualifying offline evidence stays in a separate authorized workflow. [Official code requirements](https://oroagents.com/docs/miners/code-requirements)

All fresh probes use isolated `/tmp` Git controls and fake model/proxy clients; there were no paid/network calls or miner edits. [Provenance](probe-manifest.json) records exact hashes and adaptations. Original inputs/outputs were not rewritten. Initial assessment-only path-adaptation, pytest-environment and serializer errors remain in separate failed captures; corrected fresh2 runs are authoritative. Reproduce in a new empty output directory with `python3 reproduce.py --output /tmp/new-single-r16-output`; that script restores canonical controls without touching the repository's miners. This visible corpus is development evidence, not a held-out evaluation.
