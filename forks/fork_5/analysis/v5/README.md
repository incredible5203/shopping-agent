# fork_5 v5 · 2026-12-18

**Frozen for offline comparison. Release remains on hold.** The [agent](../../agent_v5.py), [version record](../../agent_v5.json), [build](build.json), [audit](audit.json) and [behavior report](checks.json) agree on 821,091 bytes and SHA-256 `b0ec388ab84ecdeeb64386d80e57acf8da4c7717783bd5697dc2c95c91615b5d`. The working source and distribution at build commit `e06a49a4c5a6b610617bcf89f940683a4f4c9988` are byte-identical to the version file. Versions v0 through v4 and the [approved plan](../../update-plan-agent-v5-Codex-2026-12-18.md) were checked against commit `68996a044ee58598e0f5dab43ebb3ecc3d2f4feb`. No paid evaluation, submission or wallet assignment occurred.

## Implemented behavior

| Problem | Implementation in the frozen file | Observed behavior |
| --- | --- | --- |
| A nonempty refusal can coexist with pending or positive payment evidence. | `Runtime.purchase_refused` at 1986 checks supported payment and order fields across nested responses. Empty, negated and placeholder refusal strings cannot release the pending state on their own. | On 32 result stores the second terminal count falls from 26 to nine. The nine supported recoveries still work. An unresolved first request remains open. Same-step transport behavior is unchanged. |
| A model budget may omit a total or describe only a unit. | `Request.stated_total` at 2303 and `read_budget` at 2324 keep a separately stated total and currency. `CartGate.basket_issue` at 10524 enforces this alongside model constraints. `order_signature` at 10625 binds the limit to consent. | In `budget/pair-strict` two units at 12 satisfy the model's unit cap but exceed 18 in total. The order declines. Exact totals and valid unit limits still work. |
| A previous approval can reappear when a shopper restores an older number. | `Interview.send` at 8053 calls `revise_total` at 8077. A verified direct revision in the same currency advances the version, drops the old approval and receipt and clears the quoted total. | In 15 isolated revision tests only the supported raise permits payment. Of eight grant tests, only unchanged terms and a deliberately renewed grant permit payment. The 10 → 12 → 10 sequence cannot resurrect the first grant. |
| An omitted approval can bypass proof. A prepayment ban can be overlooked by another caller. | `Request.explicit_duties` at 2262 recognizes specific direct instructions and an explicit final waiver. `CartGate.gate` at 10942 and `Runtime.act` at 2110 check contact restrictions at planning and dispatch. | In 30 approval cases 13 prior purchases become declines. Nine follow a negative reply and four avoid prohibited contact. Two supported purchases now gain explicit approval. |
| A stock count can disagree with permission to buy. An expired reservation can suppress a read. | `Runtime.offer_matches` at 2030 requires consistent typed availability and sufficient purchasable units. `CartLines.note_cart` at 11462 ignores the reservation shortcut on explicit expiration, release, cancellation or invalidation. | Five expired or invalid reservation variants decline on a current stock failure. The five matched live cases gain one read each and keep their purchases. An expired coupon alone has no effect. |

Compared with the disposable source, the implementation extracts two methods, shares the amount and prohibition patterns, and checks for nonfinite totals. It preserves the planned behavior on the paired records. The distribution also reproduced all 184 planned records and 39 independent stores in a separate run. The two additional methods and the other 11 changed methods all ran from `agent_main`. The [exercise](exercise5.py) records per-case call counts and the bound observed after contact. This is method execution evidence with partial branch coverage.

## Outcomes and costs

The [184 paired stores](../v5-plan/paired.csv) compare v4 with the planning choice. The actual v5 payload reproduced each complete selected record, including store actions, arguments, shopper contact, observed responses, completion and model request sequence. The first 144 are matched to the original integrated trial and the 40 follow-ups to the final one. The [follow-up](../v5-plan/follow.json) also verified that the final trial retains the original 144. The [capability breakdown](../v5-plan/summary.json) lists changes per task.

| Version | Purchases | Declines | Open | Repeated terminal attempts by episode | Model requests | Contacts | Steps | Simulated microdollars |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| v4 | 170 | 8 | 6 | 26 | 1,199 | 94 | 532 | 1,199,000 |
| v5 | 95 | 66 | 23 | 9 | 1,211 | 112 | 537 | 1,211,000 |

All 17 additional opens concern ambiguous first-payment results. The 58 additional declines include malformed and conflicting evidence. These scripted counts measure behavior and cost. They cannot establish a race score or the real prevalence of the tested conditions.

The [previous cohorts](../v4/checks.json) match on all 469 records across the 68 earlier, 103 additional, 222 adverse and positive, 40 multi-item, 29 independent and seven boundary stores. The 11 prescribed repairs, 18 role probes, seven branch paths, four receipt rechecks, two contact checks, 37 focused checks, 12 v4 boundary cases and earlier regression groups match too.

[Independent controls](controls5.py) include 27 new cases plus 12 with different tool names, product, currency, quantities and store responses. The latter reject a surcharge that exceeds the total while satisfying the unit cap, respect the last contact, handle insufficient available quantity, preserve a valid reservation and leave conflicting payment evidence open. The contact trace distinguishes a verified change from 14 to 8.50 EUR from an undelivered message with the same wording. A successful shopper approval cannot be inferred from that revision.

[Public checks](public_checks5.py) exercise the local proxy on a 503, a lost response, a 409, replay after a 429 and a failed cart write. [Archived observations](raw.json) match quantities and amounts on all 1,276 identifiable snapshots from 720 public-parent episodes. All 74 earlier order-only refusals remain detectable. Of 78 earlier identical terminal calls across all dispositions, 77 qualify as explicit refusals and one stays unresolved, exactly as in v4. The extractor reads all 1,839 spoken fields and 1,817 meet the synthetic notice condition. These measurements describe response handling. No archived winner source was executed.

## Release limits

- An embedded product cap, multiple clauses, later qualifications and other languages can escape the narrow total fallback. The restriction on contact before payment may suppress a separate decline notice. Ambiguous new terms can still require a hold.
- A hidden stock change, an unrecognized reservation or too few remaining actions may still permit a stale purchase. The [planning decision](../../update-plan-agent-v5-Codex-2026-12-18.md) documents lost valid orders under blanket abstention. No new search, ranking or timing policy was added.
- An ambiguous payment cannot be safely retried on the tested evidence. Unknown free text remains a risk. No live charges, race performance or sealed practice performance were measured.
- Peak simulated debit including uncertain exposure was 11,000 microdollars in the new 184 stores and 48,000 in the retained stress cases. With the inherited allowance of 48,855 and the [provisional validator allocation](../v2/README.md) of 6,700, full allocation projects to $1.66665 for 30 episodes and $4.99995 for 90. The three inherited models appeared on the [63-model snapshot](allowlist.json) from the [ORO OpenRouter list](https://api.oroagents.com/v1/public/inference/models?provider=openrouter). Recheck model eligibility, actual pricing, source release state, peer inventory and rules before staging.

## Gates and reproduction

The candidate leaves room for 78,908 more bytes under the exclusive 900,000-byte limit. The [shared builder](build.json) passed 79 comparisons. The [wider audit](audit.json) covered 475 paths and 452 distinct peer hashes. All 1,112 named functions were reachable under the static approximation. The audit found no new normalized function or long paragraph matches beyond inherited content. Against the public parent the structural Jaccard was 0.870449, candidate containment 0.904211, parent containment 0.958869 and prompt Jaccard 0.988326. There were 1,006 identical normalized functions. Local checks cannot guarantee external acceptance.

From `private/oro` run these commands with assertions enabled. [Verification](verify.py) checks lineage and reproduces the saved candidate records. The raw option requires the same public client checkout and feedback caches. The [peer comparison](compare.py) measures the current inventory, which can change. The repository test run below passed all 144 tests in the four listed modules.

```sh
python3 -IB forks/fork_5/analysis/v5/verify.py
python3 -IB forks/fork_5/analysis/v5/verify.py --raw
python3 -IB forks/fork_5/analysis/v5/compare.py
python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
