# v49 review and v50 development evidence

December 19, 2026 in Berlin · [Frozen control](../../freeze-agent-v49-Codex-2026-12-19.md) · [Failure analysis](review-agent-v49-Codex.md) · [Development decision](../../update-plan-agent-v50-Codex-2026-12-19.md) · [Decision criteria](protocol-Codex.md)

The [audit](audit-Codex.json) checks evidence for a development decision. The trial is a temporary copy. Neither the distribution nor the submitted agent is replaced. No paid model calls are required. The checkout and cart defects in the review still block a release recommendation.

The selected trial uses 899,769 bytes. It passes all 49 current local checks and retains the 3,531 passes on the 4,156-case matrix. The builder compares 70 inputs. The largest unpublished similarities are 0.318104 for structure and 0.755738 for prompts. The independent team check reports zero uncovered matches after accounting for 354 public sources. These checks cover development eligibility only.

## Read the evidence

| Question | Reports |
|---|---|
| Which bytes and functions were tested? | [Trial hashes, layout and signatures](sources-Codex.json), [callers and fields](links-Codex.json), [61 paired store histories](trace-Codex.json) and [32 profiled executions](route-Codex.json) |
| What changed for a known basket? | [Opening invariants](clauses-Codex.json), [price and approval](focused-Codex.json), [alternative wording and cancellations](contrast-Codex.json) and [earlier authorization cases](dispatch-Codex.json) |
| What happens through `agent_main`? | [First public store](entry-Codex.json), [buyer answers](replies-Codex.json), [model proposing the question](contact-Codex.json) and [order gate asking it](duty-Codex.json) |
| Why reject broader changes? | [Neutral clauses](wide-focused-Codex.json), [first added calls](wide-entry-Codex.json), [mixed restrictions](mid-focused-Codex.json), [second added calls](mid-replies-Codex.json), [existing mandate](held-route-Codex.json), [scheduled approval costs](held-duty-Codex.json), [unsafe alternatives](wide-alternatives-Codex.json) and [amount pilot](wide-pilot-Codex.json) |
| What could regress? | [Earlier store oracles](previous-Codex.json), [prior](prior-Codex.json), [later controls](fresh-Codex.json), [history](rechecked-Codex.json), [checkout and preference experiments](separate-Codex.json), [binding continuity](preference-Codex.json) and [product and approval checks](transfer-Codex.json) |
| How are other behaviors protected? | [Matrix](matrix-Codex.json), [preservation](preserve-Codex.json), [recovery reserve](reserve-Codex.json), [endpoints](endpoints-Codex.json), [grant sequences](grants-Codex.json), [new grants](unseen-Codex.json) and [interactions](interaction-Codex.json) |
| Which recorded decisions can be replayed? | [v29](grid-Codex.json) and [v24 through v27](past-Codex.json) stop at the first changed model request or store contract. Both arms complete 362/370 with 252 recorded wins. Five model mismatches and three store mismatches already occur on the control. Later outcomes are unknown. |
| Does the selected source fit and build? | [Development builder](build-Codex.json), [current and historical checks](gates-Codex.json), [audit source](audit-Codex.py) and [audit results](audit-Codex.json) |

`u49` is the frozen control. `room` is the reversible layout. `base` is the original v35 comparison required by the historical harness. The selected `g` filter and `p` sign-off rule apply only to existing holds with no separately scheduled process. `gp` combines them. The 96 older reply traces move by one or two source lines as these additions are applied. The audit checks the exact offsets and values. All panel comparisons retain the original expectations.

The discarded trials have separate manifests. [The first](wide-sources-Codex.json) uses `n` for unconditional filtering and `s` for a wider sign-off match. [The alternatives](wide-study-Codex.json) test clause deletion, last-price selection, a permanent stop, write denial and cancellation behavior. [The second](mid-sources-Codex.json) requires a recognized restriction for filtering. [The third](held-sources-Codex.json) also requires a pre-existing hold. Their improved purchase decisions do not satisfy the model-call limits. A trial can preserve the original [first](wide-matrix-Codex.json) or [second](mid-matrix-Codex.json) regression matrix and still fail a fresh public scenario.

Counts refer to scripted configurations, often sharing a buyer intent. They must not be added across panels. In the audit, each `before` and `after` list gives valid orders, unauthorized payments, unauthorized edits, contacts, store actions, model requests and modeled cost in dollars. The per-task reports retain the exact store actions. Each `historical` row gives the group size followed by before and after counts for clean histories, payments flagged and edits flagged. Reported costs are simulated. No claim about a new paid score follows.

## Reproduce from private/oro

Use the repository Python 3.12 environment, the frozen files and the existing recorded archives. The default archive root is `../../local-runs`. Set `ARCHIVES` if those local copies are elsewhere. No credential or online service is needed. Use a new empty directory for the full rerun. The shorter audit reconstructs the source variants and verifies the stored results without rerunning the stores.

```bash
python3 -IB forks/fork_2/analysis/v50-plan/audit-Codex.py
bash forks/fork_2/analysis/v50-plan/reproduce-Codex.sh
```

Pass `--working` to the audit only while the working source and distribution are still frozen v49. The separate `--release` run deliberately returns a failure with a reason. The reproduction script checks that failure and compares each generated report to its saved counterpart. A new repository comparison inventory can change the builder or team report. Inspect any difference before accepting it. Retain the original oracle when a scripted fixture fails to match its uninstrumented run.
