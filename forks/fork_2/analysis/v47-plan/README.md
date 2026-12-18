# Evidence for the fork_2 v47 decision

December 18, 2026 in Berlin · [Decision and rollback](../../update-plan-agent-v47-Codex-2026-12-18.md) · [Failure analysis](review-agent-v46-Codex.md) · [Protocol](protocol-Codex.md) · [Audit](audit-Codex.json)

**This directory records an offline experiment.** The installed, distributed and frozen control is v46. Every proposed source was generated in scratch space. The v40 and v46 paid histories are separate runs of the same simulated assignments. Their exact final scores apply only to those histories. The new experiments made no paid requests.

## Where to look

| Question | Inputs, implementation and results |
| --- | --- |
| What did the agent actually do? | [Paid archive and paired table](../v46-paid/README.md), [extractor](paid-Codex.py), [540 task records](extract-Codex.json), [cohort analysis](diagnostics-Codex.py), [counts](diagnostics-Codex.json). `previous` is the v40 verdict. `stage` records progress, `last` grades the final basket as an order, and `verdict` includes the actual decision. `probe` is a separate controlled test. |
| How do repetition and revisions overlap? | [Sensitivity test](patterns-Codex.py), [IDs and counts](patterns-Codex.json). The literal search is a case-insensitive substring. The second test matches complete token sequences separated by punctuation, underscores or whitespace after the answer. Both include non-choice messages. `regressed` lists edits after the first complete state. |
| Which code and state are shared? | [Map generator](links-Codex.py), [method and state index](links-Codex.json). Line numbers refer to [agent_v46.py](../../agent_v46.py). The map is limited to the named methods and fields. |
| What if checkout recognition changes? | [Branch tests](checkout-Codex.py), [per-case results](proof-Codex.json). Five independent classes. `base` here is v46. `observed` is the classifier applied to recorded affirmative events, with the basket graded at that moment. `arms` stores full deltas against `base` for the three synthetic panels. |
| Does retaining a choice help? | [Repeat and opening tests](preference-Codex.py), [seven variants](preference-all-Codex.json). Each task supplies one intended choice duty. The second question is injected only after successful capture. New buyer replies use the fixture shop. Controlled duties, exact products and isolated actions do not reconstruct an unseen model turn. |
| How is the selected change scoped? | [Trial generator](trials-Codex.py), [hashes and AST comparison](sources-Codex.json), [product and checkout comparison](transfer-Codex.py), [result](transfer-Codex.json). `u46` is the decision baseline. `base` in the source manifest is the older v35 reference required by the historical harness. `pdc` is the combined trial. |
| What exactly changed per dialogue? | [New inputs](cases-Codex.py), [runner](stores-Codex.py), [fresh stores](fresh-Codex.json), [prior stores](prior-Codex.json). Each record is keyed by a checked digest prefix. Overlay an arm's `refs` on `u46.refs` and look up `records`. The prior file keeps digests and failures, referencing the [unchanged v46 results](../v46-plan/complete-Codex.json). `edges` compares every one-component addition and its inverse exclusion. A protected difference means a changed public outcome on a previously clean path. |
| Where did state or cost change? | [Line tracing](trace-Codex.py), [96 histories](trace-Codex.json), [recovery instrument](recovery-Codex.py), [64 direct and finish histories](recovery-Codex.json). A line event observes state before the next instruction. The last index of the recovery key selects the original fixture or a wrapper that handles batched observations. |
| What remained unchanged? | [Recheck implementation](history-Codex.py), [16 groups](rechecked-Codex.json), [grant sequences](grants-Codex.json), [held-out grants](unseen-Codex.json), [interaction](interaction-Codex.json), [reserve](reserve-Codex.json), [endpoints](endpoints-Codex.json), [preservation](preserve-Codex.json) and [matrix](matrix-Codex.json). The matrix records each arm against v35. Compare the sets of changed IDs between `u46` and `pdc` for the incremental effect. |
| Was an archived reply reused? | [v29](grid-Codex.json) and [v24 through v27](past-Codex.json) stop at the first differing model request. The 370 histories contain 362 complete and 252 winning replays. The two incomplete v25 and six incomplete v24 records stay incomplete. No model request changed. Paid v46 records lack private prompts and replies. They support public reconstruction and separate probes only. |
| Can it be built? | [Static and local checks](gates-Codex.json), [isolated builder](build-Codex.json), [optional size experiment](layout-Codex.py) and [reversible locations](layout-Codex.json). The whitespace study removes 2,000 bytes in each source. It checks tokens, AST, nested code, line mapping and exact reversal. It changes column positions. It is excluded from `pdc`. |

## Why the larger alternatives failed

The following counts are clean cases with gains and losses against the unmodified v46 in parentheses. A previous win lost to a wrong charge rules out an intervention even when the aggregate rises.

| Checkout intervention | Existing 236 | Independent 40 | Additional 16 |
| --- | ---: | ---: | ---: |
| v46 | 184 | 20 | 8 |
| Accept additional ready-basket questions | 200 (+40 / −24) | 28 (+14 / −6) | 4 (+2 / −6) |
| Literal product test when the request mentions exactness | 196 (+12 / −0) | 18 (+6 / −8) | 10 (+2 / −0) |
| Both changes | 236 (+52 / −0) | 24 (+12 / −8) | 8 (+4 / −4) |
| Expand only for known exact requirements and matching quantities | 184 (+0 / −0) | 22 (+2 / −0) | 6 (+2 / −4) |

A wider classifier alone increases wrong orders from 12 to 36 on the original histories. Among 33 newly recognized recorded events, three baskets already fail the product check. At the end, 24 pass the simulated order checks, seven lack approval and two fail product checks. These are historical baskets, with no counterfactual continuation. The combined intervention saves mock calls on the original panel but adds one aggregate step. It rejects valid purchases with an unbound requirement, a single fact, an explicit fallback or “exactly” referring to quantity. It can still accept a partially represented request. The additional four losses occur on both routes when the known material matches but a gloss requirement or a matte prohibition is absent from the parsed list.

| Choice intervention | Reconfirmed after forced repeat, of 138 | Fresh 38 | Opening 10 |
| --- | ---: | ---: | ---: |
| v46 or P+D+C | 0 | 28 | 8 |
| Keep all choices | 138 | 16 (+8 / −20) | 2 (+2 / −8) |
| Keep apparent non-amendments | 138 | 26 (+8 / −10) | 2 (+2 / −8) |
| Also require a direct response | 138 | 30 (+8 / −6) | 2 (+2 / −8) |
| Also limit to one ordinary item and a narrow question | 55 | 34 (+6 / −0) | 2 (+2 / −8) |
| Same guard with P+D+C | 55 | 34 (+6 / −0) | 2 (+2 / −8) |

Only 138 of the 180 scripted initial clarifications were captured. The missing 42 need a separate first-turn diagnosis. The 38 controls include changed preferences, stale choices, vetoes, budget changes, third-party replies, failure and short horizons. The additional ten combine an opening instruction with a known choice obligation. Eight require withholding and two permit purchase. All eight prohibitions are lost by the most restrictive memory change. Its apparently empty incoming scope can already conceal the opening. The two guarded sources also exceed the size ceiling. A smaller source would still have the same behavior.

## Reproduce from the private repository root

For the quick audit use Python 3.12 with assertions enabled and the original Git history. It regenerates the source identities, checks the reports, verifies the comparisons and emits the same decision. Use `--working` only while the installed source and distribution are v46.

```bash
set -eo pipefail
Q=forks/fork_2/analysis/v47-plan
python3 -IB "$Q/audit-Codex.py" | cmp - "$Q/audit-Codex.json"
python3 -IB "$Q/audit-Codex.py" --working | cmp - "$Q/audit-Codex.json"
```

The deliberate `--release` test must fail with `Residual unsafe paths. Submission blocked.` The [full runner](reproduce-Codex.sh) and [archive runner](archives-Codex.sh) require the original archived directories under `../../local-runs` or `ARCHIVES`, both compressed paid histories, the private comparison corpus and writable scratch space under `../v34-plan` for the isolated builder. The builder comparison inventory is time-dependent. Investigate any inventory difference and rerun checks. Do not silently overwrite evidence.

```bash
bash forks/fork_2/analysis/v47-plan/reproduce-Codex.sh "$(mktemp -d)"
```

The history runner caches compiled fixture code within the process to reduce repeated parsing. Each fixture still executes in a fresh namespace and each agent is loaded separately. The runner compares regenerated files to the committed reports. No aggregate across overlapping panels represents a unique task count.
