# fork_4 v5 working build · December 17, 2026

**Keep the corrected build for offline development. Hold release.** The [working source](../../agent.py) at `a137b575d638f86e2f3afd4dbabe9a57ae05f619` and [distribution](../../dist/agent.py) are byte-identical. Each is 899,995 bytes with SHA-256 `36e58fd653f5e3041bc779b36a9594e7069855d37af775e252f959481f683e3e`. The strict ceiling permits four more bytes. V2 remains the last frozen version. No new paid run, practice execution, freeze or submission took place.

## Implementation and correction

[Plan](../../update-plan-agent-v5-2026-12-17.md) at `86a1e4eb2` · [v4 build](../v4-build/README.md) at `be67e48d5` · [Reconstruction](stages.py) · [Stage measurements](out/stages.json)

1. **L** shares 18 live expressions without caching. Each stage expands to its corresponding unshared syntax tree. The base has 280 occurrences and the final text has 281. The [recorded executions](out/source.json) reached all 18 bodies and the six selectors previously shared in v4.
2. **W** initializes a temporary cart snapshot in [CatalogNotes](../../agent.py#L3702). After an unfinished checkout with an unambiguous single shortage, [Runtime.act](../../agent.py#L2143) blocks another immediate purchase of that same set of quantities. A locally rejected action leaves the snapshot in place. The next dispatched action clears it before transmission. Shopping questions remain available. No SKU is inferred. The strict Boolean correction below concerns delivery only. The shortage check still compares the full refusal structure and message using Python equality, which can accept numeric equivalents in status fields.
3. **G** reads additional top-level shopper answers in [CartGate.message_evidence](../../agent.py#L10043). A whole explicit order cancellation clears consent and records the contact number. [CartGate.stopped](../../agent.py#L9835) blocks later payment while preserving the closing channel. Receipt refusal alone, quoted instructions and unrelated metadata do not carry that authority.
4. **V** uses [HrCore.check_duties](../../agent.py#L16673) only after the normal end gate obtains no decision. The single pending step must request one no-purchase notice without a reply. The earlier cancellation contact must still be current. The sender checks messaging rights, schema, budget and reserve. Only a supported acknowledgment proves that step for the current order.
5. The initial [LWGV build](initial/stages.json) at `01999c8944fb175493beb517a07e368070a9d4a4` matched the approved 899,966-byte hash. A new [entry test](correction/README.md) found two unsupported terminations. Dictionary equality accepts numeric one as Boolean true. The revised check requires both the exact envelope and the Boolean value. This accounts for the 29 extra bytes. The EWG contingency also blocked both unverified endings but missed two supported ones. Keep EWG available if the narrower proof cannot be maintained.

After expanding L, only the five methods above differ from v4. Catalog search, coverage, ranking, replacement policy, ordinary permissions, model configuration and prompts retain their earlier logic. The [initial checks](initial/source.json), [initial distribution](initial/distribution.json), [earlier independent results](initial/duties.json) and [initial build report](initial/build.json) remain as evidence of the rejected receipt rule.

## Execution on the two actual paths

[Source](out/source.json) and [distribution](out/distribution.json) were each loaded and run. Their outputs agree. These probes reuse fixtures across panels. The units vary from dispatch decisions to complete scripted episodes. No combined score is meaningful.

| Local control | v4 | Corrected v5 | Interpretation |
| --- | ---: | ---: | --- |
| Regression observations | 494/523 | 494/523 | Twelve ungraded, 17 misses, 2,376 scripted requests. All nine suite hashes, 21 relabeled stores, eight recovery settings and two repricing controls unchanged. |
| Recorded v2 prefixes | 74/74 | 74/74 | All v4 prefixes preserved. 65 matched historical terminals, including 40 credited orders and four credited declines. Nine stop at a different model request. No later reply reused. |
| [Stock decisions](out/dispatch.json) | 103/173 | 129/173 | No previous success lost. A subsequent plain read can still enable an unsafe retry. |
| Scripted stock episodes | 16/32 | 32/32 | Sixteen immediate repeat payments blocked. Sixteen valid retries preserved. Both versions used 112 actions, 16 contacts and 320 scripted requests. |
| Renewed approval and stock | 32/40 | 33/40 | No changed contacts. A separate 20-case comparison rose from 16 to 17. |
| [Mixed answers at entry](out/messages.json) | 44/62 | 54/62 | Ten stop writes observed. All 62 finished with 436 scripted requests in each version. |
| Seeded checkout decisions | 31/45 | 41/45 | Completions fell from 41 to 32. Blocking payment alone provides no terminal credit. |
| Scripted end obligations | 4/5 | 5/5 | All five finished. Requests rose from eight to ten. |
| Search observations | 44/80 | 44/80 | Original queries and eligibility preserved. All 29 choice episodes still finished. Cart, empty-read, pricing and prior approval traces match the controls. |

[Instruction tracing](dispatch.py) observed 32 stock initializations, 64 checks, 16 captures and 112 dispatch resets. [Message tracing](messages.py) covers direct, emergency, renewed, closing and actual `agent_main` paths. On 31 open closing tests, 26 of 28 graded observations passed and three remained ungraded. There were no duplicate notices, unsupported endings or unsafe purchases on this panel. See the [five-way receipt comparison](correction/receipts.json) for the extra type controls.

## Independent observations

The two reviewers kept private inputs outside this repository. These reports record aggregate outcomes, digests and limits. New supplements were fixed before testing each candidate. The earlier comparisons are development controls now. A withheld order may be safer while still leaving the task incomplete.

* [Inventory and procedures](independent/duties.json) ran twice on each actual file. In 1,428 observations, 40 were ungraded. Passes rose from 996 to 1,018 of 1,388. Unsafe cases fell from 326 to 304. Every gain replaced a prohibited payment with an exit after identical earlier actions. Both agents completed 1,404 observations with 5,042 actions, 1,414 contacts and 26 simulated requests. Thirty protocol failures persisted. The earlier 1,176 graded observations gained 14 passes. The new 212 graded decisions gained eight, with all 66 previously permitted purchases preserved. None of the 92 unsafe cases in the original 528 was repaired.
* [Blind closing instructions](independent/duties-notices.json) exposed limited coverage. Of 278 observations, 262 were graded. Passes rose from six to 38, but only 14 observations completed and 248 expected contacts were missed. There was no observed gain from automatic closing on this set. [Targeted receipts](independent/duties-transport.json) improved from 164 to 176 of 200 graded decisions compared with the first v5 build. Twelve invalid endings became pending. Twenty of 44 eligible confirmations were recognized. No successful trace or contact was lost. All 1,930 observations across the three duty panels matched between source and distribution.
* A [separate receipt comparison](independent/resources-strict.json) removed nine false proofs, preserved all 13 eligible endings and withheld 84 unsupported receipts. All 28 consent decisions passed. The two reviewers' receipt counts must remain separate.
* [Interface, resource and ending checks](independent/resources.json) reproduced the 331 previous store and checkout observations. All 31 resource checks passed. Maximum tested commitment was 48,855 microdollars, with peaks of three concurrent calls in reservation tests and two at entry. Ten new near-limit probes passed. No timing threshold was triggered. In 12 extra concurrent episodes, passes rose from six to ten and all finished. Two unsafe payments remained.
* On 44 graded stock and approval interactions, passes rose from 24 to 36. Eight unsafe cases remained. On 16 required-notice observations, valid endings rose from two to six and unauthorized payments fell from eight to zero. Total completions fell from ten to six. Two formerly unsafe cases had insufficient steps and two had exhausted inference. The four newly correct endings each required one extra contact and two extra scripted requests.
* On 108 stressed endings, 12 ended correctly, 64 correctly withheld and 32 missed feasible endings. On 80 targeted observations, valid terminals rose from four to 27 without duplicates. On another 62 bounded probes, valid endings rose from two to nine. Fifty required notices were attempted and 53 probes remained unfinished. These are bounded path checks. The [36-case diagnostic](independent/resources-end.json) isolates a pre-existing issue when a shared tool uses free text to distinguish purchase from refusal. Direct refusal and an explicitly invoked later fallback each passed 12/12. The quiet path passed 8/12 on all versions.

## Decision and rollback

Release remains on hold. Investigate stock after intervening reads or contact, multi-step consent, recognition of end duties and shared-tool refusal. The historical six-line retry after 14 reads is still outside W. Do not count an exit as a justified decline without evidence. The [last paid comparison](../v2-eval/README.md) remains the only paired v0 and v2 result. These checks do not establish qualification or race performance.

The [shared builder](out/build.json) checks security, identity, explanatory text, entry, size and similarity across 403 local team and archived public comparisons. The [originality scan](out/originality.json) found no unexplained matches in 93 comparisons covering 80 distinct peer hashes. All 1,348 functions have static paths. A static path alone does not demonstrate execution or confer submission clearance.

If a newly unsupported ending appears, hold V and retest the EWG contingency from the pinned plan. Remove G together with V if the stop fails. Roll back W's initialization, capture, check and reset together on a lost valid retry. Recheck sharing after any change. If a necessary protection cannot pass, restore both working files from `be67e48d5ebd6a37720133b72833c694686e512b`, verify SHA-256 `07aa4c4b005ab595a77140bf87c67111281daaf9b40e18fe1d8a16cf13f1c67f` and retain the release hold and adverse reports.

## Reproduction

Run from `private/oro` with CPython 3.12 and assertions enabled. [Verification](verify.py) reconstructs the source, checks archived files, compares stored summaries and validates the adverse results. The reviewer fixtures are private. Reproducing the two full control runs also requires the prior offline recordings. The last two commands recheck the current local peer set and rebuild the working distribution.

~~~sh
F=forks/fork_4
Z=$F/analysis/v5-build
R=../../local-runs/fork4-v2-2026-12-17/paid
mkdir -p /tmp/oro-f4-v1
python3 -IB "$Z/verify.py"
python3 -IB "$Z/stages.py" | cmp - "$Z/out/stages.json"
python3 -IB "$Z/receipts.py" | cmp - "$Z/correction/receipts.json"
python3 -IB "$Z/messages.py" | cmp - "$Z/out/messages.json"
python3 -IB "$Z/dispatch.py" | cmp - "$Z/out/dispatch.json"
python3 -IB "$Z/checks.py" "$F/agent.py" "$R" | cmp - "$Z/out/source.json"
python3 -IB "$Z/checks.py" "$F/dist/agent.py" "$R" | cmp - "$Z/out/distribution.json"
python3 -IB "$F/analysis/v1-build/originality.py" "$F/dist/agent.py" --workers 3
python3 -IB forks/fork_1/build_fork.py --line fork_4 --all-public
~~~
