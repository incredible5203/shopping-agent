# Fork 2 v31 development build

December 17, 2026 · [Frozen control](freeze-agent-v30-Codex-2026-12-17.md) · [Approved scope](update-plan-agent-v31-Codex-2026-12-17.md) · [Reproduction](analysis/v31-build/README.md) · [Audit](analysis/v31-build/audit-Codex.json)

**The v31 development build implements D, P and T. Submission remains blocked by known unsafe payments.** The [working file](agent.py) and [distribution](dist/agent.py) match the exact candidate approved in `4b906eab0` at 897,625 strict UTF-8 bytes with SHA-256 `95bf58245661ab66580488748a970538d675e793d3271dfe856af6393dc48b30`. The increase from [frozen v30](agent_v30.py) is 1,290 bytes. Another 2,374 bytes fit strictly below 900,000. The v30 freeze, record and gate are unchanged. No v31 freeze, new paid inference, registration or submission took place.

## Changes in execution order

The [preflight audit](analysis/v31-plan/audit-Codex.json) reproduced the original plan against v30. All 16 source combinations were regenerated, and the cumulative changes were checked against their approved sizes and hashes. The [stage test](analysis/v31-build/stages-Codex.json) uses the same direct checkout and automatic finish paths at each step. The starting v30 result was 18/28.

| Step | Location and decision | Bytes after step | Correct |
|---|---|---:|---:|
| D | [Interview.note_reply](agent.py#L8661) now recognizes an explicit new prohibition in a supported order conversation on a plain single-unit order. The cart edit remains authorized. | 896,781 | 20/28 |
| P | [Interview.offer_choices](agent.py#L7976) snapshots the operation restriction before a fresh individual exchange. [The accepted selection](agent.py#L8010) restores a cleared hold or stop only for the verified answer forms. | 897,346 | 24/28 |
| T | [Request.record_spending](agent.py#L2587) keeps an existing payment condition across explicit continuity replies. [Interview.note_reply](agent.py#L8636) also reads a later condition if all previous messages qualify while the order is held. Both use [the same matcher](agent.py#L2584). | 897,625 | 28/28 |

D corrected the two first-denial cases. P corrected four paths where a product selection followed a restriction. T corrected four strict equality cases in both message orders. All previously correct stage receipts were preserved. The [structural review](analysis/v31-build/structure-Codex.md) reversed seven source changes to recover the original bytes and syntax tree. It verified all 1,281 previous signatures and nine caller sites. The entry point reached each change. Existing prompts, transport, cart dispatcher, final price comparison, checkout and stock recovery stayed unchanged.

## Independent tests on the distribution

| Offline test | v30 | v31 | Prior successes lost | Remaining failures |
|---|---:|---:|---:|---:|
| [New refusals in two cart layouts](analysis/v31-build/denial-results-Codex.md) | 60/128 | 100/128 | 0 | 28 |
| [Conditional amounts with a changing fee and a product choice](analysis/v31-build/amount-results-Codex.md) | 56/104 | 92/104 | 0 | 12 |
| [Scripted agent_main](analysis/v31-build/structure-entry-Codex.json) | 11/18 | 16/18 | 0 | 2 |

The first store prevented 40 prohibited payments of 845 simulated cents. All 128 paths repeated identically with a tight action limit. A broad refusal matcher lost 12 protected purchases and an edit ban prevented 40 authorized cart changes. The second store prevented 36 prohibited payments, including 28 related to amounts and eight to a hold during selection. It retained every authorized purchase and correct refusal. Treating every ceiling as inclusive lost eight corrections. Always keeping a prior condition blocked four genuine waivers. Neither store required extra actions or contacts.

The entry test removed five 1,100-cent purchases while retaining the authorized cart. These five corrections required an additional 15 shop actions and 20 scripted model calls in total. Their simulated incremental cost was $0.008 at the test rate. Previously correct entry traces, including contacts and model roles, matched exactly. The entry test and the other panels have independent purposes. Counts must not be added together to estimate production incidence.

[Direct execution on older controls](analysis/v31-build/installed-Codex.json) preserved all 44 choice cases including 18 orders, 28 late-approval and spare-contact cases, four shared-tool cases and 12 whole-agent cases. The earlier 68-path authority panel stayed at 60 successes. In 164 stock scenarios the two agents produced exactly the same observations, calls and terminal outcomes, including 46 orders and eight known unsafe paths.

## Replay and regression checks

The [fork builder](analysis/v31-build/build-Codex.json) passed the size, entry point, security, identity, explanatory text and local similarity checks. It initially compared 31 artifacts. The fork_4 distribution had changed since planning. A new fork_4 v9 freeze appeared during verification, identical to that distribution. A second build included it explicitly, bringing the comparison count to 32. The v31 bytes were unchanged. Maximum unpublished structural and prompt similarities remained 0.323331 and 0.715408. These checks cannot guarantee backend acceptance.

The [team scan](analysis/v31-build/team-Codex.txt) found zero remaining shared normalized functions or long paragraphs across 50 team references after excluding material from 353 public inputs. The refreshed scan added just the new freeze and retained all 49 previous rows. The [standard suite](analysis/v31-plan/gates-Codex.json) reproduced the recorded results for 49 current checks, 67 duties, 56 hold checks, transport and the independent panels. All 672 recovery traces retained the same calls, including 156 orders. Earlier incomplete baselines stayed at 38/42, 1/4, 3/4, 15/25 and 5/7. These older failures remain visible in the report.

The [installed replay](analysis/v31-build/history-Codex.json) first authenticated the v29 model and store history, then checked v30 and this exact distribution against the same states. All 74 paths matched, including 1,392 model requests, 2,569 shop actions and 204 contacts. The recorded result stayed at 51/74. This is historical output. No fresh score was measured.

The line counts explain why these histories show no improvement. The reader processed 204 delivered replies across 68 episodes. The agent reached three fresh offers and one accepted selection gate. No new hold was set and no earlier restriction restored. Neither the active payment-term check nor the conditional parser ran. These tasks confirm preservation of prior behavior. The separate scripted stores supply the positive evidence for the changed decisions.

The [historical matrix](analysis/v31-plan/matrix-Codex.json) repeated all 49 groups. Correct paths rose from 3,121 to 3,135 of 4,156. Ten gains came from the independent permission cases and four from their context checks. No previous success, contact count or measured resource use regressed there. The 12 common [review groups](analysis/v31-plan/compare-Codex.json) improved from 250 to 252 of 469. The [interaction check](analysis/v31-plan/interaction-Codex.json) explicitly covered the two groups filtered by name in the review runner. All 404 retention cases stayed identical. The 372 endpoint checks, 192 reserve paths and 792 paired basket comparisons matched their original reports.

The [planned refusal test](analysis/v31-plan/denial-Codex.json) improved from 52 to 94 of 106. The [kitchen store](analysis/v31-plan/property-stores-Codex.json) improved from 64 to 116 of 152. The [amount cases](analysis/v31-plan/terms-check-Codex.json) improved from 182 to 268 of 288. The new distribution matched the approved results for each case. No previously successful path was lost. On the repair paths, a second scripted contact could provide a later grant and extra search could find an eligible cheaper product. The per-case resource increases matched the [approved controls](update-plan-agent-v31-Codex-2026-12-17.md).

The [16-way replay](analysis/v31-plan/grid-Codex.json) reproduced all 74 v29 histories in every arm. On [v24 through v27](analysis/v31-plan/past-Codex.json) the distribution preserved 288 exact histories out of 296, including 201 credited results and 68 successful repeated attempts. The other six v24 and two v25 paths stopped at the same unmatched prefixes as v30. They contribute no inferred outcome. All 16 repeated reports matched their committed plan digests.

## Open issues and rollback

- A refusal may still be missed after an unrelated exchange, on a qualified initial request or in a reply with extra fields. A hold can still disappear on an unrelated free-form preference. In two scripted entry paths the automatic interview asked about color or material instead of the planned order question. Both agents then paid despite the shopper's refusal or strict amount condition.
- A numeric limit can still disappear on a selection or an unrelated reply. A payment condition arriving after a property selection can still be skipped. In the new store, restoring just the missing state in the test after the final quote changed each of the 12 residual payments to a decline with no earlier call change. A general rule to retain every amount would suppress genuine waivers. Keep the unqualified snapshot out.
- No trial that alters item attribution, evidence requirements, substitution or contact scheduling was installed. Earlier incomplete baskets, unsupported cancellations, conflicting sizes and unresolved choices require separate work. The payment changes do not demonstrate improved race performance.
- Reverse D by removing only the open-order refusal branch, P by removing the snapshot and restoration together, and T by reverting the two amount predicates and the shared matcher to their v30 equivalents. Check PT, DT or DP respectively against the [pinned sources](analysis/v31-plan/sources-Codex.json). Retest all interactions and rebuild the distribution after any rollback. Removing all three must recover the v30 hash.
