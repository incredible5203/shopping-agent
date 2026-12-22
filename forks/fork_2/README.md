# fork_2: fork of sasu_v8 (re-based from Sasu v1 on December 10, 2026)

| | |
|---|---|
| Forked miner | `sasu_v8`, agent version `06b18422-cab0-7988-8000-c61201e76116` (agent `daf97459…`, miner hotkey `5GUMXBevY9ScznPbtyUvpkVnDVxkjp9uhT5iDQQZ3qVQKV2X`, the same hotkey as Sasu v1) |
| Source bytes | 713,119 bytes, SHA-256 `5f958d105e4e7575f9f1999c8ac78c734289b2d4b9fe90507b2cebf173f85a07`. It has no comments; two docstrings hold the author's design notes |
| Release observation | <ul><li>Submitted 2026-12-08 17:45:16 UTC.</li><li>Race 49: rank 1, raw score 0.25; the race completed 2026-12-10 01:31:23 UTC.</li><li>`released_at` and `code_available_at` are 2026-12-10 01:31:23 UTC.</li><li>The public status at 02:01 UTC showed `release_state` RELEASED.</li><li>Downloaded 2026-12-10 02:02 UTC through `/v1/public/artifacts/download-url`.</li></ul> |
| Unmodified original | [`winners/research/consistency-2026-12-09/sources/06b18422-cab0-7988-8000-c61201e76116/agent.py`](../../winners/research/consistency-2026-12-09/sources/06b18422-cab0-7988-8000-c61201e76116/agent.py), kept byte-for-byte, with [metadata](../../winners/research/consistency-2026-12-09/sources/06b18422-cab0-7988-8000-c61201e76116/metadata.json) |
| Earlier base | Sasu v1, `06b0b206-c76e-7149-8000-8b5db213d16e`: 698,490 bytes, SHA-256 `26eb813c…`, public since 2026-12-03 18:41:48 UTC; [original](../../winners/research/consistency-2026-12-09/sources/06b0b206-c76e-7149-8000-8b5db213d16e/agent.py) |
| Working source | `forks/fork_2/agent.py`: the public v8 bytes with P-A, P-B and P-C merged in (three-way merge, with v1 as the common base), and the two docstrings removed. Built and gated with `python3 -I forks/fork_1/build_fork.py --line fork_2`. The control is v8; v1 is compared as the ancestor |
| Former paths | none |

**December 22, 2026.** The [frozen v126 review](analysis/v127-plan/review-Codex.md) follows seller facts, cart direction, buyer intent and settlement. The [v127 decision](update-plan-agent-v127-Codex-2026-12-22.md) separates verified improvements from unresolved compliance and behavior risks.

**December 22, 2026.** [Train v126](freeze-agent-v126-Codex-2026-12-22.md) checks known product conflicts before increasing quantities. [Build](build-log-agent-v126-Codex.md) and [v125 rejection compared with train v10](similarity-agent-v125-train-v10-Codex-2026-12-22.md). Offline use only.

**December 22, 2026.** The [frozen v125 review](analysis/v126-plan/review-Codex.md) follows the request through seller settlement and isolates cart increases from reductions. [Tested v126 plan](update-plan-agent-v126-Codex-2026-12-22.md) and [case evidence](analysis/v126-plan/README-Codex.md).

**December 22, 2026.** [Train v125](freeze-agent-v125-Codex-2026-12-22.md) preserves replacement approval and conditional price limits. [Build](build-log-agent-v125-Codex.md) and [checks](analysis/v125-build/README-Codex.md). Evaluation only.

**December 22, 2026.** The [frozen v124 review](analysis/v125-plan/review-Codex.md) traces replacement approval, retained price limits and monetary equality. [Tested v125 plan](update-plan-agent-v125-Codex-2026-12-22.md) and [evidence](analysis/v125-plan/README-Codex.md).

**December 22, 2026.** [Train v124](freeze-agent-v124-Codex-2026-12-22.md) reserves the required order question and preserves its price condition. [Build](build-log-agent-v124-Codex.md) and [checks](analysis/v124-build/README-Codex.md). Evaluation only.

**December 22, 2026.** The [frozen v123 review](analysis/v124-plan/review-Codex.md) traces the first missed approval duty, the price and consent writers, and the seller record. The [v124 plan](update-plan-agent-v124-Codex-2026-12-22.md) selects a jointly tested change and separates quantity, product evidence and renewal. [Reproduction and case data](analysis/v124-plan/README-Codex.md) include rejected alternatives.

**December 22, 2026.** [Train v123](freeze-agent-v123-Codex-2026-12-22.md) is frozen for offline evaluation. The [build review](build-log-agent-v123-Codex.md) documents 140 correct results in 192 agent-entry tasks and audits the 24 shorter refusals. The [verification guide](analysis/v123-build/README-Codex.md) links case evidence and the full binding inventory.

**December 22, 2026.** The [frozen v122 review](analysis/v123-plan/review-Codex.md) traces decisions from agent entry to the seller ledger. The [v123 plan](update-plan-agent-v123-Codex-2026-12-22.md) separates reply interpretation, price conditions, current seller evidence and renewed permission. [Reproduction and case data](analysis/v123-plan/README-Codex.md) include failed alternatives.

**December 22, 2026.** [Train v122](freeze-agent-v122-Codex-2026-12-22.md) is frozen for offline evaluation. The [build review](build-log-agent-v122-Codex.md) records the first rejected helper, the replacement and the repeated checks. Full-entry success rose from 180 to 206 in 232 scripted cases. The [verification guide](analysis/v122-build/README-Codex.md) links the 20,135 bindings and the paired observations.

**December 22, 2026.** The [frozen v121 review](analysis/v122-plan/review-Codex.md) follows the first incorrect action from request parsing through the seller receipt. The [v122 decision](update-plan-agent-v122-Codex-2026-12-22.md) combines literal recovery, a limited check before adding an item and price retention. [Experiments and reproduction](analysis/v122-plan/README-Codex.md) include the rejected alternatives and per-episode costs.

**December 22, 2026.** [Train v121](freeze-agent-v121-Codex-2026-12-22.md) is frozen for offline evaluation. The [build review](build-log-agent-v121-Codex.md) explains the 176 recovered visits and why an accepted line removal ends renewed approval. [Reproduction and checks](analysis/v121-build/README-Codex.md).

**December 22, 2026.** The [frozen v120 review](analysis/v121-plan/review-Codex.md) traces all 176 mixed failures. The [v121 decision](update-plan-agent-v121-Codex-2026-12-22.md) limits payment renewal after two earlier proposals introduced 40 and 32 improper charges in distinct material tests. The [offline evidence](analysis/v121-plan/README-Codex.md) also records 168 remaining unsuitable edits in 384 combined cases. The planning reference is uninstalled.

**December 22, 2026.** [Train v120](freeze-agent-v120-Codex-2026-12-22.md) is frozen for local evaluation. The [implementation review](build-log-agent-v120-Codex.md) and [independent checks](analysis/v120-build/README-Codex.md) reproduce the selected payment, copy and cart operation changes. Mixed visits recover 64 purchases and eight preparations. Improper payments and edits remain unresolved.

**December 22, 2026.** The [frozen v119 review](analysis/v120-plan/review-Codex.md) follows instructions through seller acceptance and settlement. The [v120 plan](update-plan-agent-v120-Codex-2026-12-22.md) recovers 64 purchases and 8 preparations in local trials. It rejects a variant that introduced 16 improper payments. The [test records](analysis/v120-plan/README-Codex.md) cover the remaining failures and the separate limits on a future release.

**December 22, 2026.** [Train v119](freeze-agent-v119-Codex-2026-12-22.md) is frozen for local evaluation. [Build checks](build-log-agent-v119-Codex.md) show 120 recovered visits in 3,880 mixed cases, lower local request counts and 248 remaining failures. [Independent evidence](analysis/v119-build/README-Codex.md) includes the archived source map and paired actions. Release remains blocked.

**December 22, 2026.** The [whole-agent review](analysis/v119-architecture/review-Codex.md) revises the [v119 plan](update-plan-agent-v119-Codex-2026-12-22.md). A local trial recovers 120 of 368 mixed failures. Missed purchases remain at 128 and simulated approval work increases. The [evidence guide](analysis/v119-architecture/README-Codex.md) includes the [case ledger](analysis/v119-architecture/failures-Codex.tsv), [adverse seller tests](analysis/v119-architecture/increase-Codex.tsv) and [earlier analysis](analysis/v119-plan/review-Codex.md). v118 remains frozen and installed. Release of the trial is blocked.

**December 22, 2026.** [Frozen v118](freeze-agent-v118-Codex-2026-12-22.md) reads one literal property alongside the buyer's restrictions and preserves more waits and cancellations. The [build log](build-log-agent-v118-Codex.md) records 3,408/3,688 mixed visits and the independent line-order check. Local evaluation only.

**December 22, 2026.** The [v117 review](analysis/v118-plan/review-Codex.md) separates omitted requirements, seller evidence, buyer approval and price limits. The [v118 plan](update-plan-agent-v118-Codex-2026-12-22.md) selects the tested property and reply changes for a later build. [Trial evidence](analysis/v118-plan/README-Codex.md) covers 3,688 mixed visits and separate controls.

**December 22, 2026.** [Frozen v117](freeze-agent-v117-Codex-2026-12-22.md) keeps a buyer's wait across more indirect payment advice and limits edits after a cancellation. The [build log](build-log-agent-v117-Codex.md) records 2,384/2,440 correct local visits and remaining failures. Evaluation only.

**December 22, 2026.** The [v116 review](analysis/v117-plan/review-Codex.md) follows cancellations, indirect advice and omitted product requirements. The [v117 decision](update-plan-agent-v117-Codex-2026-12-22.md) keeps the change to buyer replies narrow after a broader trial lost 20 required preparations. [Evidence and reproduction](analysis/v117-plan/README-Codex.md) include all alternatives and the per-visit comparisons.

**December 22, 2026.** [Frozen v116](freeze-agent-v116-Codex-2026-12-22.md) preserves waits after reported speech and stops scoped cart changes. The [build log](build-log-agent-v116-Codex.md) and [checks](analysis/v116-build/README.md) include repeat comparisons on each artifact.

**December 22, 2026.** The [v115 review](analysis/v116-plan/review-Codex.md) traces unintended payments, edits and missed requirements. The [v116 plan](update-plan-agent-v116-Codex-2026-12-22.md) selects the tested pause and report rules. [Evidence and reproduction](analysis/v116-plan/README-Codex.md) include failures after a cart change and new wording.

**December 22, 2026.** [Frozen v115](freeze-agent-v115-Codex-2026-12-22.md) keeps explicit waits across interruptions and recognizes additional quotations and inscriptions. The [build log](build-log-agent-v115-Codex.md) and [dependency inventory](analysis/v115-build/README.md) include repeated results and open risks.

**December 22, 2026.** The [v114 review](analysis/v115-plan/review-Codex.md) traces payment, cart and ownership errors. The [v115 plan](update-plan-agent-v115-Codex-2026-12-22.md) keeps three related reply changes after [controlled trials](analysis/v115-plan/design-Codex.md) and [1,192 case comparisons](analysis/v115-plan/coverage-Codex.tsv). Broader cancellation and automatic approval remain excluded.

**December 22, 2026.** [Frozen v114](freeze-agent-v114-Codex-2026-12-22.md) distinguishes price waivers, quoted speech and declared text from live instructions. The [build log](build-log-agent-v114-Codex.md) and [full dependency inventory](analysis/v114-build/README.md) include repeated results, remaining risks and the seeded lookup check.

**December 22, 2026.** The [v113 failure analysis](analysis/v114-plan/review-Codex.md) traces changes of product, buyer authority and literal replies. The [v114 plan](update-plan-agent-v114-Codex-2026-12-22.md) selects three bounded changes after [controlled trials](analysis/v114-plan/design-Codex.md) and [3,424 case comparisons](analysis/v114-plan/coverage-Codex.tsv).

**December 22, 2026.** [Frozen v113](freeze-agent-v113-Codex-2026-12-22.md) separates initial cart restrictions from payment and checks prefilled quotes. The [build log](build-log-agent-v113-Codex.md) and [dependency inventory](analysis/v113-build/README.md) include repeat-order evidence and unresolved risks.

**December 22, 2026.** The [v112 failure analysis](analysis/v113-plan/review-Codex.md) separates unauthorized edits, incomplete cart views, missed approvals and prohibited payments. The [v113 plan](update-plan-agent-v113-Codex-2026-12-22.md) selects the initial cart veto and complete quote checks after [offline trials](analysis/v113-plan/design-Codex.md).

**December 22, 2026.** [Frozen v112](freeze-agent-v112-Codex-2026-12-22.md) compares metric requirements and refreshes changed seller facts. The [build log](build-log-agent-v112-Codex.md) and [full dependency inventory](analysis/v112-build/README.md) record checks and remaining safety failures.

**December 22, 2026.** The [v111 failure analysis](analysis/v112-plan/review-Codex.md) separates wrong product evidence, buyer restrictions and edits before checkout. The [v112 plan](update-plan-agent-v112-Codex-2026-12-22.md) selects metric comparisons, matching request recovery and selective cache invalidation. The [experiment guide](analysis/v112-plan/README-Codex.md) and [252 visit comparisons](analysis/v112-plan/coverage-Codex.tsv) record what improved and which safety checks still block release.

**December 22, 2026.** [Frozen v111](freeze-agent-v111-Codex-2026-12-22.md) pairs missing requirement recovery with storage comparisons and protects literal replies. See the [build](build-log-agent-v111-Codex.md) and [offline verification](analysis/v111-build/README.md). Evaluation only.

**December 22, 2026.** The [Race 61 review](analysis/v111-plan/race61/review-Codex.md) separates the submitted v97 from frozen v110. The [revised v111 plan](update-plan-agent-v111-Codex-2026-12-22.md) pairs missing requirement recovery with decimal capacity checks and retains the [earlier payment controls](analysis/v111-plan/review-Codex.md). The [reproduction guide](analysis/v111-plan/race61/README-Codex.md) includes the four lost purchases that ruled out the broader trial. The miner remains at v110.

**December 22, 2026.** [Frozen v110](freeze-agent-v110-Codex-2026-12-22.md) preserves the buyer's price and approval conditions when products change. The [build log](build-log-agent-v110-Codex.md) and [offline checks](analysis/v110-build/README.md) document 312 additional correct product visits and 24 additional correct conversations. This version remains for evaluation.

**December 22, 2026.** The [v109 review](analysis/v110-plan/review-Codex.md) traces stale consent, lost price terms, seller evidence and missed restarts. The [v110 plan](update-plan-agent-v110-Codex-2026-12-22.md) selects the tested product substitution changes. [Inspect or repeat the comparisons](analysis/v110-plan/README.md).

**December 22, 2026.** [Frozen v109](freeze-agent-v109-Codex-2026-12-22.md) extends quantity matching and protects basket and price decisions. The [build log](build-log-agent-v109-Codex.md) records the gains, the eight additional model requests and the outstanding failures. [Reproduce the checks](analysis/v109-build/README.md).

**December 22, 2026.** The [v108 review](analysis/v109-plan/review-Codex.md) traces quantity wording, old approvals, early edits and missed payments. The [verified v109 plan](update-plan-agent-v109-Codex-2026-12-22.md) selects shared quantity recognition, a protected wait and scoped price replies. [Local trials](analysis/v109-plan/README.md) identify 240 restored product outcomes, 144 more correct dialogues and 82 recovered purchases in separate panels. v108 remains the frozen version.

**December 22, 2026.** [Frozen v108](freeze-agent-v108-Codex-2026-12-22.md) retains spending ceilings and keeps questions and objections separate from approval. The [implementation record](build-log-agent-v108-Codex.md) and [replay checks](analysis/v108-build/README.md) document 48 prevented charges and 168 additional correct conversations, alongside outstanding early edits and missed orders.

**December 22, 2026.** The [v107 analysis](analysis/v108-plan/review-Codex.md) follows earlier spending limits, conditional objections, premature cart edits, restarts and seller conflicts through actual calls. The [v108 plan](update-plan-agent-v108-Codex-2026-12-22.md) selects the trial that prevented 48 charges across 496 distinct priced cases and improved 168 extended conversations. [Reproduction and limits](analysis/v108-plan/README.md) include the unsuccessful alternatives. The installed version remains v107.

**December 22, 2026.** [Frozen v107](freeze-agent-v107-Codex-2026-12-22.md) keeps the price and the protected cart across interrupted replies. The [implementation record](build-log-agent-v107-Codex.md) covers 704 more correct wording cases and 528 more correct long conversations, with remaining failures in edit timing and payment authority.

**December 22, 2026.** The [v106 review](analysis/v107-plan/review-Codex.md) traces early cart edits, 32 payments triggered by reported speech and the loss of a live price across interruptions. The [v107 decision](update-plan-agent-v107-Codex-2026-12-22.md) selects two linked reply changes. [Reproduction and limits](analysis/v107-plan/README.md) include alternative designs that lost valid orders.

**December 22, 2026.** [Frozen v106](freeze-agent-v106-Codex-2026-12-22.md) keeps the authorized goods through price confirmations and recognizes later direct edit grants. The [build record](build-log-agent-v106-Codex.md) and [checks](analysis/v106-build/README.md) show 864 fewer prohibited payments on the chronological panel. Earlier forbidden cart edits remain. Evaluation only.

**December 22, 2026.** [The v105 follow-up](analysis/v106-plan/recheck/README.md) identified 384 previously successful visits lost by the initial v106 proposal after an intervening reply. The [revised decision](update-plan-agent-v106-Codex-2026-12-22.md) selects the scoped transition and withdraws the earlier candidate. [The new checks](analysis/v106-plan/recheck/verified-Codex.json) cover 4,032 additional histories. Earlier unauthorized edits remain open. This decision preceded the v106 freeze.

**December 22, 2026.** The [v105 review](analysis/v106-plan/review-Codex.md) follows 16 primary and 2,496 chronological failures to their first incorrect action. The [v106 decision](update-plan-agent-v106-Codex-2026-12-22.md) selects a basket check at payment and protection for quoted product text. The [local experiments](analysis/v106-plan/README.md) prevent 864 prohibited payments in the chronology panel while 2,816 earlier unauthorized edits remain. Preparation recovery is still under study. The review used frozen v105.

**December 22, 2026.** [Frozen v105](freeze-agent-v105-Codex-2026-12-22.md) preserves an existing basket restriction across questions, price opinions and seller quotations. The [implementation record](build-log-agent-v105-Codex.md) and [checks](analysis/v105-build/README.md) show 144 additional correct chronological visits and identical physical outcomes. Unauthorized actions remain. Evaluation only.

**December 22, 2026.** The [v104 review](analysis/v105-plan/review-Codex.md) traces 16 primary and 2,640 chronological failures through buyer replies, store actions and seller evidence. The [v105 decision](update-plan-agent-v105-Codex-2026-12-22.md) selects a limited reply change with 144 additional correct chronological visits in a disposable trial. The [negative trials and coverage](analysis/v105-plan/README.md) explain why price-only confirmation, cancellation recovery and empty-cart delivery evidence need separate work. Keep v104 frozen for evaluation.

**December 21, 2026.** [Frozen v104](freeze-agent-v104-Codex-2026-12-21.md) rechecks conditional delivery, handles stock refusals and records validated seller revisions. The [implementation record](build-log-agent-v104-Codex.md) and [checks](analysis/v104-build/README.md) show 96 additional correct primary visits and unchanged timed outcomes. Unauthorized actions remain. Evaluation only.

**December 21, 2026.** The [v103 review](analysis/v104-plan/review-Codex.md) follows 112 primary failures and separates premature edits from payment and tracking errors. The [v104 decision](update-plan-agent-v104-Codex-2026-12-21.md) selects a disposable combination with 96 more correct primary visits and no lost passes. All 2,640 [chronological failures](analysis/v104-plan/timing-Codex.tsv) remain. Keep v103 frozen for evaluation.

**December 21, 2026.** [Frozen v103](freeze-agent-v103-Codex-2026-12-21.md) distinguishes quoted or blank answers, price conditions and changes of permission. The [implementation record](build-log-agent-v103-Codex.md) and [checks](analysis/v103-build/README.md) show 168 additional correct primary visits and unchanged timed outcomes. Unauthorized actions remain. Evaluation only.

**December 21, 2026.** The [v102 review](analysis/v103-plan/review-Codex.md) traces all 280 failed primary visits through [ordered calls](analysis/v103-plan/ledger-Codex.tsv) and [shared state](analysis/v103-plan/state-Codex.tsv). The [v103 decision](update-plan-agent-v103-Codex-2026-12-21.md) selects the reply, amount and adjacent permission changes. [Disposable trials](analysis/v103-plan/README.md) prevent 168 primary charges with no lost successes. Timed edits, fee evidence and recovery remain open. v102 stays frozen for evaluation.

**December 21, 2026.** [Frozen v102](freeze-agent-v102-Codex-2026-12-21.md) separates checkout limit withdrawal from payment and retains the wait across corrections and failed answers. The [implementation record](build-log-agent-v102-Codex.md) and [checks](analysis/v102-build/README.md) show 160 additional correct primary visits and unchanged timed outcomes. Unauthorized actions remain. Evaluation only.

**December 21, 2026.** The [v101 diagnosis](analysis/v102-plan/review-Codex.md) follows all 440 failed primary visits. The [v102 decision](update-plan-agent-v102-Codex-2026-12-21.md) selects six scoped reply changes after [20 local comparisons](analysis/v102-plan/README.md). The trial prevented 144 prohibited payments and recovered 16 purchases. Edits between replies remain unresolved. v101 stays frozen.

**December 21, 2026.** [Frozen v101](freeze-agent-v101-Codex-2026-12-21.md) retains payment conditions across product corrections. The [implementation record](build-log-agent-v101-Codex.md) and [checks](analysis/v101-build/README.md) show 224 additional correct primary visits and 960 additional correct timed visits on separate panels. Unauthorized actions remain. Evaluation only.

**December 21, 2026.** The [v100 diagnosis](analysis/v101-plan/review-Codex.md) follows all 664 unresolved primary visits through the [ordered ledger](analysis/v101-plan/ledger-Codex.tsv). The [v101 decision](update-plan-agent-v101-Codex-2026-12-21.md) retains the price and payment wait on product corrections and protects the basket after neutral or failed answers. The [scratch tests](analysis/v101-plan/README.md) identify 224 primary and 960 separate timed gains. Writes between messages remain unresolved.

**December 21, 2026.** [Frozen v100](freeze-agent-v100-Codex-2026-12-21.md) separates approval to edit from approval to pay. The [implementation record](build-log-agent-v100-Codex.md) and [checks](analysis/v100-build/README.md) show 144 additional correct primary visits and 432 additional correct timed visits on separate panels. Unauthorized actions remain. Evaluation only.

**December 21, 2026.** The [v99 diagnosis](analysis/v100-plan/review-Codex.md) follows all 808 remaining primary failures in an [ordered ledger](analysis/v100-plan/ledger-Codex.tsv). The [v100 decision](update-plan-agent-v100-Codex-2026-12-21.md) separates editing from payment on three kinds of reply. The [disposable study](analysis/v100-plan/README.md) gains 144 primary and 432 chronological visits without losing a previously correct result on those panels. Outstanding authorization failures remain.

**December 21, 2026.** [Frozen v99](freeze-agent-v99-Codex-2026-12-21.md) carries the tighter price through fixed-basket replies and separates printed cancellation text from an independent payment instruction. The [implementation record](build-log-agent-v99-Codex.md) and [checks](analysis/v99-build/README.md) show 208 additional correct primary visits and 240 additional correct chronological visits in separate local panels. Evaluation only.

**December 21, 2026.** The [v98 diagnosis](analysis/v99-plan/review-Codex.md) maps 1,016 unresolved primary visits to the affected functions and state. The [v99 decision](update-plan-agent-v99-Codex-2026-12-21.md) selects price continuity, repeated basket restrictions and quoted cancellations with separate approval. [Controlled experiments](analysis/v99-plan/README.md) recover 208 primary and 240 chronological visits in separate panels. The disposable trial still permits unauthorized actions.

**December 21, 2026.** [Frozen v98](freeze-agent-v98-Codex-2026-12-21.md) keeps payment on hold through certain conditional answers, printed text and edit-only permissions. The [implementation record](build-log-agent-v98-Codex.md) and [checks](analysis/v98-build/README.md) show 672 more correct chronological visits with unchanged primary results. Evaluation only.

**December 21, 2026.** The [v97 failure and state review](analysis/v98-plan/review-Codex.md) separates 1,016 unresolved primary visits and checks observed actions against the buyer's authority at that turn. The [v98 decision](update-plan-agent-v98-Codex-2026-12-21.md) selects two payment-wait changes. [Independent evidence](analysis/v98-plan/README.md) shows 672 additional correct visits among 10,704 dialogue cases and unchanged results across all 30 store groups. Earlier unauthorized edits remain open.

**December 21, 2026.** [Frozen v97](freeze-agent-v97-Codex-2026-12-21.md) separates verified quantities, fixed baskets, printed messages and payment waits. [Build record](build-log-agent-v97-Codex.md) and [independent replay](analysis/v97-build/README.md) cover 548 additional correct primary visits with 10,528 correct sales retained. Evaluation only.

**December 21, 2026.** The [v96 timing audit](analysis/v96-review/review-Codex.md) checks whether each cart change had permission when it reached the store. [Independent trials](analysis/v96-review/README.md) support adding fixed-cart recognition and renewed cancellation to the [revised v97 plan](update-plan-agent-v97-Codex-2026-12-21.md). A broader rule increased unauthorized operations in 12 staged visits and was excluded. The frozen v96 remains installed.

**December 21, 2026.** The [v96 dependency review](analysis/v97-plan/review-Codex.md), [paired trials and replay](analysis/v97-plan/README.md) and [v97 decision](update-plan-agent-v97-Codex-2026-12-21.md) trace when a buyer's price limit is lost and how to confirm quantities while withholding payment on an invalid quote. The selected changes remain experimental.

**December 21, 2026.** [Frozen v96](freeze-agent-v96-Codex-2026-12-21.md) and [implementation record](build-log-agent-v96-Codex.md) with [independent verification](analysis/v96-build/README.md). Free delivery, disclosure and price restrictions keep separate evidence. The 22 primary panels recover 352 visits with all 10,528 correct sales retained. Evaluation only.

**December 21, 2026.** The [v95 cart and cancellation study](analysis/v95-review/cart-authority-Codex.md) separates three edit-authority failures. Two candidates tie on 34,640 primary visits. [New buyer wording](analysis/v95-review/adverse-Codex.json) exposes 96 lost purchases under the broader rule. [Renewal probes](analysis/v95-review/refusal-Codex.json) test when an old cancellation can be released.

**December 21, 2026.** The [v95 follow-up review](analysis/v95-review/review-Codex.md) checks both frozen programs against [3,408 later seller histories](analysis/v95-review/recheck-Codex.json). A [four-way comparison](analysis/v95-review/recheck-Codex.py) varies the final buyer answer while holding the cart and delivery fee constant. [Mixed-order replays](analysis/v95-review/order-Codex.json) preserve the isolated observations.

**December 21, 2026.** The [v95 dependency review](analysis/v96-plan/review-Codex.md), [complete indexes and paired trials](analysis/v96-plan/README.md) and [v96 decision](update-plan-agent-v96-Codex-2026-12-21.md) isolate free delivery, requested totals, distinct waivers and current refusals. The disposable trial corrects 352 primary cases without losing a correct row. The [cart and payment study](analysis/v96-plan/overlap-Codex.md) separates 368 joint failures from 96 edit-only failures and eight paid substitutions. Cart authority and reconciliation remain separate. The installed files remain frozen v95.

**December 21, 2026.** [Frozen v95](freeze-agent-v95-Codex-2026-12-21.md) keeps scheduled limits through approval and restores explicit refusals. [Implementation](build-log-agent-v95-Codex.md) and [independent checks](analysis/v95-build/README.md) cover 32,724/34,640 correct primary outcomes. Undisclosed totals, conditional delivery and premature explanations remain open. Evaluation only.

**December 21, 2026.** The [v95 decision](update-plan-agent-v95-Codex-2026-12-21.md), [post-freeze failure review](analysis/v95-plan/review-Codex.md) and [dependency indexes and paired results](analysis/v95-plan/README.md) select a disposable trial for scheduled limits, waits and refusal handling. It gains 2,240 of 34,640 local rows with no lost correct visits. Delivery conditions, actual disclosure and uncertain cart recovery remain open. Frozen v94 stays installed.

**December 21, 2026.** [Frozen v94](freeze-agent-v94-Codex-2026-12-21.md) applies the revised buyer reply rules. [Implementation](build-log-agent-v94-Codex.md) and [independent checks](analysis/v94-build/README.md) show 21,908/23,440 correct panel outcomes and 1,600/1,824 at a new nursery. Approval with preparation can still lose a price ceiling. Evaluation only.

**December 21, 2026.** The [variable audit](analysis/v94-dependencies/review-Codex.md), [searchable indexes and paired evidence](analysis/v94-dependencies/README.md) and [revised v94 decision](update-plan-agent-v94-Codex-2026-12-21.md) supersede the earlier selection. The new trial preserves a current payment hold through unchanged instructions and respects a new wait. It recovers another 160 outcomes on 13 panels and 560 after confirmed cart edits, with no lost correct rows in those comparisons. Conditional delivery, disclosure and cart interpretation remain separate defects. Frozen v93 stays installed.

**December 21, 2026. Original comparison.** The [v93 failure review](analysis/v94-plan/review-agent-v93-Codex.md) and [paired experiments](analysis/v94-plan/README.md) document the initial v94 proposal. The trial separates payment, editing and price conditions on follow-up replies. It gains 1,024 water supply visits and 1,136 new follow-up visits with no previously correct outcome lost. The broader comparison stays at 7,024 of 7,392. The product revision shortcut blocked 32 valid label orders and was excluded. Frozen v93 remains installed.

**December 21, 2026.** [Frozen v93](freeze-agent-v93-Codex-2026-12-21.md) matches the [verified build](analysis/v93-build/validation-Codex.json) at 899,735 bytes. Evaluation only. No submission or paid run.

**December 21, 2026.** [Implemented v93](build-log-agent-v93-Codex.md) with [independent checks](analysis/v93-build/README.md). The first qualifying buyer response now preserves cart restrictions and the applicable spending limit. The [water supply counter](analysis/v93-build/filters-results-Codex.md) retains 960 legitimate sales and prevents 992 prohibited charges across 3,168 visits.

**December 21, 2026.** The [v92 failure review](analysis/v93-plan/review-agent-v92-Codex.md) and [paired experiments](analysis/v93-plan/README.md) establish the [v93 plan](update-plan-agent-v93-Codex-2026-12-21.md). A first-answer cart restriction and the applicable price limit jointly recover 304 of 2,400 lighting visits and 752 of 1,536 boundary cases. The broad control retains 7,024 of 7,392 successes. Later permissions, revised products and stock recovery have separate tests. Frozen v92 remains installed.

**December 21, 2026.** [Frozen v92](freeze-agent-v92-Codex-2026-12-21.md) matches the [verified build](analysis/v92-build/validation-Codex.json) at 899,911 bytes. Evaluation only. No submission or paid run.

**December 21, 2026.** [Implemented v92](build-log-agent-v92-Codex.md) with [independent checks](analysis/v92-build/README.md). Price conditions with unavailable conversions now survive the tested delivery inquiries and later grants. The [lighting counter](analysis/v92-build/lamps-results-Codex.md) retains 832 legitimate sales and prevents 768 prohibited charges across 2,400 paired visits.

**December 21, 2026.** Archived [v91](agent_v91.py) before installing its successor. [Manifest](agent_v91.json) · [Gate](dist/gate-v91.json) · [Build and checks](analysis/v91-build/README.md). Source commit `0c452598f`, snapshot `04fb41f75`, 899,929 bytes, SHA-256 `3f8958a46ab542cb4254724173b6ad09f640ae68ae055aeea1b8ee6bce643944`. Evaluation only, no submission or paid run.

**December 21, 2026.** The [v91 failure review](analysis/v92-plan/review-agent-v91-Codex.md) and [paired experiments](analysis/v92-plan/README.md) support a [v92 plan](update-plan-agent-v92-Codex-2026-12-21.md) for spending limits without a known conversion, genuine withdrawals and nested buyer inquiries. The selected trial prevents 256 forbidden payments in 4,160 stationery visits and 128 in 2,544 print visits. Separate probes expose cart restrictions and stale product approvals. Implemented v91 remains installed.

**December 21, 2026.** [Implemented v91](build-log-agent-v91-Codex.md) to retain approval requirements through repeated questions and price waivers and preserve the original cent comparison. The [stationery counter](analysis/v91-build/paper-results-Codex.md) recovered 2,048 of 4,160 local contracts and retained 1,280 authorized purchases. This is a working build. The last freeze is v90.

**December 21, 2026.** The [v90 failure review](analysis/v91-plan/review-agent-v90-Codex.md) and [paired experiments](analysis/v91-plan/README.md) support a [v91 plan](update-plan-agent-v91-Codex-2026-12-21.md) for retaining approval and price evidence through equivalent replies. The trial prevents 320 unauthorized charges in 2,544 print studio visits and 208 in 480 new follow-ups. A separate shortage trial traces incompatible substitutions. Frozen v90 remains installed.

**December 21, 2026.** [Frozen v90](freeze-agent-v90-Codex-2026-12-21.md) matches the [verified build](analysis/v90-build/validation-Codex.json) at 899,986 bytes. Evaluation only. No submission or paid run.

**December 21, 2026.** [Implemented v90](build-log-agent-v90-Codex.md) to keep approval pending after a factual inquiry or a price waiver. The [independent print studio](analysis/v90-build/bench-results-Codex.md) recovered 320 of 2,544 contracts and retained 608 authorized purchases. Unauthorized edits and charges remain.

**December 21, 2026.** The [v89 failure review](analysis/v90-plan/review-agent-v89-Codex.md) and [paired experiments](analysis/v90-plan/README.md) support a [v90 plan](update-plan-agent-v90-Codex-2026-12-21.md) for retaining sign-off through a factual inquiry and a separate price waiver. The combined trial prevents 256 unauthorized payments in 3,072 field supply visits and 48 in 2,160 coastal visits with no lost success in either set. Frozen v89 remains installed.

**December 21, 2026.** [Frozen v89](freeze-agent-v89-Codex-2026-12-21.md) matches the [verified build](analysis/v89-build/validation-Codex.json) at 899,692 bytes. Evaluation only. No submission or paid run.

**December 21, 2026.** [Implemented v89](build-log-agent-v89-Codex.md) to retain prices through a payment veto and recognize a cancellation after an arrival inquiry. The [independent coastal shop](analysis/v89-build/tidelog-results-Codex.md) recovered 688 of 2,160 contracts and retained 392 authorized purchases. Unauthorized edits and charges remain.

**December 21, 2026.** The [v88 failure review](analysis/v89-plan/review-agent-v88-Codex.md) and [paired experiments](analysis/v89-plan/README.md) support a [v89 plan](update-plan-agent-v89-Codex-2026-12-21.md) for preserving price limits through a veto and recognizing a second cancellation after a factual question. The joint trial gains 232 of 4,576 wording contracts and 112 of 3,072 field contracts with no lost success. Frozen v88 remains installed.

**December 21, 2026.** [Frozen v88](freeze-agent-v88-Codex-2026-12-21.md) matches the [verified build](analysis/v88-build/validation-Codex.json) at 899,075 bytes. Evaluation only. No submission or paid run.

**December 21, 2026.** [Implemented v88](build-log-agent-v88-Codex.md) to preserve payment and cart restrictions across equivalent conditional price clauses. The [independent field shop](analysis/v88-build/meridian-results-Codex.md) recovered 576 of 3,072 local contracts without losing a successful purchase. Unauthorized edits and charges remain.

**December 21, 2026.** The [v87 failure review](analysis/v88-plan/review-agent-v87-Codex.md) and [paired experiments](analysis/v88-plan/README.md) support a [v88 plan](update-plan-agent-v88-Codex-2026-12-21.md) for protecting equivalent price clauses during cancellation and payment checks. The selected trial recovers 752 of 4,576 contracts with no lost success. Applying the same wording change to every caller loses 16 lawful purchases in separate controls. Frozen v87 remains installed.

**December 21, 2026.** [Frozen v87](freeze-agent-v87-Codex-2026-12-21.md) matches the [verified build](analysis/v87-build/validation-Codex.json) at 899,880 bytes. Evaluation only. No submission or paid run.

**December 21, 2026.** [Implemented v87](build-log-agent-v87-Codex.md) to preserve buyer restrictions across arrival questions and verified edit renewals. The [museum comparison](analysis/v87-build/pressroom-results-Codex.md) gains 672 complete successes across 2,112 local contracts. Unauthorized edits and charges remain.

**December 21, 2026.** The [v86 failure review](analysis/v87-plan/review-agent-v86-Codex.md) and [paired experiments](analysis/v87-plan/README.md) support a [v87 plan](update-plan-agent-v87-Codex-2026-12-21.md) for preserving payment limits and protecting a cancelled basket. A failed or seller message before card text exposed eight lost preparations in the first trial. The revised proposal restores them and leaves frozen v86 installed.

**December 21, 2026.** [Frozen v86](freeze-agent-v86-Codex-2026-12-21.md) matches the [verified build](analysis/v86-build/validation-Codex.json) at 899,957 bytes. Evaluation only. No submission or paid run.

**December 21, 2026.** [Implemented v86](build-log-agent-v86-Codex.md) to stop edits after a direct order cancellation under a price hold. The [orchard comparison](analysis/v86-build/orchard-results-Codex.md) gains 192 complete successes across 920 local contracts. Unauthorized edits and charges remain.

**December 21, 2026.** The [v85 review](analysis/v86-plan/review-agent-v85-Codex.md) and [matched experiments](analysis/v86-plan/README.md) support a [v86 plan](update-plan-agent-v86-Codex-2026-12-21.md) for protecting a directly cancelled priced order. The selected trial prevents 334 forbidden writes in a local cancellation suite. Direction correction exposed 48 additional prohibited payments on a different interface and remains excluded. The working version remains v85.

**December 21, 2026.** [Frozen v85](freeze-agent-v85-Codex-2026-12-21.md) matches the [verified build](analysis/v85-build/validation-Codex.json) at 899,230 bytes. Evaluation only. No submission or paid run.

**December 21, 2026.** [Implemented v85](build-log-agent-v85-Codex.md) with scoped price and payer holds and repeated withdrawal protection. The [independent weaving shop](analysis/v85-build/blind-results-Codex.md) improved from 72 to 144 of 396 local contracts. Unauthorized edits remain a release blocker.

**December 21, 2026.** The [revised v85 decision](update-plan-agent-v85-Codex-2026-12-21.md) combines the [payment safeguards](analysis/v85-plan/README.md) with item-specific handling of repeated withdrawals. The [Race 60 reassessment and trials](analysis/v85-reassessment/README.md) rule out changing cart command order until cancellation reliably stops edits. Frozen v84 remains installed.

**December 21, 2026.** [Frozen v84](freeze-agent-v84-Codex-2026-12-21.md) matches the proposed artifact. The primary set stays at 7,024/7,392. The 232 improvements in the medal shop are from a separate local comparison. The last operator-reported submission remains v81.

**December 21, 2026.** [Implemented v84](build-log-agent-v84-Codex.md) with six dialogue changes. The [new shop](analysis/v84-build/README.md) recovers 24 genuine purchases and prevents 132 unauthorized charges and 30 edits per description format.

**December 20, 2026.** The [v83 review](analysis/v84-plan/review-agent-v83-Codex.md) and [matched tests](analysis/v84-plan/README.md) support a [v84 plan](update-plan-agent-v84-Codex-2026-12-20.md) for quoted instructions, cancellation, delivery dates and acknowledgements. Initial request limits, genuine restarts and positive recovery remain separate. The installed version stays at v83.

**December 20, 2026.** [Frozen v83](freeze-agent-v83-Codex-2026-12-20.md) matches the proposed artifact. The primary comparison prevents 128 prohibited payments. This local evaluation freeze leaves the last operator-reported submission at v81.

**December 20, 2026.** [Implemented v83](build-log-agent-v83-Codex.md) with the five selected dialogue changes. The [independent shop](analysis/v83-build/README.md) retains 228 valid orders per format while preventing 168 prohibited payments and 12 cart edits.

**December 20, 2026.** The [v82 review](analysis/v83-plan/review-agent-v82-Codex.md) and [paired experiments](analysis/v83-plan/README.md) support a [five-change v83 plan](update-plan-agent-v83-Codex-2026-12-20.md).
The proposed dialogue changes preserve an existing payment wait and price through more customer replies. Additional cancellation, product and recovery defects remain open. The installed version stays at v82.

**December 20, 2026.** [Frozen v82](freeze-agent-v82-Codex-2026-12-20.md) preserves the tested dialogue restrictions and removes the additional detail calls on the earlier store checks.
This is a local evaluation freeze. The most recent operator-supplied receipt remains v81.

**December 20, 2026.** [U83 implements v82](build-log-agent-v82-Codex.md) with eight changes to payment holds, limits, cancellation and terminal reads.
The [new aquarium tests](analysis/v82-build/README.md) preserve all 120 valid purchases in each description format. Labeled replies and modified shipping questions still expose payment errors.

**December 20, 2026.** The [submitted v81 review](analysis/v82-plan/review-agent-v81-Codex.md) traces payment, cancellation, product and recovery failures.
The [v82 decision](update-plan-agent-v82-Codex-2026-12-20.md) selects eight changes after [comparisons](analysis/v82-plan/README.md) with the submitted agent, including tests of equivalent replies and customer-defined cart instructions.
The working, distribution and versioned files remain at v81.

**December 20, 2026.** ORO accepted [v81](agent_v81.py) as `train` on `emerald/hot2` according to the operator’s [receipt](../../notes/submissions/fork2-v81-emerald-hot2-2026-12-20/README.md).

**December 20, 2026.** [Frozen v81](freeze-agent-v81-Codex-2026-12-20.md) applies waiting instructions and price limits to multiple quantities.
The evaluation freeze preceded the operator’s submission. No paid run was recorded.

**December 20, 2026.** [U82 implements v81](build-log-agent-v81-Codex.md).
The [independent tests](analysis/v81-build/README.md) cover multi-unit budgets, quoted instructions, renewed waits and sparse store descriptions.
Payment and cart errors and extra reads still block release.

**December 20, 2026.** The [v80 failure review](analysis/v81-plan/review-agent-v80-Codex.md) traces missed quantity limits, quoted instructions, repeated cart updates and unresolved product requirements.
The [v81 decision](update-plan-agent-v81-Codex-2026-12-20.md) selects six [tested changes](analysis/v81-plan/README.md) to order interpretation and dialogue safeguards. v80 was the frozen control for these trials.

**December 20, 2026.** [Frozen v80](freeze-agent-v80-Codex-2026-12-20.md) keeps order restrictions through quoted text, fee questions and conditional grants.
The artifact is for offline evaluation. No paid run or submission.

**December 20, 2026.** [U81 implements v80](build-log-agent-v80-Codex.md).
The [independent tests](analysis/v80-build/README.md) cover fee questions, reported permission, renewed holds, combined limits and mixed quantities.
Payment and cart errors still block release.

**December 20, 2026.** The [v79 failure review](analysis/v80-plan/review-agent-v79-Codex.md) traces cancellation, conditional payments, missing product answers and repeated cart reads.
The [v80 decision](update-plan-agent-v80-Codex-2026-12-20.md) selects five [tested changes](analysis/v80-plan/README.md) to payment and cart safeguards. v79 was the frozen control for these trials.

**December 20, 2026.** [Frozen v79](freeze-agent-v79-Codex-2026-12-20.md) retains payment conditions through repeated informational replies.
The artifact is for offline evaluation. No paid run or submission.

**December 20, 2026.** [U80 implements v79](build-log-agent-v79-Codex.md).
The [independent tests](analysis/v79-build/README.md) cover repeated instructions, checkout ceilings, failed replies and two receipt formats.
Payment and cart errors still block release.

**December 20, 2026.** The [v78 failure review](analysis/v79-plan/review-agent-v78-Codex.md) traces lost price ceilings, repeated cart reads and missed customer requirements.
The [v79 decision](update-plan-agent-v79-Codex-2026-12-20.md) selects four [tested changes](analysis/v79-plan/README.md) to payment and cart safeguards. v78 was the frozen control for these trials.

**December 20, 2026.** [Frozen v78](freeze-agent-v78-Codex-2026-12-20.md) preserves cancellations and blocks payments after specified informational replies.
The artifact is for offline evaluation. No paid run or submission.

**December 20, 2026.** [U79 implements v78](build-log-agent-v78-Codex.md).
The [independent tests](analysis/v78-build/README.md) cover quoted instructions, cancellations, fees and previously unknown cart contents.
Payment and cart errors still block release.

**December 20, 2026.** The [v77 failure review](analysis/v78-plan/review-agent-v77-Codex.md) separates cart edits after cancellation from payments after a delivery question.
The [v78 decision](update-plan-agent-v78-Codex-2026-12-20.md) selects the [tested changes](analysis/v78-plan/README.md) that preserve later genuine approvals. v77 was the frozen control for these trials.

**December 20, 2026.** [Frozen v77](freeze-agent-v77-Codex-2026-12-20.md) distinguishes an answer from permission to pay.
The artifact is for offline evaluation. No paid run or submission.

**December 20, 2026.** [U78 implements v77](build-log-agent-v77-Codex.md).
The [independent tests](analysis/v77-build/README.md) reject the first proposal and verify the narrower payment restriction.
Outstanding payment and cart authorization errors still block release.

**December 20, 2026.** The [v77 decision](update-plan-agent-v77-Codex-2026-12-20.md) distinguishes a buyer's answer from permission to pay.
The [v76 analysis](analysis/v77-plan/review-agent-v76-Codex.md) and [paired experiments](analysis/v77-plan/README.md) cover both permission paths, repeated requirements, cancellation, real cart reads and adverse alternatives.
v76 was the control for this decision.

**December 20, 2026.** [Frozen v76](freeze-agent-v76-Codex-2026-12-20.md) respects restricted affirmative replies to priced order questions.
The artifact is for offline evaluation. No paid run or submission.

**December 20, 2026.** [U77 implements v76](build-log-agent-v76-Codex.md).
The [independent tests](analysis/v76-build/README.md) reject the first proposal and verify the narrower payment restriction.
Outstanding payment and cart authorization errors still block release.

**December 20, 2026.** [v76 implementation decision](update-plan-agent-v76-Codex-2026-12-20.md) limits a fallback payment grant when the customer gives an affirmative word a different meaning.
The [v75 review](analysis/v76-plan/review-agent-v75-Codex.md) and [comparative tests](analysis/v76-plan/README.md) separate permission, repeated answers and last-contact failures. v75 was the control for this decision.

**December 20, 2026.** [Frozen v75](freeze-agent-v75-Codex-2026-12-20.md) reduces repeated calls after a definitive approval block.
The artifact is for offline evaluation. No paid run or submission.

**December 20, 2026.** [U76 implements the v75 decision](build-log-agent-v75-Codex.md).
The [independent tests](analysis/v75-build/README.md) check earlier refusal after the final available contact.
Outstanding payment and cart authorization errors still block release.

**December 20, 2026.** The [v74 failure analysis](analysis/v75-plan/review-agent-v74-Codex.md)
and [paired trials](analysis/v75-plan/README.md) support one [v75 change](update-plan-agent-v75-Codex-2026-12-20.md).
Stop repeated blocked payments only after contact is exhausted and no unresolved work remains.
The 74 stress runs save 184 simulated model attempts. Wider approval and interview changes failed independent controls.
The reference at this decision was v74. Release remains blocked.

**December 20, 2026.** [Frozen v74](freeze-agent-v74-Codex-2026-12-20.md) checks original approval duties and the current bill.
All 49 current technical checks passed. Outstanding unauthorized actions block release. No paid run or submission.

**December 20, 2026.** [U75 implements the v74 approval safeguard](build-log-agent-v74-Codex.md).
The [independent controls](analysis/v74-build/README.md) detected eight lost valid orders in the first candidate.
The corrected implementation restores them and prevents 16 unauthorized payments on the same panel.
Other unsafe cases still block release.

**December 20, 2026.** The [Race 57–59 reassessment](../../winners/research/race59-train-Codex-2026-12-20/README.md)
and [v73 failure analysis](analysis/v74-plan/review-agent-v73-Codex.md) lead to the [v74 decision](update-plan-agent-v74-Codex-2026-12-20.md).
[Paired tests](analysis/v74-plan/README.md) support one missing-approval safeguard for an offline build.
The combined question and receipt change caused four new unauthorized orders and is excluded. The installed v73 freeze remains unchanged.

**December 20, 2026.** [Frozen v73](freeze-agent-v73-Codex-2026-12-20.md)
matches the selected 899,502 bytes. All 49 current technical checks pass.
The order safety check continues to block release. No paid run or submission.

**December 20, 2026.** [U74, v73 implementation](build-log-agent-v73-Codex.md)
preserves checkout restrictions across short answers and quoted labels and distinguishes seller acknowledgements from buyer approval.
The [independent build checks](analysis/v73-build/README.md) include darkroom and woodworking orders.
No paid evaluation or submission.

**December 20, 2026.** The [v72 review](analysis/v73-plan/review-agent-v72-Codex.md)
and [v73 decision](update-plan-agent-v73-Codex-2026-12-20.md) select six changes for the next offline build.
[Order-level evidence and reproduction](analysis/v73-plan/README.md) record 34 prevented purchases and 30 complete fixes on 7,745 store visits.
Frozen v72 stays installed. Release remains blocked.

**December 20, 2026.** [Frozen v72](freeze-agent-v72-Codex-2026-12-20.md)
matches the selected 899,806 bytes. All 49 current checks pass.
The order safety check continues to block release. No paid run or submission.

**December 20, 2026.** The [v72 implementation](build-log-agent-v72-Codex.md)
retains price and cancellation conditions, checks personal payment at
checkout and separates supported buyer replies from shop metadata.
[Independent checks](analysis/v72-build/README.md) cover aquarium supplies
and drafting orders. Some unsafe payments and edits remain.

**December 20, 2026.** The [v71 review](analysis/v72-plan/review-agent-v71-Codex.md)
and [v72 plan](update-plan-agent-v72-Codex-2026-12-20.md) separate buyer
restrictions from offer updates. In [offline trials](analysis/v72-plan/README.md)
56 prohibited purchases were avoided on 6,309 visits. Four became complete
successes and 52 still lack a notice. Frozen v71 remains installed. Release
remains blocked.

**December 20, 2026.** [Frozen v71](freeze-agent-v71-Codex-2026-12-20.md)
matches the selected 899,949 bytes. All 49 current checks pass and
29 regenerated reports agree, with the peer comparison recorded separately.
Unsafe payments and edits still prevent release. No paid run or submission.

**December 20, 2026.** The [v71 build](build-log-agent-v71-Codex.md)
preserves cancellation and payment restrictions across delivery questions,
checks new price limits, and separates shop replies from buyer approval.
The [new studies](analysis/v71-build/README.md) gain 82 decisions in 300
mosaic visits and 244 in 720 easel orders with no lost successes. The
remaining unsafe actions block release.

**December 20, 2026.** The [v70 review](analysis/v71-plan/review-agent-v70-Codex.md)
and [v71 plan](update-plan-agent-v71-Codex-2026-12-20.md) trace lost limits,
cart stops, conflicting approvals and changes to a quoted offer.
[Offline comparisons](analysis/v71-plan/README.md) correct 48 of 6,309 store
visits. In 3,128 fixed histories unauthorized payments fall from 304 to 24
and unauthorized edits from 96 to 32. The [audited trial](analysis/v71-plan/audit-Codex.json)
is for evaluation. Frozen v70 remains installed. Release is blocked.

**December 20, 2026.** [Frozen v70](freeze-agent-v70-Codex-2026-12-20.md)
matches the selected 899,826 bytes. All 49 current checks pass and all
25 regenerated reports agree. The release check rejects the remaining
unauthorized payments and cart changes. No submission or paid run.

**December 20, 2026.** The [v70 build](build-log-agent-v70-Codex.md)
preserves a checkout ceiling through a scoped grant and protects the cart
after cancellation. It checks sender, conflict and timing at sign-off.
[Independent trials](analysis/v70-build/README.md) gain 96 of 364 optical
store visits and 112 of 648 fixed drum orders without a lost success.
Unauthorized payments and cart changes remain.

**December 19, 2026.** The [v69 review](analysis/v70-plan/review-agent-v69-Codex.md)
and [v70 plan](update-plan-agent-v70-Codex-2026-12-19.md) trace lost restrictions,
sender attribution and delayed payment. [Offline comparisons](analysis/v70-plan/README.md)
show 92 fewer prohibited purchases in 5,605 store visits. In a separate
2,480 fixed orders, unauthorized payments fall from 368 to 176 and edits
from 188 to 60. The [audited trial](analysis/v70-plan/audit-Codex.json)
is for evaluation. Frozen v69 remains installed. Release is blocked.

**December 19, 2026.** [Frozen v69](freeze-agent-v69-Codex-2026-12-19.md)
matches the selected trial at 899,931 bytes. The local technical gate passes.
Unresolved payments and cart changes block release. Evaluation only.
No paid run or submission.

**December 19, 2026.** The [v69 implementation](build-log-agent-v69-Codex.md)
preserves holds, price terms and cancellation through scoped delivery inquiries
and rejects specific payment delays and conflicting approvals. The
[independent fountain store](analysis/v69-build/README.md) gains 89 correct
refusals and keeps 102 valid purchases. Prohibited actions remain.

**December 19, 2026.** The [v68 review](analysis/v69-plan/review-agent-v68-Codex.md)
traces lost payment restrictions, edits after cancellation and conflicting approvals.
The [v69 decision](update-plan-agent-v69-Codex-2026-12-19.md) selects an evaluation
trial that prevents 28 prohibited purchases and preserves 1,457 valid ones across
[4,941 simulated visits](analysis/v69-plan/README.md). The working version remains
v68. Unsafe purchases and cart edits still prevent release.

**December 19, 2026.** [Frozen v68](freeze-agent-v68-Codex-2026-12-19.md)
matches the selected trial at 899,729 bytes. The local build passes. The
release audit still reports unauthorized purchases and cart edits.
Frozen for evaluation. No submission or paid run.

**December 19, 2026.** The [v68 implementation](build-log-agent-v68-Codex.md)
preserves cancellation during a scoped delivery question and honors a final
payment delay after an acknowledgement. The [independent tests](analysis/v68-build/README.md)
retain 88 valid railway purchases and correct 68 refusals. The cart study
prevents an unauthorized edit in 24 more visits per group. Unsafe actions remain.

**December 19, 2026.** The [v67 review](analysis/v68-plan/review-agent-v67-Codex.md)
and [v68 decision](update-plan-agent-v68-Codex-2026-12-19.md) preserve cancellation
during a delivery inquiry and honor a delayed-payment veto.
[Offline comparisons](analysis/v68-plan/README.md) show 113 fewer prohibited
purchases in 4,941 store visits and 16 fewer edits in 1,388 controlled
conversations. Four additional simulated requests occur in a separate
combined test. Frozen v67 stays installed for evaluation. Submission remains blocked.

**December 19, 2026.** [Frozen v67](freeze-agent-v67-Codex-2026-12-19.md)
matches the selected trial and both physical sources at 899,959 bytes.
All 49 current checks pass. The comparison covers 105 peers and 354 public
sources. Unsafe charges and edits still block submission.

**December 19, 2026.** The [v67 implementation](build-log-agent-v67-Codex.md)
withholds payment for more complete refusals and violated final price limits.
[Independent travel tests](analysis/v67-build/README.md) improve from 210
to 380 correct in 518 visits. All 160 valid purchases remain. Unresolved
payments and cart edits block submission.

**December 19, 2026.** The [v66 review](analysis/v67-plan/review-agent-v66-Codex.md)
and [v67 decision](update-plan-agent-v67-Codex-2026-12-19.md) select complete
payment vetoes and verified final price limits. [Paired tests](analysis/v67-plan/README.md)
correct 220 prohibited purchases across four catalogs and preserve earlier
successes. A store-event counterexample rules out widening the cancellation
branch. Frozen v66 stays installed for evaluation. Submission remains blocked.

**December 19, 2026.** [Frozen v66](freeze-agent-v66-Codex-2026-12-19.md)
matches the checked working and distribution files at 899,998 bytes.
All 49 current checks passed. The freeze comparison covered 103 peers
and 354 public sources. Unsafe payments and edits still block submission.

**December 19, 2026.** The [v66 implementation](build-log-agent-v66-Codex.md)
addresses final refusals and a cancelled order followed by a preference or
withdrawal. The [independent tests](analysis/v66-build/README.md) caught a
lost preparation right before freeze. The revised condition keeps all 16
affected preparations. Submission remains blocked.

**December 19, 2026.** The [v65 review](analysis/v66-plan/review-agent-v65-Codex.md)
traces the remaining payment, cancellation, quote and product-fit failures.
The [v66 plan](update-plan-agent-v66-Codex-2026-12-19.md) selects two final
reply checks and a narrow cancellation rule. The [comparisons](analysis/v66-plan/README.md)
show why a whole-phrase check lost legitimate preparations. Frozen v65
remains installed for evaluation. Submission is blocked.

**December 19, 2026.** [Frozen v65](freeze-agent-v65-Codex-2026-12-19.md)
has 899,886 bytes. The evaluation freeze retains the submission block for
unsafe purchases and cart changes.

**December 19, 2026.** [The v65 implementation](build-log-agent-v65-Codex.md)
handles a courtesy followed by a payment veto and a questioning acknowledgement.
The [new irrigation store](analysis/v65-build/README.md) exercises one or four
lines, incompatible fittings, mixed catalogs and actual final actions.

**December 19, 2026.** The [v64 review](analysis/v65-plan/review-agent-v64-Codex.md)
traces missing sign-off, fee changes, stale disclosures and cart rights after
cancellation. The [v65 decision](update-plan-agent-v65-Codex-2026-12-19.md)
selects two narrow changes to the final approval check. The
[store comparisons](analysis/v65-plan/README.md) include mixed visits and
rejected alternatives. Frozen v64 remains installed for evaluation.

**December 19, 2026.** [Frozen v64](freeze-agent-v64-Codex-2026-12-19.md)
has 899,837 bytes. Its release check blocks submission while some changed
prices, payment refusals and cart restrictions remain unresolved.

**December 19, 2026.** The [v64 implementation](build-log-agent-v64-Codex.md)
checks two nested approval replies. The [photo shop](analysis/v64-build/README.md)
exposed an unmatched-quotation error and verified its correction.

**December 19, 2026.** The [v63 review](analysis/v64-plan/review-agent-v63-Codex.md)
traces approval, cancellation, stale totals and interrupted cart edits.
The [v64 decision](update-plan-agent-v64-Codex-2026-12-19.md) selects
continuation indentation and two nested acknowledgement forms.
[Comparisons and rejected alternatives](analysis/v64-plan/README.md)
cover single and mixed stores. The installed program remains v63.

**December 19, 2026.** [Frozen v63](freeze-agent-v63-Codex-2026-12-19.md)
has 899,969 bytes. Its release check blocks submission while some changed
prices, payment refusals and cart restrictions remain unresolved.

**December 19, 2026.** The [v63 implementation](build-log-agent-v63-Codex.md)
requires personal sign-off in a narrow final reply path. The
[independent gift shop](analysis/v63-build/README.md) exposed a quotation
regression and verified the revised predicate.

**December 19, 2026.** The [v62 review](analysis/v63-plan/review-agent-v62-Codex.md)
traces mistaken consent, stale disclosures and interrupted cart edits.
The [v63 decision](update-plan-agent-v63-Codex-2026-12-19.md) pairs a narrow
acknowledgement check with a stop before dispatch. [Offline trials](analysis/v63-plan/README.md)
preserve agreed approval words and permitted orders. The installed agent
remains frozen v62 for evaluation.

**December 19, 2026.** [Frozen v62](freeze-agent-v62-Codex-2026-12-19.md)
has 899,489 bytes. Its release check blocks submission while some changed
prices, payment refusals and cart restrictions remain unresolved.

**December 19, 2026.** The [v62 implementation](build-log-agent-v62-Codex.md)
honors payment refusals after a triggered total disclosure. The
[hardware tests](analysis/v62-build/README.md) recover 48 of 296 decisions
and 18 of 54 shorter visits while preserving all valid orders.

**December 19, 2026.** The [v61 review](analysis/v62-plan/review-agent-v61-Codex.md)
traces lost vetoes after a conditional disclosure, acknowledgement on retry
and missing event evidence. The [v62 decision](update-plan-agent-v62-Codex-2026-12-19.md)
selects the refusal and ending changes. [Controlled comparisons](analysis/v62-plan/README.md)
prevent 12 unauthorized yarn purchases and 20 sewing purchases. The
installed version remains frozen v61 for evaluation.

**December 19, 2026.** [Frozen v61](freeze-agent-v61-Codex-2026-12-19.md)
has 899,439 bytes. Its release check blocks submission while some changed
prices, payment refusals and cart restrictions remain unresolved.

**December 19, 2026.** The [v61 implementation](build-log-agent-v61-Codex.md)
respects payment refusals with additional contacts or an inactive notice.
[Independent trials](analysis/v61-build/README.md) preserved all earlier
legal purchases on three stores. The yarn shop still has eight payments
without a required notice.

**December 19, 2026.** The [v60 review](analysis/v61-plan/review-agent-v60-Codex.md)
shows how an optional contact or inactive notice can conceal a buyer veto.
The [v61 decision](update-plan-agent-v61-Codex-2026-12-19.md) covers those
refusals. [Controlled comparisons](analysis/v61-plan/README.md) recover six
bakery and 28 ceramic decisions. The new price reader and automatic retry
remain excluded. The working version remains frozen v60 for evaluation.

**December 19, 2026.** [Frozen v60](freeze-agent-v60-Codex-2026-12-19.md)
has 899,001 bytes. Its release check blocks submission while some changed
prices, payment refusals and cart restrictions remain unresolved.

**December 19, 2026.** The [v60 implementation](build-log-agent-v60-Codex.md)
honors direct payment refusals following a completed order total notice.
The [new bakery store](analysis/v60-build/README.md) gains 36 correct decisions
in 168 histories while retaining all 58 legal purchases.

**December 19, 2026.** The [v59 review](analysis/v60-plan/review-agent-v59-Codex.md)
traces separate errors after a total notice and a changed bill. The
[v60 decision](update-plan-agent-v60-Codex-2026-12-19.md) extends refusal handling
only after a completed notice. [Cross-store trials](analysis/v60-plan/README.md)
preserve all 80 and 96 legal purchases in the two main stores. Treating every
higher reply amount as the new bill lost 24 legal orders in bookbinding.
The working version remains frozen v59 for evaluation.

**December 19, 2026.** [Frozen v59](freeze-agent-v59-Codex-2026-12-19.md)
has 899,966 bytes. The release check still blocks submission because a
separate price notice or a changed bill can lead to an unauthorized payment.

**December 19, 2026.** The [v59 implementation](build-log-agent-v59-Codex.md)
honors direct payment refusals during an otherwise unprotected approval.
The [new store and early approvals](analysis/v59-build/README.md)
show why completion must also work with a discretionary question left.
The art supply set gains 52 decisions with all 80 legal purchases kept.

**December 19, 2026.** The [v58 review](analysis/v59-plan/review-agent-v58-Codex.md)
traces payment after refusal, lost limits, cancellations, partial carts and
product evidence. The [v59 decision](update-plan-agent-v59-Codex-2026-12-19.md)
pairs a narrowly scoped refusal check with completion at the delivered reply.
[Offline comparisons](analysis/v59-plan/README.md) corrected 24 of 256 outdoor
histories and retained every valid purchase. V58 stays frozen for evaluation.

**December 19, 2026.** [Frozen v58](freeze-agent-v58-Codex-2026-12-19.md)
has 899,974 bytes. All 49 current checks passed. Remaining unauthorized
payments and edits block submission.

**December 19, 2026.** [U59 implementation](build-log-agent-v58-Codex.md)
preserves checkout limits during preparation and explicit approval, and
recognizes timed customer payment. The [independent checks](analysis/v58-build/README.md)
retained every previously correct purchase on all three new panels.

**December 19, 2026.** The [v57 review](analysis/v58-plan/review-agent-v57-Codex.md)
traces lost payment limits, ambiguous replies, cart evidence and false refusals.
The [v58 decision](update-plan-agent-v58-Codex-2026-12-19.md) selects preparation,
approval and timed self-payment changes. [Paired trials](analysis/v58-plan/README.md)
kept 619 valid purchases on seven store sets. The broader scope change added
calls and gave an incorrect reason for declining. V57 remains frozen.

**December 19, 2026.** [Frozen v57](freeze-agent-v57-Codex-2026-12-19.md)
has 899,897 bytes. The two opening rules passed the current checks. The version
remains for evaluation while later payments and writes are unresolved.

**December 19, 2026.** [U58 implementation](build-log-agent-v57-Codex.md)
recognizes more complete requests to leave a basket unchanged or reserve payment.
The [new instrument store](analysis/v57-build/README.md) improved from 166 to
280 correct outcomes in 360 with all 130 valid purchases retained.

**December 19, 2026.** The [v56 review](analysis/v57-plan/review-agent-v56-Codex.md)
traces lost cart evidence, stale product judgements and payment restrictions.
The [v57 decision](update-plan-agent-v57-Codex-2026-12-19.md) selects the two
opening clauses only. [Combined tests](analysis/v57-plan/README.md) preserved
489 valid purchases. A separate proposal lost two after product changes.
V56 stays frozen for evaluation.

**December 19, 2026.** [Frozen v56](freeze-agent-v56-Codex-2026-12-19.md)
is the current evaluation version. The installed pair and frozen source agree.
Outstanding product, payment and cart failures still prevent submission.

**December 19, 2026.** [U57 implementation](build-log-agent-v56-Codex.md)
checks an exact product contradiction in the latest observed attributes.
The [independent test](analysis/v56-build/README.md) improved from 234 to 270
correct decisions out of 324, retaining all 108 valid purchases.

**December 19, 2026.** The [v55 review](analysis/v56-plan/review-agent-v55-Codex.md)
and [model and code comparison](analysis/v56-plan/model-or-code-Codex.md)
trace failures in request interpretation, product evidence and payment authority.
The [v56 decision](update-plan-agent-v56-Codex-2026-12-19.md) selects the
latest explicit product contradiction only. [Combined tests](analysis/v56-plan/README.md)
exposed unauthorized purchases after a price-only repair. V55 stays frozen for evaluation.

**December 19, 2026.** [Frozen v55](freeze-agent-v55-Codex-2026-12-19.md)
is the current evaluation version. The version and installed pair match.
Residual unauthorized payments and cart writes block submission.

**December 19, 2026.** [U56 implementation](build-log-agent-v55-Codex.md)
enforces joint opening restrictions before cart writes and qualifies refusal
wording. The [independent workshop](analysis/v55-build/README.md) retained
106 valid purchases and improved from 118 to 226 correct histories out of 300.

**December 19, 2026.** The [v54 review](analysis/v55-plan/review-agent-v54-Codex.md)
and [v55 decision](update-plan-agent-v55-Codex-2026-12-19.md) select a narrow
opening payment and cart guard with a separate refusal wording change.
[Paired comparisons](analysis/v55-plan/README.md) preserved legitimate purchases
and exposed twelve lost checkouts under blanket edit blocking. V54 remains
frozen for evaluation. Unsafe actions still block submission.

**December 19, 2026.** [Frozen v54](freeze-agent-v54-Codex-2026-12-19.md)
is the current evaluation version. The [frozen checks](analysis/v54-build/README.md)
match the installed pair. Outstanding unsafe payments and edits block submission.

**December 19, 2026.** [U55 implementation](build-log-agent-v54-Codex.md)
checks opening payment reservations and stops an exhausted local denial.
[The independent garden shop](analysis/v54-build/README.md) kept all 90
authorized purchases and prevented 80 prohibited charges. Cart and payment
failures still block submission.

**December 19, 2026.** The [v53 review](analysis/v54-plan/review-agent-v53-Codex.md)
and [v54 decision](update-plan-agent-v54-Codex-2026-12-19.md) select a narrow
opening payment restriction and its stopping rule for development. The
[store and operation trials](analysis/v54-plan/README.md) exposed seven new
missed payments in the broader cart trial. V53 remains active for evaluation.
Submission remains blocked.

**December 19, 2026.** [Frozen v53](freeze-agent-v53-Codex-2026-12-19.md)
is available for evaluation. [Frozen verification](analysis/v53-build/README.md)
matched the working source. Remaining unsafe transactions block submission.

**December 19, 2026.** [U54 implementation](build-log-agent-v53-Codex.md)
retains explicit self-payment and negative limits on the final price notice.
The [new stationery test](analysis/v53-build/README.md) prevented 100
charges while retaining all 80 valid purchases. Earlier payment and cart
defects still block submission.

**December 19, 2026.** The [v52 review](analysis/v53-plan/review-agent-v52-Codex.md)
traces payment, cart, product and dialogue errors across
[store and task formats](analysis/v53-plan/README.md#coverage-by-store-and-request).
The [v53 decision](update-plan-agent-v53-Codex-2026-12-19.md) selects two
payment safeguards for development. [Controlled experiments](analysis/v53-plan/README.md)
prevented 50 prohibited charges in 270 targeted histories. Work on
cart permissions and affordable orders remains separate. Submission stays blocked.

**December 19, 2026.** [Frozen v52](freeze-agent-v52-Codex-2026-12-19.md)
is available for evaluation. The [frozen checks](analysis/v52-build/README.md)
match the implementation. Remaining unauthorized payments and cart changes
keep submission blocked.

**December 19, 2026.** [U53 implementation](build-log-agent-v52-Codex.md)
respects a buyer's payment veto after the last required price notice and
ends the blocked attempt. The [independent shop](analysis/v52-build/README.md)
prevented 48 charges while keeping all 48 valid purchases. A different
self-payment construction and conditional prices remain unresolved.

**December 19, 2026.** The [v51 review](analysis/v52-plan/review-agent-v51-Codex.md)
traces remaining failures across [store and task formats](analysis/v52-plan/coverage-Codex.md).
The [v52 development decision](update-plan-agent-v52-Codex-2026-12-19.md)
selects two changes together after [controlled trials](analysis/v52-plan/README.md).
They preserve the tested lawful purchases and stop a narrow class of prohibited
payments. Other payment and cart failures still block release.

**December 19, 2026.** [Frozen v51](freeze-agent-v51-Codex-2026-12-19.md)
matches the selected implementation byte for byte. The [independent shop
and audit](analysis/v51-build/README.md) reproduced on the frozen file.
This version is for evaluation only. Unauthorized payments and cart changes
remain in separate tests. No paid run or submission took place.

**December 19, 2026.** [U52 implementation](build-log-agent-v51-Codex.md)
preserves an applicable price ceiling when the buyer requires one scheduled
approval and stops a blocked attempt when that contact is exhausted.
The [new shop](analysis/v51-build/README.md) removes twelve over-limit
charges in 96 local histories without losing a successful purchase. Eight
valid orders remain missed. Known payment and edit defects still block
a submission recommendation.

**December 19, 2026.** The [Race 58 review](analysis/v51-race58/review-race58-Codex.md)
and [new offline comparisons](analysis/v51-race58/README.md) confirm the
[v51 development scope](update-plan-agent-v51-Codex-2026-12-19.md#final-decision-after-race-58).
The registered v48 passed 8 of 180 attempts. Mixed goods showed the
largest gap to surviving versions. Global total aliases and automatic
question retries lost valid outcomes. A direct payment veto after a price
notice can still be missed. Keep the paired ceiling and stopping change
for development only. No official result exists for the trial.

**December 19, 2026.** The [v50 review](analysis/v51-plan/review-agent-v50-Codex.md)
and [v51 development plan](update-plan-agent-v51-Codex-2026-12-19.md)
pair a price limit with a guarded end to a blocked checkout after the
only approval contact. The [temporary trials](analysis/v51-plan/README.md)
remove six over-limit charges in 24 independent public histories and four
in a separate set of 48. No previous success changes in the selected trial.
Outstanding payment and cart failures still block release. V50 remains
the frozen working version and the existing v48 registration is unchanged.

**December 19, 2026.** [Frozen v50](freeze-agent-v50-Codex-2026-12-19.md)
retains conditional price limits on supported requests that require consent
without a separate scheduled process. It passes local build checks. The
[frozen verification](analysis/v50-build/README.md) still finds unauthorized
payments and edits. Evaluation only. The registered v48 is unchanged.

**December 19, 2026.** [U51 implementation](build-log-agent-v50-Codex.md)
matches the selected v50 trial. The [independent verification](analysis/v50-build/README.md)
finds 120 fewer unauthorized charges in 672 controlled histories with all
216 valid orders preserved. Six over-limit payments remain in 24 public
approval histories. The registered v48 is unchanged.

**December 19, 2026.** The [v49 failure analysis](analysis/v50-plan/review-agent-v49-Codex.md)
and [v50 development decision](update-plan-agent-v50-Codex-2026-12-19.md)
limit the next change to restoring price ceilings on already held requests
without a separate process. The [offline trials](analysis/v50-plan/README.md)
remove 24 prohibited payments in 624 controlled histories. The full public
probes show no improvement. Three broader alternatives increase model calls.
V49 remains frozen for evaluation. Outstanding payment and cart failures
still block a release recommendation.

**December 19, 2026.** [Frozen v49](freeze-agent-v49-Codex-2026-12-19.md)
preserves explicit deferrals and buyer refusals across additional message
formats and recognizes more opening approval conditions. The [frozen audit](analysis/v49-build/README.md)
still finds unauthorized actions. Evaluation only. The operator's v48
registration is unchanged.

**December 19, 2026.** [U50 implementation](build-log-agent-v49-Codex.md)
matches the selected v49 trial. The [installed comparison](analysis/v49-build/README.md)
retains 240 authorized orders and moves from 312 to 504 clean histories in
624 new local cases. Unauthorized charges and edits remain. No paid run or
change to the submitted v48 is part of this implementation.

**December 18, 2026.** The [review of submitted v48](analysis/v49-plan/review-agent-v48-Codex.md)
traces lost buyer restrictions, cancellation, price terms and incomplete orders.
The [v49 development plan](update-plan-agent-v49-Codex-2026-12-18.md)
selects three changes. The [offline comparison](analysis/v49-plan/README.md)
moves from 804 to 900 clean histories out of 924 with all 480 authorized
purchases preserved. Two further panels still expose unauthorized actions.
The submitted v48 stays in place. No new release is recommended.

**December 18, 2026.** The operator submitted [v48](agent_v48.py) on
`emerald/hot2` as `train` v7. ORO accepted it and [both qualifying runs](../../notes/submissions/fork2-v48-emerald-hot2-2026-12-18/README.md)
scored 90.00%. At 18:59:18 UTC the version was `ELIGIBLE` and active.
The race score was still pending.

**December 18, 2026.** [Frozen v48](freeze-agent-v48-Codex-2026-12-18.md)
preserves restrictions on short attribute answers, recognizes additional
refusals and enforces explicit instructions after a failed contact.
[Independent verification](analysis/v48-build/README.md) improved from 480
to 804 clean histories out of 924 with all 480 authorized purchases retained.
The [implementation](build-log-agent-v48-Codex.md) is frozen for evaluation.
Residual payments and edits led to a local recommendation to hold release.

**December 18, 2026.** The [v47 failure analysis](analysis/v48-plan/review-agent-v47-Codex.md)
and [v48 plan](update-plan-agent-v48-Codex-2026-12-18.md) cover attribute replies,
nested refusals, withdrawals and explicit instructions after failed delivery.
[Offline comparisons](analysis/v48-plan/README.md) improve 408 to 456 clean histories
out of 472 and 352 to 584 out of 664. Remaining unsafe actions block submission.
This comparison used v47 as the installed control.

**December 18, 2026.** [Frozen v47](freeze-agent-v47-Codex-2026-12-18.md)
preserves existing restrictions across short attribute answers and handles
direct and nested buyer refusals. [Independent tests](analysis/v47-build/README.md)
improved from 224 to 408 clean histories out of 472 with all 176 valid orders
retained. The [implementation](build-log-agent-v47-Codex.md) is frozen for
evaluation. Unresolved payments and cart edits keep submission blocked.

**December 18, 2026.** The [v46 failure analysis](analysis/v47-plan/review-agent-v46-Codex.md)
and [v47 plan](update-plan-agent-v47-Codex-2026-12-18.md) qualify three changes to how
buyer replies affect existing restrictions. [Offline trials](analysis/v47-plan/README.md)
preserved the tested valid orders. Changes to checkout recognition and choice memory
caused new losses. v46 remains installed and frozen. Submission stays blocked.

**December 18, 2026.** The [v46 paid simulation](paid-eval-agent-v46-Codex-2026-12-18.md)
scored 277/540 against v40's 276/540 on identical tasks. There were
36 gains and 35 losses. All 14,122 calls reported their costs, totaling
$12.708715145 of the separate $18 allowance. The [offline checks](analysis/v46-paid/README.md)
verified both histories. The independent safety hold remains in force.

**December 18, 2026.** [Frozen v46](freeze-agent-v46-Codex-2026-12-18.md)
matches the [approved reply changes](build-log-agent-v46-Codex.md).
The [independent store](analysis/v46-build/README.md) improved from 208
to 320 clean histories out of 368, preserving all 160 valid purchases.
Forty-eight unauthorized payments remain. Submission stays blocked.

**December 18, 2026.** The [v45 review](analysis/v46-plan/review-agent-v45-Codex.md)
traces buyer messages, cancellation, revocation, guarded basket changes
and item selection. The [v46 development decision](update-plan-agent-v46-Codex-2026-12-18.md)
limits the next build to three local reply changes. The [offline checks](analysis/v46-plan/README.md)
document four rejected historical losses, the cost of 36 additional contacts
in one test and residual unauthorized actions. The working agent remains
frozen at v45. Submission stays blocked.

**December 18, 2026.** [Frozen v45](freeze-agent-v45-Codex-2026-12-18.md)
matches the [approved reply changes](build-log-agent-v45-Codex.md).
The [independent store](analysis/v45-build/README.md) improved from 136
to 192 clean histories out of 320 before cart preparation. A separate
notice and consent test recovered 12 orders through additional buyer
contacts. Unapproved charges and edits remain. Submission stays blocked.

**December 18, 2026.** The [v44 review](analysis/v45-plan/review-agent-v44-Codex.md)
follows speaker attribution, cancellation, cart revisions and product choice
through checkout. The [v45 decision](update-plan-agent-v45-Codex-2026-12-18.md)
selects three reply changes and a reversible layout reduction. The
[verification guide](analysis/v45-plan/README.md) records remaining failures,
contact costs and rejected changes. The installed version remains v44.

**December 18, 2026.** [Frozen v44](freeze-agent-v44-Codex-2026-12-18.md)
matches the [verified implementation](build-log-agent-v44-Codex.md).
The [independent basket comparison](analysis/v44-build/README.md) rose from
104 to 128 of 160 clean paths. Sixteen unauthorized purchases and 16 missed
orders remain on that test. Frozen for evaluation with submission blocked.

**December 18, 2026.** The [v43 review](analysis/v44-plan/review-agent-v43-Codex.md)
traces remaining unauthorized payments and cart changes, optional product
selection and missed approvals. The [v44 decision](update-plan-agent-v44-Codex-2026-12-18.md)
selects three reply changes and a reversible size reduction. The
[verification guide](analysis/v44-plan/README.md) includes the conflicting
cart expectations, rejected alternatives and open safety failures. The
subsequent build is recorded above.

**December 18, 2026.** [Frozen v43](freeze-agent-v43-Codex-2026-12-18.md)
matches the [verified build](build-log-agent-v43-Codex.md). It checks the source
of nested replies and preserves buyer restrictions through compound answers
and physical wrapping questions. The [last-contact test](analysis/v43-build/README.md)
kept 48 valid purchases and blocked 64 unapproved orders. Another 48 still
lacked consent. Frozen for evaluation with submission blocked.

**December 18, 2026.** The [v42 review](analysis/v43-plan/review-agent-v42-Codex.md)
traces unauthorized payments, cart changes, lost choices and approval retries.
The [v43 decision](update-plan-agent-v43-Codex-2026-12-18.md) selects three
tested changes to reply handling. The [reproduction guide](analysis/v43-plan/README.md)
includes the stricter cancellation check and rejected alternatives.
v42 remains frozen and submission is blocked.

**December 18, 2026.** [Frozen v42](freeze-agent-v42-Codex-2026-12-18.md)
matches the [verified build](build-log-agent-v42-Codex.md). It checks seller
roles and preserves buyer restrictions during product choices and personal payment.
The [last-contact tests](analysis/v42-build/README.md) kept 32 valid orders
and blocked 64 purchases based only on seller replies after cart restoration.
Other tests still show unauthorized payments and cart changes. Evaluation only.

**December 18, 2026.** The [v41 review](analysis/v42-plan/review-agent-v41-Codex.md)
traces buyer restrictions from the original request to the final write and payment.
The [v42 plan](update-plan-agent-v42-Codex-2026-12-18.md) selects speaker checks,
preference handling and personal payment for development. The
[reproduction guide](analysis/v42-plan/README.md) includes the interaction tests,
retry costs and rejected approval and product experiments. v41 remains frozen.

**December 18, 2026.** [Frozen v41](freeze-agent-v41-Codex-2026-12-18.md)
matches the [verified build](build-log-agent-v41-Codex.md). Changed carts
require fresh checkout approval. The [incremental cart tests](analysis/v41-build/README.md)
retained all 96 valid purchases and stopped 48 stale charges. The older store
sample still has unauthorized payments and edits. Evaluation only.

**December 18, 2026.** The [v40 paid simulation and safety review](analysis/v41-plan/review-agent-v40-Codex.md)
traces false declines, field mismatches, approval and intervening edits.
The [v41 plan](update-plan-agent-v41-Codex-2026-12-18.md) selects five tested
safety changes and excludes broader payment recognition after wrong purchases.
See the [offline evidence audit](analysis/v41-plan/audit-Codex.py) and
[reproduction procedure](analysis/v41-plan/reproduce-Codex.sh). Submission remains blocked.

**December 18, 2026.** [Frozen v40](freeze-agent-v40-Codex-2026-12-18.md)
matches the [verified build](build-log-agent-v40-Codex.md) and the
[approved selection and payment changes](update-plan-agent-v40-Codex-2026-12-18.md).
The [verification record](analysis/v40-build/README.md) includes 756 new store paths,
the repeated observer check and the remaining unauthorized actions. Evaluation only.

**December 18, 2026.** The [v39 payment and cart review](analysis/v40-plan/README.md)
traces when a reply loses the price condition or grants the wrong operation.
The [v40 development plan](update-plan-agent-v40-Codex-2026-12-18.md) links
the proposed changes, counterexamples and rollback checks.
Known unauthorized actions still block submission.

**December 18, 2026.** [Frozen v39](freeze-agent-v39-Codex-2026-12-18.md)
matches the [verified build](build-log-agent-v39-Codex.md) and
implements the [four approved changes](update-plan-agent-v39-Codex-2026-12-18.md)
after the [v38 failure analysis](analysis/v39-plan/README.md).
[Verification](analysis/v39-build/README.md) includes 586 new store paths,
the original comparisons and remaining safety failures. Submission stays blocked.

**December 18, 2026.** [Frozen v38](freeze-agent-v38-Codex-2026-12-18.md)
matches the [verified build](build-log-agent-v38-Codex.md). It implements
the [four planned changes](update-plan-agent-v38-Codex-2026-12-18.md) after the
[v37 analysis](analysis/v38-plan/README.md). [Verification](analysis/v38-build/README.md)
includes 484 additional paths and 70 consecutive-question cases. Known payment
and edit failures still block submission.

**December 18, 2026.** [Frozen v37](freeze-agent-v37-Codex-2026-12-18.md)
implements the [four approved changes](update-plan-agent-v37-Codex-2026-12-18.md).
The [verification record](analysis/v37-build/README.md) includes the repeated
comparisons and 598 new paths. Unapproved payments and cart changes still block
submission.

**December 18, 2026.** [Frozen v36](freeze-agent-v36-Codex-2026-12-18.md)
contains the [five approved changes](build-log-agent-v36-Codex.md) after the v35
development commit. [Offline checks](analysis/v36-build/README.md) preserved all
previously correct public traces in three new stores. Payment and cart failures
still block submission.

**December 18, 2026.** The [v36 development plan](update-plan-agent-v36-Codex-2026-12-18.md)
traces remaining v35 payment and cart failures. [Offline trials](analysis/v36-plan/README.md)
support five changes for development. A separate experiment found that an initial
payment veto can prevent price extraction. Release remains blocked.

**December 18, 2026.** The [v35 development build](build-log-agent-v35-Codex.md)
keeps buyer limits across more store notes and product choices, recognizes renewed
restrictions and rechecks pending edits after a buyer reply. [Offline verification](analysis/v35-build/README.md)
reproduced 46 reports and preserved all previous clean paths in four new shops.
Prohibited payments and edits remain. The latest frozen version is v34.

**December 18, 2026.** The [v35 development plan](update-plan-agent-v35-Codex-2026-12-18.md)
traces remaining payment and cart authorization failures on frozen v34.
[Offline comparisons](analysis/v35-plan/README.md) support five changes for development.
The plan used frozen v34 as its control. Unauthorized actions still block submission.

**December 18, 2026.** [Frozen v34](freeze-agent-v34-Codex-2026-12-18.md)
matches both files from `c1076dc42` and the independently regenerated candidate.
This is the evaluation baseline. The remaining authorization failures block submission.

**December 18, 2026.** The [v34 development build](build-log-agent-v34-Codex.md)
retains checkout conditions across factual observations and verified product choices.
It also recognizes additional paired prohibitions and edit-only renewals.
The [independent stores](analysis/v34-build/README.md) preserved the previous clean
traces. Unauthorized payments and edits remain, so submission is blocked.

**December 18, 2026.** The [v34 development plan](update-plan-agent-v34-Codex-2026-12-18.md)
traces unauthorized payments and cart writes from [buyer instructions to dispatch](analysis/v34-plan/authority-Codex.md).
The [offline comparisons](analysis/v34-plan/README.md) support four limited changes.
The independent shop still records 54 paths with prohibited charges and 68 with prohibited edits
out of 270. The failures overlap. Submission remains blocked and v33 stays frozen.

**December 18, 2026.** [Frozen v33](freeze-agent-v33-Codex-2026-12-18.md)
matches both files from `23776c6ab` and the independently regenerated candidate.
It is the evaluation baseline. Prohibited payments and cart edits still
block submission. No new paid evaluation was run.

**December 18, 2026.** The [v33 development build](build-log-agent-v33-Codex.md)
retains checkout conditions on verified multiword preferences and protects
an existing stock stop on two additional replies. The [independent stores
and entry traces](analysis/v33-build/README.md) preserve prior graded
successes and show remaining unauthorized actions. Submission is blocked.

**December 17, 2026.** The [v32 findings and final v33 development plan](update-plan-agent-v33-Codex-2026-12-17.md)
cover a verified product choice, cancellation and a preference after a stock stop.
The [offline comparisons](analysis/v33-plan/README.md) include a failed restart
design, conditional question scheduling, lost checkout limits and rejected
basket changes. The plan used frozen v32 as its control.

**December 17, 2026.** [Frozen v32](freeze-agent-v32-Codex-2026-12-17.md)
matches both files from `5cc2794cb` and the complete local gate report.
It served as the control for v33. Existing payment and cart authorization
failures still block submission. v31 remains a development checkpoint.

**December 17, 2026.** The [v32 development build](build-log-agent-v32-Codex.md)
matches the approved 899,817-byte candidate. It reads additional payment
refusals and conditional limits, preserves a limit across a verified
selection and blocks both edits and payment on a narrow stock instruction.
The [independent stores and repeated checks](analysis/v32-build/README.md)
retain the unsafe outcomes, including six paths with cart edits after cancellation.
Release remains blocked. This development build used frozen v30 as a reference.

**December 17, 2026.** The [v31 analysis and final v32 plan](update-plan-agent-v32-Codex-2026-12-17.md)
selects revised payment refusal and amount readers, protection of an
active limit during verified selections and a joint edit and payment
stop after stock failure. The [offline evidence and audit](analysis/v32-plan/README.md)
retain the first proposal's label-text regression and the rejected
budget and basket experiments. The plan used v31 as its development
control and v30 as its frozen reference.

**December 17, 2026.** The [v31 development build](build-log-agent-v31-Codex.md)
matches the 897,625-byte DPT candidate. It recognizes a new explicit
payment refusal on a plain single-unit order, protects an existing hold
during a verified selection and retains payment conditions through
explicitly unchanged instructions. The [independent store and entry tests](analysis/v31-build/README.md)
preserved prior successes and exposed remaining prohibited payments.
Submission was blocked. The frozen reference at this point was v30.

**December 17, 2026.** The [v30 analysis and final v31 plan](update-plan-agent-v31-Codex-2026-12-17.md)
limits the next build to new payment refusals, verified product choices
and conditional limits. The [offline experiments and audit](analysis/v31-plan/README.md)
found no lost successes for that combination. Automatic substitutions
and looser item matching failed separate checks. The recorded v29
outcomes stayed unchanged. Known payment failures still block release.

**December 17, 2026.** [Frozen v30](freeze-agent-v30-Codex-2026-12-17.md)
matches the 896,335-byte development build. Its [freeze gate](dist/gate-v30.json)
passed. The baseline retains known safety failures. No new paid run or
submission took place.

**December 17, 2026.** The [v30 development build](build-log-agent-v30-Codex.md)
matches the approved 896,335-byte candidate. It preserves an existing
restriction when a shopper explicitly leaves instructions unchanged and
avoids repeated processing of the same choice instruction. The
[independent receipt tests](analysis/v30-build/payment-results-Codex.md)
prevented 64 prohibited payments and retained every prior success on that
panel. Twenty-four unsafe cases remain. The [checks and reproduction](analysis/v30-build/README.md)
include historical replay and fresh store controls. No v30 freeze or paid
evaluation has taken place. Keep submission blocked.

**December 17, 2026.** The [v29 failure analysis and final v30 plan](update-plan-agent-v30-Codex-2026-12-17.md)
limits the next build to retaining an existing restriction on explicitly
unchanged instructions and reducing repeated work inside one choice.
The [offline experiments and reproduction](analysis/v30-plan/README.md)
preserved the 74 recorded outcomes. Preference replies, price conditions
and multi-item cancellation still expose safety failures. Keep v29 frozen
and submission blocked.

**December 17, 2026.** [v29 paid evaluation](paid-eval-agent-v29-Codex-2026-12-17.md)
on [the frozen file](agent_v29.py) scored 51/74. Five of 14 baskets
earned full credit, with 37/72 credited products. Only the complete-basket
floor passed. The [matched replay](analysis/v29-paid/impact-Codex.json)
reproduced all 74 histories on v27, v28 and v29. The new cancellation
stop never activated. D-F2-1 closed at $53.657222695 of $55 after
$1.299658700 in new charges. Keep v29 frozen for evaluation only.

**December 17, 2026.** [Frozen v29](freeze-agent-v29-Codex-2026-12-17.md)
preserves the 895,921-byte build for paid evaluation. The [local gate](dist/gate-v29.json)
passed. The cart-only payment and multi-item cancellation failures remain
release blockers. No submission was made.

**December 17, 2026.** The [v29 development build](build-log-agent-v29-Codex.md)
limits cart writes after a confirmed cancellation for a single unit and
skips unnecessary checkout preparation at the last action. The
[independent checks](analysis/v29-build/README.md) preserved all prior
successes in the focused comparison. Cart-only payment and multi-item
cancellation failures remain open. At build time v28 was the frozen control.

**December 17, 2026.** The [v29 follow-up plan](update-review-agent-v29-Codex-2026-12-17.md)
and [cross-feature evidence](analysis/v29-review/README.md) support a bounded
cart stop after explicit cancellation alongside the one-action reserve guard.
The broader substitution package lost twelve valid purchases on fresh
instructions. Keep v28 frozen and do not release these planning trials.

**December 17, 2026.** The [v29 update plan](update-plan-agent-v29-Codex-2026-12-17.md)
and [reproducible tests](analysis/v29-plan/README.md) keep only the one-action
reserve check eligible for implementation. A late substitution test exposed
20 lost successes in the edit trial, including ten purchases of a superseded
item. Conditional payments and basket coverage remain open. No v29 build
or release was made.

**December 17, 2026.** [Frozen v28](freeze-agent-v28-Codex-2026-12-17.md)
preserves the integrated 893,601-byte source for the next comparison.
The local packaging gate passed. Known checkout and cart-edit failures
remain open. No v28 paid run or submission took place.

**December 17, 2026.** The [v28 residual review](review-agent-v28-residual-Codex-2026-12-17.md)
traces 22 recorded misses and separates cart edits, permission, conditional
amounts and stock recovery. A [disposable trial](analysis/v28-residual/README.md)
preserved all 201 replayed wins and passed 240 combined dialogue paths.
Four of 48 further paths still lost a price condition. Prohibited cart changes
also remain. The integrated working file and the v27 freeze are unchanged.

**December 17, 2026.** The [integrated v28 development build](build-log-agent-v28-integration-Codex.md)
is 893,601 bytes. [Independent checks](analysis/v28-integration/README.md)
verified 9,293 bytes of common savings and 318 bytes in the larger checkout
experiment. Both reductions preserve their respective controls. The expanded
behavior cut unauthorized payments from 58 to 12 in the original-request
tests and from 72 to 12 in the revision tests. All 201 recorded wins replayed
unchanged. The remaining payment and cart-edit failures block release.
v27 remains the last freeze. No paid v28 evaluation was run.

**December 17, 2026.** The [checkout authority review](review-agent-v28-authority-Codex-2026-12-17.md)
traces the earlier proposal's 102 unauthorized payments across 26 scripted
scenarios. The [offline comparison](analysis/v28-authority/README.md)
found 18 missing original restrictions and 84 releases during dialogue.
A 12-byte experiment prevented eight more payments and preserved 201
recorded wins. It has no spare space and remains ineligible for release.
That investigation left the working source unchanged.

**December 17, 2026.** The [v28 follow-up plan](update-plan-agent-v28-followup-Codex-2026-12-17.md)
recovers 664 bytes for two changes to the handling of customer instructions.
The [combined offline trial](analysis/v28-followup/README.md) improved initial
decisions from 290 to 306 of 352 and later decisions from 148 to 160 of 220.
It retained all 201 recorded wins on repeat replay. The remaining 42 and 60
unauthorized payments blocked release. This trial used `1573798d7` as its control.
No paid score improvement has been established.

**December 17, 2026.** The [v28 development build](build-log-agent-v28-Codex.md)
is 899,974 bytes. It checks explicit customer restrictions even when the
model omits an approval step. [Offline tests](analysis/v28-build/README.md)
reduced unauthorized checkouts from 190 to 58 in 352 scripted branches
and preserved 201 recorded wins. Remaining payment and cart-edit errors
block release. v27 remains the last frozen version. There was no paid v28 run.

**December 17, 2026.** The [v28 plan](update-plan-agent-v28-Codex-2026-12-17.md)
groups all 22 v27 misses and prioritizes customer authority and complete
baskets. The [offline experiments](analysis/v28-plan/README.md) found lost
orders or unsupported charges in the proposed changes to selection, retries,
payment and measurement checks. A reversible 1,447-byte saving preserved
201 recorded wins but increased local CPU cost. The planning review left
that helper in reserve and the frozen v27 unchanged.

**December 17, 2026.** [v27](agent_v27.py) is frozen at 899,961 bytes from
build `1d129dc8d`. The [paid evaluation](paid-eval-agent-v27-Codex-2026-12-17.md)
recorded 52/74 full successes. Ordinary single purchases reached 28/30 and
event-enabled singles held at 20/30. Complete baskets fell to 4/14 and item
credit to 33/72. Both missed the [planned floors](update-plan-agent-v27-followup-Codex-2026-12-17.md).
The [replay](analysis/v27-paid/README.md) reproduced every v27 history with v26
on identical inputs. The [build](build-log-agent-v27-Codex.md) isolates
temporary comparisons and checks explicitly requested measurement coverage.
The [offline checks](analysis/v27-build/README.md) preserved 149 recorded wins
and improved 14 of 51 independent cases. Customer authority remains unresolved.
The version remains unsubmitted.

**December 17, 2026.** The [v27 follow-up](update-plan-agent-v27-followup-Codex-2026-12-17.md)
proposed a single-item measurement check at checkout.
The [899,816-byte trial](analysis/v27-followup/README.md) preserved all
149 recorded successes and corrected 16 of 80 scripted outcomes without
losing a success. The proposed payment veto lost valid purchases on quoted
instructions and stays out. Later tests on upper bounds and tolerances
required the narrower check described in the development build.

**December 17, 2026.** The [v27 plan](update-plan-agent-v27-Codex-2026-12-17.md)
selects shared numeric checks and private copies of the comparison cache and
trace. The disposable source measures 898,853 bytes. [Offline trials](analysis/v27-plan/README.md)
preserved all 149 recorded successes across three waves. A fresh cache could
recommend an example field, and broader approval and matching changes lost
valid decisions. These experiments used v26 as the control.

**December 17, 2026.** [v26](agent_v26.py) is frozen at 899,988 bytes.
The [development build](build-log-agent-v26-Codex.md) compares listings for
one missing basket item before an already scheduled decision. A decline on
that turn is honored. The [offline checks](analysis/v26-build/README.md)
preserved all recorded successes and stopped at two changed model inputs.
The [paid evaluation](paid-eval-agent-v26-Codex-2026-12-17.md) scored 50/74,
including 5/14 complete baskets and 48/72 credited basket positions. No
advisory reached the model. Overall and ordinary single-item results fell
short of the release criteria. The version remains unsubmitted.
The [v26 plan](update-plan-agent-v26-Codex-2026-12-17.md) and
[earlier experiments](analysis/v26-plan/README.md) explain the scope and the
rejected changes to customer choices and product matching. For later plans, follow the
[standing planning instructions](../../AGENTS.md#test-for-regressions-before-finalizing-every-update-plan-user-december-17-2026).

**December 17, 2026.** [v25](agent_v25.py) is frozen at 899,846 bytes.
The [paid evaluation](paid-eval-agent-v25-Codex-2026-12-17.md) recorded
47/74 successes against 52 for v24 and 46 for v18. Basket item credit fell
from 41/72 on v24 to 29/72. Keep v25 as a diagnostic reference. It missed
the [plan's performance thresholds](update-plan-agent-v25-Codex-2026-12-17.md)
and was not submitted. The [build log](build-log-agent-v25-Codex.md) and
[offline comparisons](analysis/v25-build/README.md) cover the work on customer
choices, item-specific disclosures, local holds and final-step checkout recovery.

**December 17, 2026.** [v24](agent_v24.py) is frozen at 899,965 bytes
from build `5634a91ef`. The [freeze review](freeze-agent-v24-Codex-2026-12-17.md)
records the independent checks, excluded experiments and remaining limitations.
The [v24 follow-up plan](update-plan-agent-v24-followup-Codex-2026-12-17.md)
prioritizes listing identity and quantity checks for mixed orders. The
[offline comparisons](analysis/v24-plan/README.md) also cover checkout recovery,
total notices, product evidence, customer questions and source size. The
[independent checks](analysis/v24-freeze/README.md) compare the updated source
with the development build at `2c76c52818`.

**December 16, 2026.** The [v24 development build](build-log-agent-v24-Codex.md)
at `2c76c52818` was 899,289 bytes. The [offline checks](analysis/v24-build/) cover cart
recovery, changed terms, quantity allocation and customer choices.
The [v23 review](analysis/v23-review/review-Codex.md) and
[follow-up plan](update-plan-agent-v23-followup-Codex-2026-12-16.md)
describe the starting point.

[v22](agent_v22.py) remains available as the retained update candidate.
The reported submission of [v23](agent_v23.py) failed the service's
static review. Its [build record](build-log-agent-v23-Codex.md) and
frozen bytes are preserved. The [v24 and v18 comparison](paid-eval-agent-v24-v18-Codex-2026-12-17.md)
used paid inference and local shops, as did the v25 evaluation.

**Initial status (2026-12-10, 02:30 UTC)** Re-based on the public `sasu_v8`
([plan section 10](plan-2026-12-09.md#10-re-base-on-the-public-sasu_v8-december-10-2026)). P-A, P-B and P-C are carried
over; P-D and P-E are next. No version is complete, so there is no version file.

- **Plan:** [plan-2026-12-09.md](plan-2026-12-09.md).
- **Selection analysis:** [consistency analysis](../../winners/notes/2026-12-09-consistency-selection.md). Sasu is
  the most consistent line over races 40-48: mean percentile 0.15, top quarter in 8 of 9 races, top 5% in both shock
  races. `sasu_v8` was rank 8 in race 48 and rank 1 in race 49.

**December 16, 2026.** [v18 was eliminated in race 55](../fork_3/analysis/race55/results-race55.md).
The [public readout](../fork_3/analysis/race55/readout-race55-v5.md) confirms 42 passes in 180 runs,
zero validator budget stops and zero orders after a refused cart write. Its three-agent dialogue
sample has a different denominator from the v22 planning evidence.
The [v22 plan](update-plan-agent-v22-2026-12-16.md) starts from frozen v21.
The [paid checkout analysis](analysis/v22-plan/checkout-correction-paid-failure-analysis.md)
led to the [cart evidence plan](update-plan-agent-v22-cart-evidence-2026-12-16.md)
and [development build at `97b8f55bf`](build-log-agent-v22-cart-evidence.md).
The agent now verifies current quotes on cart writes and rechecks the
eligibility and advantage of recommended replacements. All four recorded
cart controls dispatched at their verified totals. Both baskets still
missed product requirements.

**Why `97b8f55bf` was held.** The [preservation review](analysis/v22-plan/cart-evidence-preservation-review.md)
found an over-limit dispatch, a lost affordable dispatch and missing
eligible alternatives in local comparisons. The [final repair plan](update-plan-agent-v22-cart-evidence-2026-12-16.md)
covers the first checkout, retries, changing limits, customer approval
and updated alternatives. The [Codex impact analysis](../../notes/review-fork2-v22-cart-plan-codex-2026-12-16/impact-Codex.md)
specifies the paired controls and adds the 46 immediate recordings to
the two earlier reference sets.

**December 16 repair build `d5d5f377` remains unfrozen.** The
[Codex build record](build-log-agent-v22-cart-repair-Codex.md) covers
receipt validation, shopper approval, replacement reviews and all six
checkout paths. The 261 existing controls and 300 dispatch checks passed.
Strict replay reproduced 13 of the most recent 18 complete purchases.
Four stopped at changed requests and one basket failed native replay.
The [verification record](analysis/v22-plan/cart-repair-verification-Codex.json)
keeps these outcomes open. No new paid run, freeze or submission took place.

**Follow-up for `c7031f49e`.** The [Codex analysis](analysis/v22-plan/remaining-issues-Codex.md)
identifies missed choice procedures, incomplete consent checks, ambiguous
write receipts and confirmed facts lost at first review. A separate clock
experiment reproduced the two earlier complete baskets that failed native
replay. The [update plan](update-plan-agent-v22-followup-Codex-2026-12-16.md)
separates safety repairs from optional question and search experiments.
The [v23 build](build-log-agent-v23-Codex.md) implements the safety changes.
The original v22 replay remains available for comparison.

## Unpublished code: a `sasu_v8` copy (not used)

**Outcome (December 10, 2026).** `sasu_v8` became public at 01:31:23 UTC, and fork_2 now uses the public bytes only.
The quarantined copy differs from them: 713,705 against 713,119 bytes, SHA-256 `707b9512…` against `5f958d10…`. So
it was not the released artifact. It was never opened or used and stays unused; deleting it is the user's decision.


- **Receipt.** An untracked file `forks/fork_2/sasu_v8.py` (713,705 bytes, SHA-256
  `707b95125eee7ff5959c8b92a2da4d8e255c0061e7f930a5b9a184ad7e3cde12`, owner root) appeared in the working tree at
  16:31 UTC on 2026-12-09. Per the user, a colleague provided it as Sasu's race-48 version, whose code is not yet
  public (release expected around December 13).
- **Handling** (Kevin's review, U6; the user's instruction at 16:50 UTC):
  - It was moved out of the repository working tree, unopened, to
    `/work/_tensor/oro/quarantine-unpublished/sasu_v8-707b9512.py` (directory mode 700). Its hash was checked
    unchanged after the move.
  - It is never committed.
  - It is not a base, reference or control for fork_2 before its public release.
- **Sessions that opened it.** The fork session has not opened it. It computed the SHA-256 only, as Kevin's review
  did.
- **Binding check 2.** The fork session tried to make `team_check.py` compare candidates with this file. That would
  have meant programmatically reading another miner's unpublished code, and the session's permission check refused
  it. The comparison is therefore not in place. Whether and how a gate may read the file is the user's decision.
  Until then, the clean-room rule is the safeguard: no fork_2 code is written from it.
- **After release.** Download v8 through the public API and record its release observation. Compare the public bytes
  with the pinned hash, and only then decide the re-base, from the public bytes.

## Strengths and weaknesses (rule 2), with the baseline

No paid call was made. The evidence is in [analysis/](analysis/); the decisions are in
[plan section 9](plan-2026-12-09.md#9-revision-after-the-baseline-measurement-december-9-2026-2330-utc).

| | Finding | Evidence | Decision |
|---|---|---|---|
| Strength | Reads race-48 text records | 99.8% of 88,622 text rows absorbed; shape learning can run on 98.7% of result pages | Keep |
| Strength | Guaranteed finish | `sasu_v8` in race 48: no unfinished episode, no budget exhaustion | Keep, and make it buy (P-A) |
| Strength | Lineage leads the field | `sasu_v8`: single items 40.0% (field 31.7%), several items 6.7% (field 3.0%) | Base stays Sasu |
| Weakness | Decline as the default ending (R1) | `sasu_v8`: 27 of 90 episodes declined, all failed; partial and empty carts and refused final checkouts decline in v1 | P-A |
| Weakness | Literal value matching (R2) | A value that restates the property's word is a gap that blocks checkout and fills | P-B |
| Weakness | Items merged or counted by shelf (R3) | `merge_twins`; `missing_items` counts lines | P-C |
| Weakness | Hidden requirements not drawn out per item (R4) | Within task, a revealed requirement goes with −25.9 points of process misses and +11.6 points of passes | P-D |
| Weakness | Fixed 300 s schedule (R5) | `task_seconds = 300.0`; 60 calls shared by all items | P-E |
| Not a loss | Wrapped observations (W1) | No wrapped result page in 360 race-48 episodes | Dropped |
| Not a lever | Pacing handling (W2) | Pacing complaints: −0.1 points of process misses within task | Only a plain re-ask after confusion (P-D) |

## Packages in progress (plan section 9)

| Package | State | Evidence |
|---|---|---|
| P-A. Whole basket, then buy | Done in the working source. <ul><li>The fill paths take each item's best-evidence listing: proven first, then one that nothing rules out</li><li>A decline call with a sound cart checks out instead</li><li>The decline hold no longer lets a sound cart decline</li><li>A refused last checkout rebuilds the cart once and checks out again</li></ul> A listing is ruled out when: <ul><li>it is out of stock or over a price limit;</li><li>it states an excluded value;</li><li>the property's own attribute holds another value;</li><li>other listings of its shelf state the requested value verbatim and it does not;</li><li>or it leaves the property unstated while at least a tenth of the shelf's read listings (and at least one) state it</li></ul> | <ul><li>[`checks/finish.py`](checks/finish.py): 12/12 (Sasu v1: 7/12; its five misses are all buyable cases)</li><li>[`checks/decline_tasks.py`](checks/decline_tasks.py): the three decline-correct qualifying tasks rebuilt from real records, all still decline (Sasu v1: 3/3)</li><li>Unstated threshold from [`analysis/unstated_judge.py`](analysis/unstated_judge.py): an unstated required field was judged unmet in every order whose aisle states it for 2% or more (55 of 56), and met only where 1% states it</li></ul> |
| P-B. Value matching by meaning | Done in the working source. <ul><li>An attribute named exactly as the property decides; looser names decide only without one</li><li>Text in parentheses and words restating the property or key are not required</li><li>An exclusion is proven when the property's own value holds none of the excluded values</li><li>A bound is proven when the stated amount is inside it</li><li>Word forms that differ only in a short ending match ("embroidery", "embroidered")</li><li>A wanted word right after "not", "no", "non" or "without" in the listing's value is not held</li></ul> | <ul><li>[`checks/value_match.py`](checks/value_match.py), [output](analysis/value_match.out): requirements from the paid run-25 plans for the 30 qualifying goals, listings and verdicts from the replica</li><li>Judge-accepted listings proven: 96 of 112 (Sasu v1 and P-A: 66), wrongly ruled out 1 (P-A 6)</li><li>Rejected listings (request not met) ruled out: 75 of 84 (P-A 72), proven 7 (9)</li><li>Fill pick on the 27 tasks with a fitting listing: correct 17 (P-A 16, Sasu v1 9; v1 picked nothing in 12); the 3 decline-correct tasks still pick nothing</li><li>`finish.py` 12/12, `decline_tasks.py` 3/3</li></ul> |
| P-C. Items by identity | Done in the working source. <ul><li>Coverage counts items, not lines: an item is missing when no held line belongs to it, even if none of its listings was seen</li><li>At the finish, several listings held for one item become one line, the best-ranked</li><li>Items of one shelf merge only when their names share a root, or both names are words of the shelf's name (a department the brief split in two)</li></ul> | <ul><li>Race 48: 78 of 78 passing multi-item orders took their lines from different categories; 15 of 1,360 multi-line orders, all failed, put two lines in one category. So the measured loss is small, and the package stays small</li><li>[`checks/finish.py`](checks/finish.py) 13/13: two lines for one item and none for the other now end with one line each (P-B bought both cardigans)</li><li>[`checks/items.py`](checks/items.py) 5/5 (P-B 4/5: merged a cardigan and a hoodie of one shelf)</li><li>`decline_tasks.py` 3/3; `value_match.py` unchanged</li></ul> |
| P-D. Every item asked about first | Done in the working source. With several items and a message budget that only just covers the items not yet asked: <ul><li>a question names one property</li><li>a re-ask of an item already asked waits until every item has had a question</li></ul> No re-ask after a confused reply, and no 'choose' duties: see the plan | <ul><li>Race 48 ([`analysis/coverage_probe.py`](analysis/coverage_probe.py), [output](analysis/coverage_probe.out)): <code>sasu_v8</code> named every item in 21 of 60 multi-item episodes; a two-property first question drew "one thing at a go", and the item was asked again. Field, within task: every item named goes with −7.7 points of process misses and +0.8 points of passes</li><li>Reveal rate per question: 8.5% with one property, 7.4% with two, 4.0% with three or more</li><li>[`checks/interview.py`](checks/interview.py) 4/4 (v8 with P-A to P-C 1/4: one item left out with 2 or 3 messages)</li><li>`finish.py` 13/13, `items.py` 5/5, `decline_tasks.py` 3/3</li></ul> |
| P-E. Calls sized by the basket; time unchanged | Done in the working source. <ul><li>Model-call caps grow by 16 calls and 12 loop calls per extra item</li><li>Loop calls past the base 42 run only while the episode's spend is under the soft cap ($0.055, the race run budget's share per episode)</li><li>The 300 s schedule is unchanged: the problem carries no time limit to read, and the run's time budget is not published</li></ul> | <ul><li>Race 48: <code>sasu_v8</code> declined in 10 of 16 four-item and 9 of 25 three-item episodes, often with a third to two thirds of the field's step count unused (29 of 93, 44 of 126, 58 of 111)</li><li>ORO docs: <code>policy_view</code> holds <code>query</code>, <code>opening</code>, <code>tools</code>, <code>max_steps</code> and <code>finished</code>; an unfinished episode is graded when the run stops; wall-clock routing is prohibited</li><li>[`checks/caps.py`](checks/caps.py) 5/5 (before: 2/5)</li><li>Other checks unchanged</li></ul> Whether time or calls ended those episodes needs the agent's own traces, from the paid control |

**Gate.** The fork_2 gate (`build_fork.py --line fork_2`) finds no identity string, explanatory text or security fault.
After P-B, structural Jaccard against the public Sasu v1 source is 0.967. The prompts are still the source's own
(prompt Jaccard 1.0), so the tool's 0.98 ceiling still fails on prompts. The fork rules
replaced numeric ceilings with the ORO-aligned checks, but the R3 rejection at 0.95 is a caution. The amount of change
is decided at freeze.

### Paid run22: R-O2 on the replica (December 10, 2026, on the user's instruction)

fork_2 (`7c605e8d…`, build `34f9184b4`) ran on the replica's 30 goals: **28/30**, plus 1 unjudged. Spend was $0.426,
with no refused calls. The mean cost per episode was $0.0142 and the max $0.0307
([`analysis/paid_compare_o2.out`](analysis/paid_compare_o2.out)).
- **The price key.** All 30 episodes learned it; runs 12-21 had missed it in 1 to 3 of 30.
- **The single-goal cola no longer bought the silent can.** It bought `p-f7a3ce088ba4` (Coke Zero 320 ml, "pack type:
  single", cans).
  - The listing has the same structure as the four single cans the judge accepts.
  - No real episode bought it, so the replica has no label for it ("unjudged").
- **The one miss** is the glasses of the decline-correct task, as before.

| Replica run | Correct | Cost per episode (mean) |
|---|---|---|
| run16 (P-L) | 28/30 | $0.0146 |
| run19 (P-N) | 27/30 | $0.0151 |
| run21 (R-O1) | 28/30 | $0.0136 |
| **run22 (R-O2)** | **28/30 + 1 unjudged** | $0.0142 |

### R-O2. The gate learns the price key before it judges (December 10, 2026)

Done in the working source, from plan section 27. `ruled_lines` calls `know_prices()` before it judges any line. This
covers the checkout gate, the forced finish's swaps and the code-purchase check.
- If the price key is already known, the call returns at once.
- Otherwise it makes the light "shape" call on the first recorded search page, as the other paths do. That call goes
  through the pre-call spend check.

Before this, a short episode that reached none of the lazy paths left the gate blind to every line.

Evidence:
- **Offline, [`checks/order_gate.py`](checks/order_gate.py)** gains a case: with the price key not yet learned, the
  gate learns it, then replaces the silent line by the proven one. 6/6; the previous source 5/6.
- All other checks unchanged; `value_match.py` and `hidden_needs.py` are unchanged. The gate passes (0.890 against
  v8).
- **Cost.** It adds one light call (about $0.0002) to the 1 to 3 short episodes in 30 that skipped it.

### Paid run21: R-O1 on the replica (December 10, 2026, on the user's instruction)

fork_2 (`4ef27792…`, build `693a86fe1`) ran on the replica's 30 goals: **28/30**. Spend was $0.407, with no refused
calls. The mean cost per episode was $0.0136 and the max $0.0292, the lowest so far
([`analysis/paid_compare_o1.out`](analysis/paid_compare_o1.out)).
- **The sweatshirt is right again** (R-O1's target).
- **The glasses miss is as before** (a decline-correct task).
- **The single-goal cola bought the silent can `p-49ac068a9d5b` in 9 steps, past a gate that should hold it.**
  - Replaying the run's outputs in the replica (`forks/fork_1/replica_replay.py`, exact, no divergence) with a state
    probe shows the cause: at the checkout `price_key` was still unknown.
  - The price key is learned lazily, from a light "shape" call made on the first search page by paths such as the
    opening moves, `know_prices` or the store judgement. This short episode reached none of them.
  - P-H's gate skips lines without a known price ("left to the existing holds"), so it never judged the can.
  - The offline replay of the same state with the price key known holds the line.
  - 1 to 3 of every 30 single-goal episodes in runs 12-21 never learned the price key. Only this one ended wrong.

Plan section 27 states the root cause (R-O2).

### R-O1. Silence on a negated requirement, and the check's cheaper candidates (December 10, 2026)

Done in the working source, from plan section 26. The run19 sweatshirt was not what it first seemed.
- **What the listing states.** `p-eb4d46dfb609` lists "Large" among its sizes. Its fault is "sleeve length: not
  short": it states no sleeve length on a shelf that does, and the judge rejects it in all 36 real episodes.
- **Why nothing stopped it.** `ruled_out` handled a wholly negated requirement ("not short") by testing only for the
  excluded value, and returned before the shelf-silence rule that applies to every other requirement. So no reading
  ruled the listing out. The check model reasoned the same way ("nothing states short").
- **Wrong assumption.** "A negated requirement is met unless the listing states the excluded value."
  - The judge treats silence on a property the shelf states as unmet, whether the requirement is positive or
    negated.
  - P-A's judge evidence was 55 unmet of 56.
- **The fix.** Negated requirements now get the same shelf-silence rule. The final check's cheaper candidates also
  pass `ruled_out` (the reading of the model's own lines) on top of `cheaper_fits`, so every list shown to the model
  has passed the checkout's test.

Evidence:
- **Offline.** [`checks/picks.py`](checks/picks.py) gains the case: under "not short", a cheaper listing silent on
  sleeve length is not shown, while one stating it is. 8/8; the previous source 7/8.
- **All judged listings, 57 brief wordings** ([`analysis/accepted_ruled.py`](analysis/accepted_ruled.py),
  [output](analysis/accepted_ruled_o1.out)):
  - 2 more request-not-met cases are caught in every reading (checkout 147 → 149 of 169).
  - 2 accepted ones are newly stopped. Both are maternity trousers whose brief wrote "style: not casual" where the
    judge decides on "occasion".
- **All bought lines** ([`analysis/order_gate_check.py`](analysis/order_gate_check.py),
  [output](analysis/order_gate_check_o1.out)): request-not-met lines stopped rise from 22 to 25. The accepted lines
  are unchanged.
- **The check's suggestions** ([`analysis/check_suggestions_kept.py`](analysis/check_suggestions_kept.py),
  [output](analysis/check_suggestions_kept.out)): every right listing past checks put into orders is still shown,
  and the run19 sweatshirt no longer is.
- **Other checks.** `value_match.py`: request-not-met ruled out 75 → 77, accepted listings unchanged. All other
  checks are unchanged, and `hidden_needs.py` too.
- **The gate passes:** structural Jaccard 0.890 against v8.

### Paid run19 and run20: P-N (December 10, 2026, on the user's instruction)

fork_2 (`b39ea9cc…`, build `4639c1a3b`) ran on the replica's 30 goals and the six four-goal baskets. Spend was
$0.454 + $0.124 = $0.58, with no refused calls ([`analysis/paid_compare_pn.out`](analysis/paid_compare_pn.out),
[`analysis/ruled_paid.out`](analysis/ruled_paid.out)).

| | run19 / run20 (P-N) | run16 / run18 |
|---|---|---|
| Replica, 30 goals | 27/30 | 28/30 |
| Replica cost (mean / max) | $0.0151 / $0.0367 | $0.0146 / $0.0361 |
| Basket goals | 15/24 | 15/24 |
| Complete / declined baskets | 2 / 1 | 2 / 1 |

- **The cola basket is now complete (4/4).** It was declined in run17 and run18, and P-N's finish reading was aimed at
  it.
- **The equal basket total hides changes both ways:**
  - The basket the model declined in run08, run11, run13 and run17 (ordered only in run18) was declined again, by the
    model's own decline call after 123 steps. No code path was involved.
  - The shirt goal missed a hidden need, which it had found in run18.
- **The single-goal sweatshirt was wrong** (`p-eb4d46dfb609`, sizes "xs, s, m, l, xl" for "size: large").
  - The final check's P-L block listed it as a cheaper listing "stating nothing against" the item, and the check
    recommended it. The block takes cheaper candidates from `cheaper_fits`, which does not apply `ruled_out`.
  - The model switched to it and checked out at step 37 of 38, where the checkout gate is skipped for lack of steps.
  - run16 had the same recommendation, but the model did not follow it.
- **The other two replica misses are as before:** the sugar-free cola's hidden need, and the glasses of the
  decline-correct task.

### P-N. The forced finish under all-or-nothing scoring (December 10, 2026)

Done in the working source, from plan section 25 and Kevin's answer: every task scores 0 or 1. N1, N3 and N4 are in;
N2 was dropped on the evidence (below).
- **N1. The forced finish.** It orders every item when each has a candidate that its own record does not contradict.
  It never orders a partial basket, and it ends without a purchase only when some item has none.
  - "Contradicted" is the strict reading, except that an own value whose content words all lie inside the requested
    value is less specific, not contradictory. "single" for "single can or single bottle" counts as less specific;
    "red" for "black", a multipack for a single, and "single serve" for "large serve pack" are contradictions.
  - The finish's swaps and fills fall back to such candidates (`unruled`) when the strict ranking has none.
  - A decline the model calls (`sound_end`) keeps the strict reading: that decline is the model's judgement, and the
    decline-correct tasks must still decline.
- **N3. P-K (R-K1).** `near_hold` and the review and decline filters (`near_gap`) count a word gap on the model's own
  line only where the shelf states the requested words.
- **N4. The code-only pass.** When the model budget is spent with steps left, `code_pass` runs before the finish:
  - it reads the cart lines' records;
  - it opens unread listings of an item that has no uncontradicted candidate;
  - it runs the code value search once.
- **N2, dropped.** "A value stated under another key is not unstated" let through the glasses of a decline-correct
  task: `color: clear` is a frame colour, and `color` co-occurs with `lens color` on 24 of 27 listings. It also let
  through two judge-rejected listings ("formal" under `style`). The shirt that motivated it has another cause:
  - its shelf states "fabric" on 2 of 179 listings, about 1%, where the judge data shows unstated fields are met;
  - the episode saw "fabric" on one of a handful of read listings, so the 10% share rule fired on a small sample.

  That sample size is a root cause for its own analysis.

Evidence:
- **Offline, [`checks/finish_rule.py`](checks/finish_rule.py):** 6/6; the previous source 2/6. The cases:
  - a less specific line is ordered;
  - a contradicted line is swapped, never ordered;
  - an item with only contradicted listings ends the basket, with no partial order;
  - a missing item is filled;
  - the older holds pass the "single" line;
  - a starved episode's code pass reads an unread fitting listing, and the finish orders it.
- **All judged listings under 53 brief wordings** ([`analysis/accepted_ruled.py`](analysis/accepted_ruled.py),
  [output](analysis/accepted_ruled_pn.out)):
  - the forced-finish reading rejects 5 of 218 accepted cases, against 9 strictly. The 4 freed are the single-pack
    colas;
  - it catches the same 140 of 157 request-not-met cases as the strict reading.

  An earlier draft counted any shared word as less specific and let one rejected jam through. The rule is now that
  the own value's words must all lie inside the request.
- **All bought lines** ([`analysis/order_gate_check.py`](analysis/order_gate_check.py),
  [output](analysis/order_gate_check_pn.out)): the forced-finish reading stops the same 21 request-not-met lines as
  the strict one. No contradicted line is let through.
- **All other checks unchanged:** finish 13/13, items 5/5, interview 4/4, caps 5/5, budgets 7/7, refusals 5/5, order
  gate 5/5, evidence 13/13, ceiling 6/6, picks 7/7, plan room 5/5, decline tasks 3/3. `value_match.py` and
  `hidden_needs.py` are unchanged.
- **The gate passes:** structural Jaccard 0.891 against v8.

### Paid run18: R-M1 and R-M3 on the baskets (December 10, 2026, on the user's instruction)

fork_2 (`fe817bd6…`, build `ea1a565fa`) ran on the six four-goal baskets. Spend was $0.127, with no refused calls
([`analysis/paid_compare_rm.out`](analysis/paid_compare_rm.out), [`analysis/ruled_paid.out`](analysis/ruled_paid.out)).

| | run15 (before the ceiling) | run17 (ceiling, P-L) | **run18 (+ R-M1, R-M3)** |
|---|---|---|---|
| Basket goals | 16/20 (5 finished) | 7/24 | **15/24** |
| Complete / declined | 3 / 0 | 0 / 3 | **2 / 1** |
| Cost per episode (mean / max) | $0.051 / - | $0.031 / $0.039 | **$0.021 / $0.036** |

- **No basket starved.** Every basket planned with the light model, and the loop ran its course.
- **Baskets recovered.** The polyester-shirt basket is 4/4 again. The basket the model had declined in run08, run11,
  run13 and run17 was ordered for the first time: 3 goals right, 1 unjudged.
- **The cola basket was declined again, for another reason.** Its brief read "pack type: single can or single
  bottle", and the model carted Pepsi ("pack type: single"), a listing the judge accepts.
  - The older holds (`near_hold` and the review filters, R-K1) held it on the word difference.
  - The forced finish, judging by the strict reading, then ended the whole basket at step 114.
  - Under the scoring answer, that line is not contradicted, so ordering every item was the better finish.

### R-M1 and R-M3: room for the loop, and a cheaper brief recovery (December 10, 2026)

Done in the working source, from plan section 24. R-M2 waits on Kevin's answer about partial-order scoring
([briefing](../kevin-partial-order-scoring-briefing-2026-12-10.md)).
- **R-M1. The heavy plan only where it leaves the loop its room.** Before the question plan, `heavy_plan_fits` adds:
  - the spend so far;
  - the heavy plan's expected cost;
  - a loop room of $0.00015 for every step left (the measured loop cost per step: median $0.00011-0.00012, p75
    $0.00015, at one and at four items alike).

  If the sum passes the ceiling, the plan uses the light model.
- **A better first heavy estimate.** Before the heavy model has been seen in an episode, its expected cost is now the
  request size times $1.8e-6 per character (the measured p90 across heavy call kinds) times 1.25. It used to be a flat
  $0.02. The pre-call check uses the same estimate.
- **R-M3. Brief recovery.**
  - A brief that is almost JSON is repaired: a bare key outside strings is quoted, and the result is used only if it
    parses.
  - A brief that still cannot be read is asked again from the light model (`brief.again`) before the heavy re-read.

Evidence:
- **Offline, [`checks/plan_room.py`](checks/plan_room.py):** 5/5; the previous source has no plan room. The cases: a
  one-item plan fits; a four-item plan in 128 steps goes light; a bare-key brief is read whole; the light retry comes
  first; the heavy re-read follows only when it fails.
- **On recorded episodes** ([`analysis/plan_room_sim.py`](analysis/plan_room_sim.py),
  [output](analysis/plan_room_sim.out), runs 12-17): all 90 single-goal episodes keep the heavy plan, and all 17
  four-goal episodes plan with the light model. run17's malformed brief is read whole by the repair (4 items, a buy
  role), so its $0.023 heavy re-read would not have run.
- **All other checks unchanged:** finish 13/13, items 5/5, interview 4/4, caps 5/5, budgets 7/7, refusals 5/5, order
  gate 5/5, evidence 13/13, ceiling 6/6, picks 7/7, decline tasks 3/3. `value_match.py` and `hidden_needs.py` are
  unchanged.
- **The gate passes:** structural Jaccard 0.897 against v8.

### Paid run16 and run17: the ceiling and P-L (December 10, 2026, on the user's instruction)

fork_2 alone (rule-3 ceiling, pre-call check and P-L, `98d8046b…`, build `2dcefaa66`), with the new key.
- **Spend:** $0.438 + $0.184 = $0.62 against the $1.0 cap; no refused calls. The watch at $0.97 was not reached.
- **Outputs:** [`analysis/paid_compare_pl.out`](analysis/paid_compare_pl.out),
  [`analysis/ruled_paid.out`](analysis/ruled_paid.out).

| | run16 / run17 | run14 / run15 (before the ceiling) |
|---|---|---|
| Replica, 30 goals | **28/30** | 27/30 |
| Replica cost per episode (mean / max) | **$0.0146 / $0.0361** | $0.0228 / $0.0804 |
| Basket goals | **7/24** | 16/20 (5 baskets finished) |
| Complete baskets / declined | 0 / 3 of 6 | 3 / 0 of 5 |
| Basket cost per episode (mean) | $0.031 | $0.051 |

- **Single goals fit the ceiling.** The replica matches the best score so far at 64% of the earlier cost. Every
  episode stayed under $0.0377.
- **Four-item baskets broke under the ceiling.** All 6 stayed under it, but:
  - **Two baskets judged right in run15 were declined after the model was starved.** The model loop ran out of
    budget at steps 32 and 62 of 128 (25 and 14 calls skipped). The forced finish then found one ruled-out line (the
    silent cola can; a shirt for "fabric: polyester") and, by P-H's finish rule, ended the whole basket without a
    purchase. Eight goals run15 had right were lost.
  - **Where the money went.** The heavy plan took $0.012-0.016 (33-43% of the ceiling) at the start, and the loop
    about $0.001 per call. No heavy final check ran; every basket check fell to the light model.
  - **One brief came back as malformed JSON** (an unquoted key). Its recovery goes straight to the heavy model
    (`brief.dear`, $0.023, 62% of the ceiling). That is 1 of 107 episodes in runs 12-17.
  - **The third decline** is the basket the model declined in run08, run11 and run13.

Plan section 24 states the root causes.

### P-L. A pick rule per item, and a targeted final check (December 10, 2026)

Done in the working source, from plan section 23 (R-L1, R-L2).
- **R-L1. A pick rule per item.**
  - The brief now gives each item its own `pick` (cheapest, most, least or any), and `Item.pick` holds it. Twin merges
    keep it.
  - `item_pick(n)` reads it. A single-item request, or a brief whose items carry no rule, keeps the basket's rule.
  - The requirements the prompts read state the rule per item when the items differ, and `ranked_fits` orders an item's
    unproven listings by its own rule.
  - The basket rule (cheapest when any item asks for it) still drives the whole-episode searches, which were not part
    of the measured cause.
- **R-L2. A targeted final check.** The "other listings seen" sample (up to 15 records of up to 900 characters, across
  all items) is replaced, per cart line, by:
  - for an item with a cheapest rule, its read listings cheaper than the line that state nothing against it
    (`cheaper_fits`, up to 5);
  - under most or least, other read listings of the item that no record rules out;
  - for a line no record proves, up to three listings of its item that no record rules out, proven first.

  Each listing is a short record: title, price, stock and its own values for the item's requirements.
  `cheaper_read`, `others` and `showing_order` are gone.

Evidence:
- **Offline, [`checks/picks.py`](checks/picks.py):** 7/7; the previous source has no per-item rule. The cases cover
  per-item rules, the fallback, the per-item requirements text, ranking, the targeted block and short records.
- **Check prompt size**, rebuilt on the recorded final checks of runs 12-15
  ([`analysis/check_prompt_size.py`](analysis/check_prompt_size.py), [output](analysis/check_prompt_size.out)). The
  previous source rebuilds the recorded listings section to within 1%.

  | | Previous source | P-L |
  |---|---|---|
  | Four goals: whole prompt / listings | 18.3k / 10.4k characters | **9.2k / 1.1k** |
  | One goal: whole prompt / listings | 12.3k / 7.2k characters | **5.4k / 0.4k** |

  At four items that is about $0.024 → $0.016 per heavy check. Plan, check and loop together are still about $0.042
  against the $0.0377 ceiling (R-L3).
- **What the block still shows** ([`analysis/check_suggestions_kept.py`](analysis/check_suggestions_kept.py),
  [output](analysis/check_suggestions_kept.out)). Of the 11 listings past checks put into final orders, 8 are still
  shown.
  - The other 3: the shirt (a listing the judge rejects in every run, so a gain); a cheaper cola for an item whose goal
    asks for no cheapest (the line it replaced is also judge-accepted); and an unlabelled sweatshirt.
  - A first draft showed only cheaper listings for a cheapest item and lost the three sweatshirt swaps to the pricier
    listing stating "large". An unproven line now gets its alternatives under any rule.
- **All other checks unchanged:** finish 13/13, items 5/5, interview 4/4, caps 5/5, budgets 7/7, refusals 5/5, order
  gate 5/5, evidence 13/13, ceiling 6/6, decline tasks 3/3. `value_match.py` and `hidden_needs.py` are unchanged.
- **The gate passes:** structural Jaccard 0.901 and prompt Jaccard 0.946 against v8.

### Four-item cost: root causes (analysis, December 10, 2026)

Rule 3 gives every episode $0.0377. fork_2's four-item episodes cost $0.052 on average
([`analysis/basket_cost.py`](analysis/basket_cost.py), [output](analysis/basket_cost.out), all fork_2 paid runs).
- **Where the cost goes, at four items:** the heavy final cart check $0.024, the heavy plan $0.013, the light planner
  loop $0.010.
- **What fills the check:** "other listings seen" is 45-48% of its prompt. It is an untargeted sample of up to 15
  records, each up to 900 characters.
- **R-L1. One pick rule for the whole basket.** Only 1-2 of 4 goals ask for the cheapest, but the brief's single
  `pick` makes all 29 four-item baskets `cheapest`. That turns on the block for every item and orders every item's
  unproven listings by price.
- **R-L2. The block is untargeted.** Of 11 final orders the check changed, 8 took a listing cheaper than the line it
  replaced. The other 3 replaced a line that failed a requirement, which the P-H/P-J code swap now also does.
- **R-L3, open.** Even after R-L1 and R-L2, the plan, the check and the loop exceed the ceiling at four items, so the
  guard drops the later heavy call. Which heavy call to keep needs a paid measurement.

P-L (R-L1, R-L2) is proposed in plan section 23.

### Rule 3: the ceiling and the pre-call check (December 10, 2026)

Done in the working source, from AGENTS.md rule 3 as Kevin clarified it ("one ceiling per episode that holds for any
task mix", option A of the fork session's briefing, confirmed by the user).
- **The ceiling.**
  - `spend_hard` is `SPEND_CEILING`, the smaller of `(0.8 × cap − share × n) / n` for qualifying and the race. With the
    share at $0.0067 per task, it is $0.0377.
  - `spend_soft` is 70% of it, $0.0264. Its proportion to the old $0.078 hard cap was 0.705.
  - Every guard that used them moves with them: the heavy-model gate, the cart check, and loop calls past the base cap.
- **The pre-call check.** Before every model call, including the first (`forbid`), `fits` adds the call's expected
  cost:
  - with an observation: the model's observed cost per request character in this episode, times the request size,
    times 1.25;
  - before the model has been seen: $0.02 for the heavy model, $0.004 otherwise.
  - A call that would cross the ceiling is not sent. A heavy call falls back to the light model where its list allows.
  - Actual reported cost is counted after each call, as before.

Evidence:
- **Offline, [`checks/ceiling.py`](checks/ceiling.py):** 6/6; the previous source 2/6. The cases: the ceiling value; a
  heavy call skipped for the light one; a first light call not sent at the edge; an observed light call that fits is
  sent; a heavy call expected above the room is not sent; reported cost is counted.
- [`checks/caps.py`](checks/caps.py) now sets its spends at 0.8 and 1.2 times the agent's own soft cap: 5/5 on both
  sources. Its old fixed $0.04 is above the new hard ceiling.
- All other checks unchanged: finish 13/13, items 5/5, interview 4/4, budgets 7/7, refusals 5/5, order gate 5/5,
  evidence 13/13, decline tasks 3/3. `value_match.py` and `hidden_needs.py` are unchanged.
- **What it changes on recorded episodes** ([`analysis/ceiling_sim.py`](analysis/ceiling_sim.py),
  [output](analysis/ceiling_sim.out), runs 12-15):
  - It first intervenes in 11 of 60 single-goal episodes, at the final model cart check (6) and the dear audit (5).
  - It intervenes in all 11 four-goal episodes, at the final model cart check (9) and the loop (2).
  - Large tasks must now fit by spending less per item (AGENTS.md). In four-goal episodes the final model check is
    45% of the cost.
- The gate passes: structural Jaccard 0.914 against v8.

### Run-cost rules check (AGENTS.md "Run cost and key refusals", December 10, 2026)

The validator's share is taken as AGENTS.md's conservative $0.0067 per task: $0.20 per 30 tasks, $0.60 per 90.

| Rule | fork_2 working source | State |
|---|---|---|
| 1. Key total at most 80% of the cap | <ul><li>Qualifying: 30 × $0.0228 (run14) + $0.20 = **$0.88** of $1.60</li><li>Race, at race 48's item mix (30/19/25/16 episodes of 1-4 items): $2.93. It is $3.89 of $4.00 if 2- and 3-item episodes cost as much as 1- and 4-item ones (the 2- and 3-item rates come from older builds).</li></ul> | Met. The race margin is thin at the upper bound, and the replica mean is rising (run06 $0.0186, run14 $0.0228). |
| 3. One ceiling per episode for any task mix (clarified December 10) | Ceiling $0.0377 (hard; soft 70%, $0.0264) from `RUN_CAPS`, and a pre-call check of each call's expected cost (working source, below) | Met in the working source |
| 4. Key refusals read as the validator reads them | Definitive only on 403 "key limit exceeded" or 402 "insufficient credits"/"requires more credits" without "can only afford". "Can only afford" retries smaller; other 402s are transient (`27e7ebc49`). | Met. |

### Paid run14 and run15: P-J (December 10, 2026, on the user's instruction)

fork_2 alone (P-A to P-J, `5d737222…`, build `666f8890e`) ran on the R20 qualifying replica (run14) and on the four-goal
baskets (run15).
- **Spend:** $0.685 + $0.286 = $0.971 recorded, against the user's $1.0 cap. No call was refused.
- **The spend watch stopped the basket run at $0.97.** The sixth basket (`t-b47de9595e…`, the one the model declined
  in run08, run11 and run13) did not finish, and run15 has no `summary.json`. Calls in flight at the stop may be
  billed without a record, a few cents at most.
- **The stop also killed the watch and the job's shell.** The scratch watch matched its own command line and the
  job's shell with `pkill -f`. It is replaced by [`forks/fork_1/spend_watch.py`](../fork_1/spend_watch.py), which
  stops only python processes running `fork_eval.py` or `replica_eval.py` with a watched `--out`. It was tested
  offline.
- **Outputs:** [`analysis/paid_compare_pj.out`](analysis/paid_compare_pj.out),
  [`analysis/ruled_paid.out`](analysis/ruled_paid.out),
  [`analysis/accepted_ruled_pj_runs.out`](analysis/accepted_ruled_pj_runs.out).

| | run14 / run15 | run12 / run13 (P-I) |
|---|---|---|
| Replica, 30 goals | 27/30 | 27/30 |
| Basket goals | 16/20 (5 baskets finished) | 16/24 |
| Complete baskets | 3 of 5 finished | 3/6 |
| Cost per episode (mean), replica / basket | $0.0228 / $0.051 | $0.0204 / $0.053 |

- **The cola basket** was correct: the gate held the silent can.
- **The sweatshirt** was swapped to a listing stating large and judged correct, as in run13.
- **The replica's mean cost** has risen over the runs: run06 $0.0186, run12 $0.0204, run14 $0.0228. One run14 episode
  reached the per-episode spend cap.

**Failures:**
- **The single-goal cola ended without a purchase again, through another path.** The brief wrote "pack type: single
  can or single bottle", and the model carted Pepsi ("pack type: single").
  - P-J's checkout gate passed the line.
  - v8's older gap hold (`near_hold`) then held it. It uses `near_need(ident, n)` without the shelf-vocabulary
    condition.
  - The review and decline filters (`near_filter`) held every "single" listing the same way.
- **The sugar-free cola:** the model's pick, a hidden need, as in run12.
- **The glasses** are a decline-correct task. The gate held the model's first two lines (lens colour "transparent",
  then power "0.1-0.4"), and the model's third pick passed.

**Measured** ([`analysis/accepted_ruled.py`](analysis/accepted_ruled.py), now with the older gap test; 47 brief
wordings):

| | Accepted listings held (of 184) | Request-not-met listings held (of 146) |
|---|---|---|
| `near_need` gap as `near_hold` and the filters use it | 9 | 31 |
| The same with the shelf-vocabulary condition | 1 | 29 |
| P-J checkout gate (`ruled_out`, read) | 1 | 127 |

Plan section 21 states the root cause and proposes P-K.

### P-J. Who judges a word difference, and what a swap may pick (December 10, 2026)

Done in the working source, from plan section 20. Implementation exposed a third cause (R-J3) and narrowed R-J1.
- **R-J1. A word difference on a line the model carted.** `ruled_out(..., read=True)` is the reading the checkout gate
  uses for the model's own lines. There the own-attribute clause rejects a listing whose own value lacks the
  requested words only where the shelf's records state those words (`shelf_says`).
  - Without such shelf evidence, "single" for "one can or one bottle" is a question of meaning. The model judged it
    when it carted the line, and the code's word matching is no stronger evidence.
  - The code's own decisions keep the strict rule: fills, `ranked_fits`, the forced finish, a decline with a cart and
    code purchases.
  - A first draft relaxed the rule everywhere. `finish.py` fell to 10/13 and `order_gate.py` to 4/5: "red" was
    bought for "black" at the forced finish, and a multipack for "single".
- **R-J2. An excluded value next to the wanted one.** An excluded value counts only when the listing's own value does
  not also state the wanted part (`excluded_held`). This is the judge's reading of "casual, formal" for "formal, not
  casual".
- **R-J3. The checkout swap picks only proven listings.** With "pack type: one can or one bottle", neither "single"
  nor "multipack" can be ruled out, and P-H's swap took the cheaper unproven one, the multipack. This is the run11
  failure again, under a wording without an excluded clause.
  - Wrong assumption: "among unproven listings, the code's price-ranked pick is better than the model's choice."
  - At the model's checkout, a ruled-out line is now swapped only for a listing `states_needs` proves.
  - Otherwise the checkout is held, and the hold names up to three affordable read listings that nothing rules out
    (as read for the model's lines), so the model chooses.
  - The forced finish keeps P-A's fill order (proven, then not ruled out), because no model is left to choose.

Evidence:
- **Offline, [`checks/evidence.py`](checks/evidence.py):** 13/13; the P-I source 7/13. New cases:
  - the model's "single" line passes the gate for "one can or one bottle", but stays ruled out for code picks;
  - the silent can is held, with the single-pack listing named, not swapped for an unproven one;
  - "casual, formal" passes "formal, not casual";
  - "l" for "large" is still ruled out where another listing states large.
- **All accepted and request-not-met listings under fork_2's 46 brief wordings**
  ([`analysis/accepted_ruled.py`](analysis/accepted_ruled.py), [output](analysis/accepted_ruled_pj.out)):

  | | P-I | P-J, code picks | P-J, checkout gate |
  |---|---|---|---|
  | Accepted listings rejected (of 184) | 11 | 9 | **1** (the dress, P-A verbatim rule) |
  | Request-not-met listings caught (of 133) | 116 | 116 | 114 |

- **All bought lines of the replica-judged runs** ([`analysis/order_gate_check.py`](analysis/order_gate_check.py),
  [output](analysis/order_gate_check_pj.out)):
  - The checkout gate stops 0 accepted lines (strict reading: 1, run13's Pepsi) and 19 request-not-met lines (the same
    as strict).
  - It passes the 2 not-the-best-option lines, where the strict reading stops 1.
- All other checks unchanged: finish 13/13, items 5/5, interview 4/4, caps 5/5, budgets 7/7, refusals 5/5, order gate
  5/5, decline tasks 3/3. `value_match.py` and `hidden_needs.py` are unchanged.
- The gate passes in full: structural Jaccard 0.919 against v8.

### Paid run12 and run13: P-I (December 10, 2026, on the user's instruction)

fork_2 alone (P-A to P-I, `2bedb414…`, build `8b709f608`) ran on the R20 qualifying replica (30 goals, run12) and on
the six four-goal baskets (run13). v8 already has two replica runs and three basket runs.
- **Spend:** $0.613 + $0.318 = $0.93, within the user's $1.0 cap.
- **No refused calls this time.** The runner limits had headroom ($1.2 with four workers, $0.9 with three), and a
  watchdog on the recorded spend would have stopped both runs at $0.97. It did not have to.
- **Outputs:** [`analysis/paid_compare_pi.out`](analysis/paid_compare_pi.out),
  [`analysis/ruled_paid.out`](analysis/ruled_paid.out),
  [`analysis/order_gate_check_pi.out`](analysis/order_gate_check_pi.out),
  [`analysis/accepted_ruled.out`](analysis/accepted_ruled.out).

| | fork_2 run12/run13 | Earlier fork_2 runs | v8 runs |
|---|---|---|---|
| Replica, 30 goals | 27/30 | 28 (run06), 27 (run10, with refused calls) | 27, 26 |
| Long baskets, goals | 16/24 | 13, 16, 18 | 17, 10, 13 |
| Long baskets, complete | **3/6** | 1, 0, 2 | 1, 0, 0 |
| Cost per episode (mean), replica / basket | $0.0204 / $0.053 | | |

**What P-I changed:**
- **The single-goal cola now reaches the gate.** The first page now resolves to `aisle_name`, and the gate held the
  silent can (R-I1).
- **No multipack was swapped in.** In the basket, no stated multipack replaced a silent can (R-I2), and no line was
  carted again (R-I3 did not come into play).
- **The sweatshirt.** In run13 the code swapped "l" for a listing stating large, and the goal was judged correct. Both
  agents had got this goal wrong in every earlier run.

**What failed:**
- **The single-goal cola (`t-3254025544`).** This brief wrote "pack type: one can or one bottle". The model carted
  Pepsi, which states "pack type: single", a listing the judge accepts. The gate held it and the silent can twice
  each, and the episode ended without a purchase.
  - In the basket, the same Pepsi line was held twice and bought only because the step tail exempts the gate.
- **The sugar-free cola (`t-6fd2a792df`).** The model picked the single can, as v8 did in run03. The empirical label
  is a hidden need not found. No gate event was involved.
- **The glasses.** Bought as before; only four records had been read (evidence-limited, by design).
- **The declined basket** is the one v8 declined in run08 and run11. The model found nothing for two of its items.

**Root cause of the cola hold** ([`analysis/accepted_ruled.py`](analysis/accepted_ruled.py)). All judge-accepted
listings were tested under every requirement wording fork_2's briefs wrote, 46 wordings for 30 tasks, with the whole
aisle read.
- `ruled_out` rejects 11 of 184 accepted cases:
  - **8: the last clause, the property's own attribute (`near_need(own=True)`), decides alone.** All 8 are colas
    stating "single" for "one can or one bottle" or "single can or single bottle", and no listing of the shelf states
    the requested words. The clause before it requires exactly that shelf evidence; this one does not.
  - **2: P-I's excluded-clause test.** The listing states "occasion: casual, formal" for "formal, not casual", and the
    judge accepts it.
  - **1: an earlier P-A rule.** A dress states "style: gamis" where other dresses state "elegant".
- Against 133 judge-rejected cases, the own-attribute clause alone catches 3, and in only 1 of them does the shelf
  state the requested value.
- The P-H source rejects the same 8 and the dress, but not the 2 trousers. Before R-I1, the single-goal cola never
  reached these rules.

Plan section 20 states the root causes and proposes P-J.

### P-I. The shelf field, excluded clauses and re-carted lines (December 10, 2026)

Done in the working source, from the three root causes of plan section 19.
- **R-I1. The shelf field.** `category_key` ranks the candidate row fields by:
  1. values listed in the tool schema, as before;
  2. a field name whose head word is a shelf word (aisle, shelf, category, department, section, optionally followed by
     name, label or title);
  3. fewer values;
  4. values that name a brief item;
  5. presence.

  Value length no longer decides. "Keep a decided key" is not done: no measured episode changed its key mid-episode.
- **R-I2. Excluded clauses.** A requirement value is split into its wanted part (outside parentheses, as P-B reads
  it) and its excluded clauses ("not", "no", "non", "without", "never", "nothing", "excluding" at a clause start,
  inside or outside parentheses). A negation governs the rest of its list.
  - `ruled_out` rules out a listing whose own value states an excluded value, then judges the wanted part as before.
  - `states_needs` proves the wanted part when no excluded value is stated.
  - Replacements are chosen through `ranked_fits`, so they pass the same test.
- **R-I3. Re-carted lines.** A line the code replaced and the model carts again is held, counted against the same cap
  (`RULED_HOLDS`, 2). After that the code swaps it again and the checkout goes through. The episode ends without a
  purchase only when nothing read can replace the line.

Evidence:
- **Offline, [`checks/evidence.py`](checks/evidence.py):** 8/8; the P-H source 0/8. The cases:
  - the cola first page (one shelf, one brand) resolves to `aisle_name`, and the silent can is held;
  - stated multipacks are ruled out and a "single" listing is not;
  - the swap picks the single listing over a cheaper multipack;
  - "formal, not casual", "100% cotton, nothing blended" and "slip-on only (no laces, buckles or straps)";
  - a re-carted line is held twice, then replaced.
- **Paid-run episodes ([`analysis/category_key_probe.py`](analysis/category_key_probe.py) on the new source):** all 8
  first pages that resolved to `brand` now resolve to `aisle_name`; the other 122 are unchanged. On the run10 cola
  episode's four read listings, the bought can is now ruled out.
- **No new false stops.** `order_gate_check.py` over all 245 judged lines of run03 to run11 gives the same result for
  the P-H and P-I sources: 0 accepted lines stopped, 19 rejected lines stopped. `value_match.py` and `hidden_needs.py`
  are unchanged. An earlier draft read parentheses into the wanted part and lost proof for four accepted
  "single (one can or one bottle, not a multipack)" listings; now only excluded clauses are read inside parentheses.
- All other checks unchanged: finish 13/13, items 5/5, interview 4/4, caps 5/5, budgets 7/7, refusals 5/5, order gate
  5/5, decline tasks 3/3.
- The gate passes in full: structural Jaccard 0.922 against v8.

### Paid run10 and run11: P-H (December 10, 2026, on the user's instruction)

v8 and fork_2 (P-A to P-H, `cf6388b2…`, build `e9a87e638`) ran on the R20 qualifying replica (30 goals each, run10)
and on the six four-goal baskets of run07 and run08 (run11). Spend: $1.04 + $0.61 = $1.65, within the user's $2.0
cap. Outputs: [`analysis/paid_compare_ph.out`](analysis/paid_compare_ph.out),
[`analysis/ruled_paid.out`](analysis/ruled_paid.out),
[`analysis/order_gate_check_ph.out`](analysis/order_gate_check_ph.out),
[`analysis/category_key_probe.out`](analysis/category_key_probe.out).

**The runs are biased against fork_2.**
- To keep the total under $2.0, the runner limits were set at $1.2 and $0.8.
- The runner reserves a Sonnet-priced upper estimate for every call, and six workers hold several reservations at
  once. So calls were refused well below the limit: 46 in run10 and 54 in run11.
- A refused call reaches the agent as a network error.
- Each run lists fork_2's jobs after v8's, so fork_2 took almost all of the refusals:
  - run10: 17 of 30 fork_2 episodes had 1 to 7 refused calls; v8 had none.
  - run11: all 6 fork_2 episodes and 1 v8 episode had refused calls.
- Earlier runs used limits of $1.5 or more for spends of $0.56 to $0.74, and none of their calls were refused.
- For the next paid runs, set the runner limit at the expected spend plus about $0.6, or use fewer workers.

| | v8 | fork_2 | All replica-judged runs (v8 / fork_2, different builds) |
|---|---|---|---|
| Replica, 30 goals | 26/30 | 27/30 (12/13 over the episodes without refused calls; v8 11/13 on those tasks) | 53/60 / 55/60 |
| Long baskets, goals | 13/24 | **18/24** | 40/72 / 47/72 |
| Long baskets, complete | 0/6 | **2/6** | 1/18 / 3/18 |
| Cost per episode (mean), replica / basket | $0.0186 / $0.054 | $0.0159 / $0.049 | |

**What P-H did.** It acted only in the long baskets: 5 swaps and 2 holds, with no ending without a purchase. Every
goal it touched was judged correct.
- **A dress.** One swap ("style: elegant"); the goal was judged correct.
- **A polyester shirt.** Two lines were held ("fabric: polyester"); the goal was judged correct.
- **The cola.** The swap took out the single can, which states no pack type. It put in a listing that states
  "pack type: multipack", the excluded value. The model undid it, and the code swapped again at each checkout, four
  times in all. The episode used 122 steps. The model then found a single-pack listing, and the goal was judged
  correct.

**What it missed.** In the replica's single goals, P-H never acted, and fork_2 bought two wrong lines that `ruled_out`
rejects once the whole aisle has been read.
- **Glasses.** Only four records had been read, too little shelf evidence. This is by design, and the episode also had
  six refused calls.
- **Cola.** This is a fault: [`analysis/category_key_probe.py`](analysis/category_key_probe.py).
  - The agent decides which row field names the shelf (`category_key`) from value statistics.
  - The first cola page shows four listings of one shelf ("Cola") and one brand ("Vexbelvo"). Both fields have a
    single value, and the tie goes to the longer value, so the brand wins.
  - The item then owns no listings, and every shelf-evidence rule is off for it: P-A's unstated and verbatim rules,
    P-G's statistics and P-H's gate.
  - It resolves this way in 8 of the 9 single-goal episodes of the two cola tasks, for v8 and fork_2. The ninth
    searched "cola single can", whose page shows three brands. Over all 130 single-goal episodes the first page gave
    `aisle_name` 110 times, `brand` 8 and no key 12.
  - Task `t-3254025544` bought the same wrong can in all five single-goal episodes. In the long baskets, the other
    shelves decide the key, and P-H caught that can.
  - The code is v8's own.

Plan section 19 states the root causes and proposes P-I.

### P-H. One evidence test at every order path (December 10, 2026)

Done in the working source, from the wrong-listing analysis below. A cart line that `ruled_out` rejects for its own
item is handled on every path an order can take. Lines whose record was not read, or that have no price, are left to
the existing holds.
- **The model's checkout call.** After the gate reads the cart's records, each such line is replaced in code by that
  item's best-evidence listing that keeps the cart within budget (`ranked_fits`, `plan_affordable`). When no read
  listing can replace it, the checkout is held, at most twice per line, and then the episode ends without a purchase,
  as P-A's rule requires.
- **The forced finish.** The same swap runs before buying. An item left without such a line ends the episode without a
  purchase.
- **Code purchases** (`complete_cart`) refuse a plan with such a line.

Evidence:
- **Replica-judged paid runs** ([`analysis/order_gate_check.py`](analysis/order_gate_check.py)): the test stops 12 of
  15 wrong lines and 0 of 115 accepted lines.
- **Offline** ([`checks/order_gate.py`](checks/order_gate.py)) 5/5; the P-G source 0/5. The cases: a silent line is
  replaced by the proven one; with no replacement it is held twice and then ends without a purchase; a proven line
  passes; the forced finish replaces the line, or ends without a purchase when none is read.
- Other checks unchanged. The gate passes in full: structural Jaccard 0.930 against v8.

### Wrong-listing analysis (December 10, 2026)

The 15 `request_not_met` goals of the replica-judged paid runs are four tasks with the same listing chosen repeatedly
by both agents. The loop model carted each on its own reading, and the model cart check accepted it. Applied to all
147 judged lines, fork_2's `ruled_out` stops 12 of the 15 wrong lines and none of the 115 accepted ones
([`analysis/order_gate_check.py`](analysis/order_gate_check.py), [output](analysis/order_gate_check.out)). P-H, the
same test at every order path, is proposed in plan section 18.

### Step budget analysis (December 10, 2026)

Steps end long baskets, but they do not cost items. In race 48, `sasu_v8` reached and opened every item early. It
spent 42.5% of its four-item steps on next pages, and its declines stopped with steps left and most items uncarted
([`analysis/step_budget.py`](analysis/step_budget.py), [output](analysis/step_budget.out)). In our long baskets every
ordered basket held all four goals. The goals were lost to hidden needs, wrong listings and declines. No step package
is proposed; see plan section 17.

### Paid run09: the question planner alone (December 10, 2026, on the user's instruction)

[`analysis/planner_probe.py`](analysis/planner_probe.py) ran each source's own `plan_lanes` on the replica's seven
hidden-need tasks.
- **Input:** real goal texts, run-25 items and requirements, and the eight cheapest listings read.
- **Call:** the real planner call (Sonnet) through the paid runner's proxy.
- **Records:** `eval/run09-planner-probe/` (`probe.jsonl`, gzip call log). The cost was $0.10 for 14 calls.

| Source | Planner's first pick is a hidden field | Lane's first two hold one |
|---|---|---|
| Before (P-G code ordering from 3 reads, `27e7ebc49`) | 1/7 | 1/7 |
| Now (planner evidence, ordering from 30 reads, `89fe99723`) | 1/7 | 1/7 |

- **No measured gain.** The new prompt moved some picks: the sweater's hidden "neckline" to third, and the cola's
  "packaging type" to second. Only the shirt's "style" was found first, in both.
- **The limit is information.** With about eight listings read, the shelf statistics do not point at the hidden field
  any better than the planner's own reading. The race-48 association (32% reveals for such questions) does not turn
  into a first-question choice at this depth.
- **Kept anyway.** The change is neutral in this probe and offline. It removes the generic list that steered questions
  to `material`, and it brings the gate to a full pass.

### P-G, second form: evidence to the planner (December 10, 2026)

This is option 2 of plan section 15, done in the working source. Run08 showed that P-G's code ordering acts on thin
statistics.

**The key table the planner model reads** now gives, for each key:
- how many of the read listings of that category carry it;
- how many different values it takes;
- "one value on nearly all", when 12 or more listings were read and one value covers 80% or more.

**The planner's ranking instruction** changed:
- **Before:** favour the properties a buyer chooses between first (type or style, form or fit, size, material, colour
  or pattern) and keys carried by most listings.
- **Now:** favour keys that most read listings carry and whose values repeat in a handful of different values; keys
  where nearly every listing differs, or one value dominates, come after.
- **Why:** race 48's `material` questions revealed 5.7%, against 32.4% for such keys.

**P-G's code ordering** now applies only once 30 or more listings of the item were read.
[`checks/hidden_needs.py`](checks/hidden_needs.py) ([output](analysis/hidden_needs_check.out)) gave:

| Read | Code ordering from 3 listings | Before P-G | Now |
|---|---|---|---|
| The whole shelf | 4/7 | 1/7 | 4/7 |
| 16 or 12 cheapest | 0/7 | 1/7 | 1/7 |
| 8 cheapest | 1/7 | 1/7 | 1/7 |

Counts are the replica hidden-need tasks with the hidden field among the first two questions. At 16 and 12 listings,
the code ordering from 3 had lost the planner's hit.

**Checks and gate.**
- The planner's own choice needs a model to measure, so it is not measured offline.
- Other checks are unchanged.
- The gate now passes in full: structural Jaccard 0.938 and prompt Jaccard 0.955 against v8, 0.964 against v1. Version
  0 can be frozen once its acceptance is decided.

### Paid run08: long baskets with P-G (December 10, 2026, on the user's instruction)

v8 and fork_2 (P-A to P-G and the refusal fix, `7cec4cc3…`, build `27e7ebc49`) ran on the same six four-goal
baskets as run07, for $0.70 in all. The output is in [`analysis/paid_compare_long2.out`](analysis/paid_compare_long2.out).

| | v8 | fork_2 | run07 + run08 (v8 / fork_2) |
|---|---|---|---|
| Complete baskets | 0/6 | 0/6 | 1/12 / 1/12 |
| Goals judged correct | 10/24 | 16/24 (+1 unjudged) | 27/48 / 29/48 |
| Declined | 2 | 0 | 2 / 1 |
| Cost per episode (mean / max) | $0.056 / $0.084 | $0.061 / $0.078 | |

- **Hidden needs.** P-G's effect does not show at this size.
  - fork_2's questions named a hidden field 2 times in 18 in both runs, and drew one reveal in each. In run08 it
    asked the cola's "pack type" and got it right.
  - Its statistics come from the listings opened before the first question, about six per item: 24 opened of 72
    rows seen in the episode checked.
  - Only 12% of race-48 result rows carry attributes (10,530 of 87,034), so the race gives it little more. The offline
    check with eight listings read had shown no gain either.
  - It still asked a variant field ("options") and a neighbouring field ("max upload speed" where download speed was
    hidden).
- **Run-to-run spread is large.** v8 went from 17/24 to 10/24 goals on the same baskets. Twelve episodes per slot do
  not separate the agents. fork_2 is ahead on goals (29 against 27) and declines (1 against 2).
- **Cost.** fork_2's mean rose to $0.061 per four-item episode, against $0.046 in run07, and one episode reached the
  $0.078 hard cap. That is above the race run budget's share ($0.0556) for the longest tasks. The race estimate is
  still within $5: four-item tasks are about a sixth of race 48. Keep it in view.

### Key refusals and run cost (December 10, 2026, after Kevin's validator analysis)

Kevin's [validator 77916de analysis](../../notes/public-validator-77916de-impact-2026-12-10.md) and
[briefing](../../notes/wesley-cost-cutoff-briefing-2026-12-10.md) found that fork_2, like every line, read refusals
more broadly than the provider and the validator do.

**Refusal handling** (done in the working source).
- **The root cause:** any model-call 402 was retried and then stopped all inference for the episode (`no_credit`),
  while a 403 "key limit exceeded" was not taken as a spent key.
- **The validator's rule:** only 403 "key limit exceeded" and 402 "insufficient credits" or "requires more credits"
  without "can only afford" mean a spent key.
- **Now:**
  - Only those stop inference.
  - A 402 "can only afford N" retries the call once with 80% of N tokens, or skips that call when N is under 256.
  - Any other 402, such as an in-flight reservation, is waited on and retried as before, without stopping the
    episode.
  - Environment-call 402 still ends the episode: the agent docs define it as the run budget spent.
- **Check:** [`checks/refusals.py`](checks/refusals.py) 5/5. The P-G source scored 3/5: it stopped the episode on a
  "can only afford 100" after four same-size retries, and kept calling after a 403 key limit.

**Run cost with the validator's share.** The validator's shopper calls are billed to the same run key, about $0.13
per 30 tasks (Kevin's estimate from X0 v33).
- **Qualifying:** fork_2 cost $0.558 per 30 tasks on the replica (run06), about $0.69 with that share, against the $2
  cap.
- **Long four-item baskets:** fork_2 cost $0.046 per episode (run07, slot X1). The $0.056 in Kevin's table is the v8
  control slot.
- **Race:** P-E's extra loop calls stop at the $0.055 soft cap. A race run with 60 multi-item tasks at that cap, plus
  30 single-item tasks at about $0.02 and the shopper's share, stays near $4.3 against the $5 cap.

### P-G. Ask where needs hide (December 10, 2026)

Done in the working source. Each item's first two questions now go to properties of its own shelf that meet all of:
- at least half of the read listings state it;
- it takes 2-12 distinct values;
- its values repeat (distinct values at most 75% of the listings that state it);
- no single value holds 80% of those listings;
- the request has not settled it.

They are ordered by coverage. The model's picks follow, and each key is counted once per listing.

Evidence:
- **Race 48** ([`analysis/reveal_by_property_dominance.py`](analysis/reveal_by_property_dominance.py),
  [output](analysis/reveal_by_property_dominance.out)): questions on such properties revealed a firm need 32.4% of the
  time (429 questions), against 7-12% for the rest; +13.8 points within task over 40 tasks.
- **Replica's seven hidden-need tasks** ([`checks/hidden_needs.py`](checks/hidden_needs.py),
  [output](analysis/hidden_needs_check.out)):
  - With the whole shelf read, the hidden field is among the first two questions in 4/7 tasks (before: 1/7).
  - With only the eight cheapest read, it is in 1/7 (before 1/7), and first in 1/7 (before 0/7).
- Other checks unchanged: finish 13/13, items 5/5, interview 4/4, caps 5/5, budgets 7/7, decline tasks 3/3.
- **Limits:**
  - Small samples weaken the statistics.
  - A meta property that does split the shelf, such as `warranty type`, can still come first.

### P-F. Per-item budgets (December 10, 2026)

Done in the working source.
- The brief's items carry their own price limit (`budget`, or null). The whole-order `budget` is filled only when the
  request states a limit for the whole order.
- With several items, each item's own limit becomes its price requirement (`price: at most <limit / quantity>`). Every
  check Sasu already applies to price requirements then holds it: search caps, proof, the ruled-out test, fills.
- A whole-order budget equal to one item's own limit is that limit read twice, and is dropped.
- With one item, a limit written on the item becomes the budget.
- Requests with a single total behave as before.

Evidence:
- The paid comparison: a brief total below the sum of the item budgets declined 7 of 11 baskets, against 2 of 28 read
  correctly.
- [`checks/budgets.py`](checks/budgets.py) 7/7. Before: 5/7. It declined when the total was read as one item's limit,
  and it bought over an item's own limit.
- Other checks unchanged: finish 13/13, items 5/5, interview 4/4, caps 5/5, decline tasks 3/3; `value_match.py` still
  picks a correct listing in 17 of 27 tasks.
- Gate: nothing added. Structural Jaccard 0.950 and prompt Jaccard 0.971 against v8.
- The tool's 0.98 ceiling still fails against the ancestor v1, by prompt Jaccard 0.981.

### Long basket world (December 10, 2026)

[`forks/fork_1/replica_basket.py`](../fork_1/replica_basket.py) is shared test tooling. It is run with
`fork_eval.py --replica-basket N` and `--replica-variants`, by default `race48_contract`.

**Why.** The short basket world joins R16 goals whose invented stores hold a handful of listings, so baskets end in
at most 38 steps. In race 48 ([`analysis/race48_shape.py`](analysis/race48_shape.py),
[output](analysis/race48_shape.out)), `sasu_v8`'s four-item episodes took:
- a median of 84 steps;
- 65 result pages;
- about 290 distinct listings;
- searches counting about 77 results.

**What it is.** One replica world serves the real catalogue, the recorded search pages and the real detail records.
- **Goals:** 4 (or 3) qualifying goals whose correct ending is an order, each from its own aisle. This gives 6
  four-goal baskets or 9 three-goal baskets.
- **Request:** each goal's own budget and pick sentence is kept. The basket has 3 messages and 30 steps per item
  plus 8, which is 128 for four items.
- **Store variants:** text records, wrapped observations, a renamed contract and a pacing shopper.
- **Shopper:** a message goes to the goal whose product it names, and that goal's replica shopper answers, so its
  hidden need can be revealed.
- **Judge:** each line goes to the goal of its aisle. Each goal's replica judge decides that line: empirical labels,
  then validated rules.

**Checked offline.**
- Scripted orders: four correct lines make a complete basket; one wrong line fails only its goal; a missing line
  leaves the basket incomplete; a decline is recorded as one.
- With the variants on, the renamed search tool answers with text records.
- A router question reveals the router goal's hidden need ("maximum download speed fixed at 100-499 mbps"), and a
  cola question reveals the cola goal's (pack type single).
- A dry run of the six four-goal baskets through `fork_eval.py` raised no error.

**Paid run07 (December 10, 2026, on the user's instruction).** v8 and fork_2 (P-A to P-F, `5dc04476…`, build
`2ce56352a`) ran on the six four-goal baskets, for $0.62 in all. The output is in
[`analysis/paid_compare_long.out`](analysis/paid_compare_long.out).

| | v8 | fork_2 |
|---|---|---|
| Complete baskets | 1/6 | 1/6 |
| Goals judged correct | 17/24 | 13/24 (+1 unjudged) |
| Declined | 0 | 1 |
| Cost per episode (mean / max) | $0.056 / $0.075 | $0.046 / $0.058 |

- **P-E's question.**
  - Steps end long baskets: 5 of 12 episodes used 124-125 of the 128 steps.
  - The clock never neared the 300 s schedule (wall max 148 s), and no call or spend cap was hit.
  - The time schedule is therefore not the binding limit in these baskets.
- **P-D in real runs.**
  - v8 named two two-property questions in every episode. It drew pacing complaints and spent its three messages
    on two items.
  - fork_2 asked three different items with one property each in every episode.
  - In basket 3 that drew the shirt's hidden need ("style: basic"). fork_2 completed the basket; v8 failed that goal.
- **The main miss is hidden needs not drawn out** (`needs_not_found`). With three messages for four items, the
  property asked is often not the hidden one: "max upload speed" was asked where "maximum download speed" was hidden.
- **fork_2's decline (basket 6).** The model searched until step 120 without finding the jam ("large serve pack",
  665 cents) and asked to decline. P-A filled the Mary Janes with a proven listing but had no read candidate for the
  jam, with four steps left. v8 found the jam on its search path.
- **v8's spend** averages $0.056 per four-item episode, at the race run budget's share ($0.0556). fork_2 averages
  $0.046.
- **Replica caveat.** The replica's pacing shopper counts "or" inside an item's name ("sweater or cardigan"), so a
  one-property question can draw a pacing complaint. Whether the race shopper does the same is unknown.
- **Size.** Six baskets per slot cannot separate the two agents. The direction from the traces is that P-D works, and
  that steps and hidden needs are what remain.

## Paid comparison (December 10, 2026, on the user's instruction)

The unmodified public v8 (control, `control/agent_v8.py`) and the working source with P-A to P-E (`8eb1e775…`, build
`942d9e83f`) ran on the same goals. The comparison is in [`analysis/paid_compare.out`](analysis/paid_compare.out),
and the records are in `eval/`. Call logs are gzip-compressed; staged artifacts are left out, because they equal the
committed sources by hash. Total spend was $2.37.

| Run | World | v8 | fork_2 | Cost per episode (v8 / fork_2) |
|---|---|---|---|---|
| run03, run06 | R20 qualifying replica, 30 goals | 27/30 | **28/30** | $0.0174 / $0.0186 |
| run04 | 2-goal baskets, race-48 form (text records, wrapped) | **13/15** | 11/15 | $0.0168 / $0.0175 |
| run05 | 3-goal baskets, race-48 form | 8/10 | 8/10 | $0.0213 / $0.0185 |
| run01, run02 | void: the runner failed on batched actions | - | - | - |

- **Void runs.** The local worlds took one action per call, and Sasu's batched `actions` request crashed every basket
  episode of both slots. `fork_eval.py` now answers a batch with HTTP 422, and the agent sends the actions one at a
  time (`34785bc2f`).
- **The basket difference comes from the shared brief.**
  - The basket world states one budget per item, and Sasu's brief holds one budget.
  - When the brief read a total lower than the sum of the item budgets, v8 declined 3 of 5 such baskets and fork_2 4
    of 6. When it read the sum, v8 passed 14 of 15 and fork_2 12 of 13.
  - fork_2 drew the low reading more often in run04 (5 against 2).
  - fork_2's one incomplete three-goal basket followed a brief that filed "would have to arrive before the 15th" as a
    wish.
  - At these sizes the packages' effect on baskets is not separable from the brief's sampling.
- **What ended the loop.** In every episode of both slots the episode ended inside the model loop. No time, loop-call
  or spend cap was hit; basket wall time p90 was 55-64 s.
  - These baskets are shorter than race 48's long baskets (at most 38 steps used here), so the race-48 early declines
    remain unexplained.

## Versions

Each `agent_vN.py` holds the exact deliverable bytes of one completed version, and `agent_vN.json` records its build
commit, source, bytes, SHA-256 and gates. Version files and their records are never edited. Later evaluations and
submissions are added to this table and to their own ledgers, which name the version file.

| Version | Completed | Build | Commit | Bytes | SHA-256 | Gates | Paid evaluations | Submissions | Status |
|---|---|---|---|---|---|---|---|---|---|
| [v0](agent_v0.py) ([record](agent_v0.json)) | 2026-12-10 | P-O2 | `68bde42af` (source of `34f9184b4`) | 747,005 | `7c605e8d4027bafa6c90eef80ef7cd4469eb07f479439704c55aac6a6febfdb6` | <ul><li>Record: pass</li><li>No security fault, identity finding or explanatory text</li><li>Accepted collisions: the common words "free" and "single" as identifiers and strings</li><li>Structural Jaccard 0.890 against `sasu_v8`</li></ul> | <ul><li>run22, R20 qualifying replica, these exact bytes: 28/30 plus 1 unjudged, $0.0142 per episode (max $0.0307)</li><li>The baskets were measured on the sources before it: run20 (P-N) 15/24 goals; R-O1 and R-O2 do not change basket paths</li></ul> | `emerald`/`hot2` (UID 188), agent `train`, version `06b1a93e-1129-7e5d-8000-8f587de472cd`, 2026-12-10 11:58 UTC: accepted ([ledger](../../notes/submissions/fork2-v0-emerald-hot2-2026-12-10/README.md)) | Submitted and accepted; race 50 qualifying: `ELIGIBLE`, **0.9333** (28/30 in both runs; failures `t-fc0b16b797` twice, `t-6d9462687c`, `t-108fbf1075`). <ul><li>Run-cost rules: ceiling $0.0377 with a pre-call check (rule 3), and key refusals read as the validator reads them (rule 4)</li><li>Projection with the validator's share: qualifying $0.63 of $1.60; race about $2.29 of $4.00 at race 48's item mix, taking $0.021 for every multi-item episode</li></ul> **Race 50 (completed 01:40 UTC on December 11): raw 0.3389, rank 108 of 171; anchor 0.3776 (delta -0.0387); weighted 0.3514 with races 48 and 49 seeded at -0.02; eliminated in race 50.** `sasu_v8`, its source, scored 0.3778 (rank 32) in the same race. |
| [v1](agent_v1.py) ([record](agent_v1.json)) | 2026-12-10 | U1 (packages 1-7 of the [train v2 plan](update-plan-train-v2-2026-12-10.md); [build log](next-version-log.md)) | `cda1bd9c2` | 760,060 | `a98e7064b554081faa8537d55f0c3301585aece1647fa9e14d76b1f605384f2d` | <ul><li>Record: pass</li><li>No security fault, identity finding or explanatory text</li><li>Accepted collisions: the common words "free" and "single", as in v0</li><li>Structural Jaccard 0.864 against `sasu_v8`</li></ul> | <ul><li>run27, R20 qualifying replica, these exact bytes: 28/30, $0.0138 per episode, no credit refusal</li><li>run28, six four-goal replica baskets, these exact bytes: 20/24 goals, 4 complete (v0's source, run20: 15/24, 2)</li><li>Earlier guards on the packages: run23-run26 (build log)</li></ul> | none | **Not submitted (user decision, December 11, 2026, after race 50).** Its packages target replica-level causes and none targets the race's first cause; the next version is planned in [update-plan-agent-v2-2026-12-11.md](update-plan-agent-v2-2026-12-11.md). |
| [v2](agent_v2.py) ([record](agent_v2.json)) | 2026-12-11 | U2: A' (a distinct lead in every message) and E (a check refusal the code's own proof contradicts is overruled), from the [agent_v2 plan](update-plan-agent-v2-2026-12-11.md) ([build log](build-log-agent-v2.md)) | `c26b17523` | 761,788 | `e6d9c0c120d4b2e4b70cab4fc022b60c23917171bee55a9099836cec4b7500c0` | <ul><li>Record: pass</li><li>No security fault, identity finding or explanatory text</li><li>Structural Jaccard 0.859 against `sasu_v8`</li><li>New checks: `race_shopper` (points revealed: mechanism 81%, race-49 calibration 44%, race-50 calibration 54%, against v1's 81%, 39%, 48%), `check_overrule` 5/5</li></ul> | <ul><li>run33, R20 replica, these exact bytes: 29/30</li><li>run34, six four-goal baskets, these exact bytes: 19/24 plus 1 unjudged (a twin of a correct listing), 4 complete</li></ul> | none | Not submitted. Superseded by v3: Wesley's review of v2 found it not ready (E's F1-F3, F4 inherited from v0; [review](../../notes/review-fork2-v2-2026-12-11/README.md)) |
| [v3](agent_v3.py) ([record](agent_v3.json)) | 2026-12-11 | U3: v2 plus E' (strict, exact, fail-closed overrule), A'' (plan-order lanes, per-item leads, fresh fillers), H (a heard need whose property the reply does not name is dropped), P-cost (input and output projected apart) and P-gate (no choose-stage re-ask after a hold reply), from the [agent_v3 plan](update-plan-agent-v3-2026-12-11.md) ([build log](build-log-agent-v3.md)) | `1aaac159a` (frozen at `43b8fe406`) | 765,785 | `d16586b82345581c5a0528edf6c5b6b66a826b17a47a9573ff429c5dbd2dc604` | <ul><li>Record: pass</li><li>No security fault, identity finding or explanatory text</li><li>Structural Jaccard 0.846 against `sasu_v8`; team check at most 0.012</li><li>All 21 existing checks pass; new checks: `overrule_strict` 20/20 (v2 5/20), `heard_named` (78/78 true needs kept, 15/15 invented dropped), `cost_replay` (runs 25-34: 0 ceiling overshoots, v2's rule 1), `ceiling` 7/7 with the run25 case (v2 6/7)</li><li>`race_shopper` as v2: 81% / 44% / 54%</li></ul> | <ul><li>run37, R20 replica, these exact bytes: 25/30 plus 1 unjudged twin of a correct listing (26/30), below the 27/30 guard</li><li>run38, six four-goal baskets, these exact bytes: 16/24 plus 1 unjudged, 2 complete, below v2's run34</li><li>No loss involves a v3 mechanism; the user accepted the adjudication (build log). run35 and run36 were contaminated by the runner's spend limit</li></ul> | none | **Submission candidate** (user decision, December 11). Before upload: Wesley's short review of the v2-to-v3 change, the wallet and hotkey check (`emerald`/`hot2`), the user's decision |
| [v4](agent_v4.py) ([record](agent_v4.json)) | 2026-12-11 | U4: v3 plus D1 (the cheapest pick decided by code over strictly proven listings), D2 (no ending without a purchase while a proven basket exists), D3 (search for a listing that states a requirement before ordering a silent line), D4 (code checks of the request reading, one re-reading), D5 (heard needs grounded in their question and answer; replaces H) and D8 (nested tool schemas), from the [direction](update-direction-2026-12-11.md) and the [agent_v4 plan](update-plan-agent-v4-2026-12-11.md) ([build log](build-log-agent-v4.md)) | `da24511fc` | 783,460 | `d95a7a0ce80b4e543a2b50f53dc1bf74c6fce1fb172bb6fb17f2df73b50eee46` | <ul><li>Record: pass</li><li>No security fault, identity finding or explanatory text</li><li>Structural Jaccard 0.823 against `sasu_v8`; team check at most 0.012</li><li>Decision replays: `pick_code` 9/9, `no_wrong_decline` 3/3 (v3 1/3), `silent_search` 2/2, `brief_conflicts` (4 of 252 recorded readings flagged, all real), `heard_named` (83 true needs kept, v3 drops 4 value-only), `nested_schemas` 7/7 (v3 2/7)</li><li>All 25 earlier checks pass unchanged; `race_shopper` as v3</li></ul> | <ul><li>run39, R20 replica: 27/30 (measured on `0681895d…`, before the `brief.check` registration fix, whose path did not run there)</li><li>run40 and run41, six four-goal baskets: 15/24 plus 1 (basket 2 starved by D4's heavy re-reading, fixed) and, on these bytes, 14/24 plus 1</li><li>No loss involves a v4 mechanism; within v1-v3's range</li></ul> | none | **Not a candidate.** Wesley's review of the v3-to-v4 change (`a9affe23d`) found eleven code defects (C1-C11), all confirmed by the builder's assessment (build log, last section); superseded by v5 |
| [v5](agent_v5.py) ([record](agent_v5.json)) | 2026-12-11 | U5: v4 with the review's eleven findings removed at their cause (F1 D2 through the checkout's own checks, F2 line ownership and verified swaps, F3 union branches by discriminator and no value rewrite, F4 D4 asks and never overrides, F5 heard needs grounded by numbers, inflections and the named property), plus V1 (strict proof bound to the aisle's vocabulary), V2 (the order of authority, including the model's re-cart of a swapped-out line) and V3 (a general D1-D3 replay), from the [agent_v5 plan](update-plan-agent-v5-2026-12-11.md) ([build log](build-log-agent-v5.md)) | `7a95eff29` | 795,366 | `b5fd377ce3738ced0cd0b88e815105da956e34260809a7709f48b617fdde36a3` | <ul><li>Record: pass</li><li>No security fault, identity finding or explanatory text</li><li>Structural Jaccard 0.808 against `sasu_v8`; team check at most 0.0124</li><li>The review's cases (`review_v4_cases`) 65/65 (v4 26/55); `no_wrong_decline` 5/5 with run35's decision point; `vocab_binding` (6 more readings proven, 0 `request_not_met` listings newly proven); `d123_replay` over 228 recorded episodes (0 correct orders lost, 5 gained); `heard_named` 83/83 and 11/11; `overrule_strict` 20/20</li><li>All earlier checks pass</li></ul> | <ul><li>run42, R20 replica, these bytes: 28/30</li><li>run43, six four-goal baskets, these bytes: 19/24, 0 unjudged</li><li>No loss involves a v5 mechanism; within v1-v4's range</li></ul> | none | **Not a candidate.** Wesley's review of the v4-to-v5 change (`d438c3793`) found V1's binding creating false strict proofs (B1) and seven other defects; the builder's assessment (build-log-agent-v5.md, last section) confirmed B1-B4, B6 and B8 and partly B5; superseded by v6 |
| [v6](agent_v6.py) ([record](agent_v6.json)) | 2026-12-11 | U6: v5 with the fixes for Wesley's v5 review: V1 binds only with property evidence (B1, B2), a heard need stands only on a stated value (B3), re-read item budgets paired by name (B4), a held approval lasts one step (B5), cart replies absorbed and a false success flag a refusal (B6), constants and integer types (B8) ([build log](build-log-agent-v6.md)) | `c65c124ef` | 796,696 | `2b0bde153b6d70559a88d5a16272420bb067f0f85d098b3aaef7d190e240bb14` | <ul><li>Record: pass</li><li>No security fault, identity finding or explanatory text</li><li>Structural Jaccard 0.805 against `sasu_v8`; team check at most 0.0124</li><li>`review_v5_cases` 14/14 (v5 1/14); `review_v4_cases` 63/63; `vocab_binding` with decline-correct tasks and a whole-vocabulary sweep (41 bindings, 0 without property evidence); `d123_replay` (0 correct orders lost, 5 gained); `heard_named` 83/83 and 11/11</li><li>All earlier checks pass</li></ul> | <ul><li>run44, R20 replica, these bytes: 27/30</li><li>run45, six four-goal baskets, these bytes: 15/24, 0 unjudged</li><li>No loss involves a v4-v6 mechanism; within v1-v5's range, below v5's runs</li></ul> | none | **Replaced as the candidate by v8** (user decision, December 11, about 15:30 UTC). v6 had been the race-51 candidate since its review |
| [v7](agent_v7.py) ([record](agent_v7.json)) | 2026-12-11 | U7: v6 plus R1 (a hold or refusal at the approval step is remembered for its basket and never turned into a purchase without a later yes) and R2 (the late review names and buys only lines that strictly prove every requirement), from the [agent_v7 plan](update-plan-agent-v7-2026-12-11.md) ([build log](build-log-agent-v7.md)) | `c0d0fc959` | 799,465 | `8ede13d9dff857e7a668c66cd8dcdce2440e0f92f7aa4d74f1ccf9143f883dfb` | <ul><li>Record: pass</li><li>No security fault, identity finding or explanatory text</li><li>Structural Jaccard 0.798 against `sasu_v8`; team check at most 0.0124</li><li>`authority_r1_r2` 6/6 (v6 1/6); `review_v5_cases` 14/14; `review_v4_cases` 63/63; `d123_replay` (0 lost, 5 gained)</li><li>All earlier checks pass</li></ul> | <ul><li>run46, R20 replica, these bytes: 25/30 plus 1 unjudged (bottom of the range)</li><li>run47, six four-goal baskets, these bytes: 19/24 plus 1 unjudged</li><li>R1 and R2 did not act in either run; no loss involves a v4-v7 mechanism</li></ul> | none | **Not a candidate.** Wesley's review of v7 (`1845f825f`) found that R1 turns a consent at the approval step into no purchase (F1) and that the late review misreads "item N" keys (F2); both confirmed (build-log-agent-v7.md, last section); superseded by v8 |
| [v8](agent_v8.py) ([record](agent_v8.json)) | 2026-12-11 | U9 (built after a v8 draft that was never frozen): v7 with the v7 review's fixes. A refusal at approval is read from the shopper's own reply by one grammar on both paths (an interjection "no", "don't order", "not yet", "wait"), and only a recorded refusal vetoes an order. The gate model's hold and told are re-checks, as in v6. The late review reads "item N" keys ([build log](build-log-agent-v8.md); the draft's: [build-log-agent-v8-draft.md](build-log-agent-v8-draft.md)) | `a50e257d4` | 799,695 | `1dab23efda5ac369ae9c0045b50c0ef3b59fd5c3e0b88b7b5454d1c705adf5cd` | <ul><li>Record: pass</li><li>No security fault, identity finding or explanatory text</li><li>Structural Jaccard 0.798 against `sasu_v8`; team check at most 0.0124</li><li>`authority_r1_r2` 13/13 (v7 8/13, v6 6/13); `review_v5_cases` 14/14; `review_v4_cases` 63/63; `d123_replay` (0 lost, 5 gained)</li><li>All earlier checks pass</li></ul> | <ul><li>run50, R20 replica, these bytes: 29/30</li><li>run51, six four-goal baskets, these bytes: 20/24, 0 unjudged</li><li>Both at the top of the range; the order-stage gate did not run</li></ul> | none | **Submitted** on `emerald`/`hot2` as `train` version 2 (`06b1c18e-4993-77b8-8000-9f3b3fb20d6a`, December 11, 15:38 UTC), after Wesley's review of the v7-to-v8 change (`ff6b6482c`: fit to replace v6) and the user's decision. `ELIGIBLE`, qualifying score 0.8834; no pin needed ([ledger](../../notes/submissions/fork2-v8-emerald-hot2-2026-12-11/README.md)) |
| [v9](agent_v9.py) ([record](agent_v9.json)) | 2026-12-11 | U10: v8 with the [agent_v9 plan](update-plan-agent-v9-2026-12-11.md) (Wesley's post-qualifying review and Codex's review). The replica's one-subject shopper (I1). The interview: one settle rule, step messages that name their property, twin keys together, and consecutive blocks chosen by measured yield (I2-I5; I2's no-preference half withdrawn). One basket check on every purchase path, with re-checks at approval, D2's choose step, the code's approval question and a message-only proof of approval (P1-P5). Grounded hearing with units, item ownership and withdrawals (H1, H2). A soft title preference (Q6) ([build log](build-log-agent-v9.md)) | `994bd9ea2` | 815,534 | `84ad97c03234f468e8cbf1b88c287f4008fba5101af445b4adadc73ac2d3a43d` | <ul><li>Record: pass</li><li>No security fault, identity finding or explanatory text</li><li>Structural Jaccard 0.778 against `sasu_v8`; team check at most 0.0124</li><li>`purchase_validation` 7/7 (v8 1/7); `hearing_layer` 13/13 (v8 6/13); `approval_proof` 4/4 (v8 3/4); `title_preference` 3/3; `twin_pair` 2/2; `lead_allocation` 23/32 and 23/32 (v8 19 and 20); `settle_replay` 2/2</li><li>All earlier checks pass</li></ul> | <ul><li>run53 (calibration of the new replica, v0, v8 and v6): partly met</li><li>run54, subject-shopper replica, one change earlier (`2f087ea7`): 25/30, held-back reveals 4/8 (v8 26/30 and 3/8)</li><li>run55, six four-goal baskets on the same replica: 3/6 complete (v8 run56 3/6)</li><li>No regression traced to a v9 change</li><li>probe05 (HEAR): 0 of 7 reading errors</li></ul> | none | **Not a candidate as it stands.** Codex's and Wesley's reviews (`eba6e5969`, `0e5d40e40`) found new defects: the title preference demotes the cheapest correct listing (V1); choose-stage and order-stage step messages are rewritten (V2, V3); different-property twins are paired (V4); and the `finish` repair runs after the approval. These are confirmed in [assessment-kevin.md](../../notes/review-fork2-v9-2026-12-11/assessment-kevin.md). v8 stays the submitted version |
| [v10](agent_v10.py) ([record](agent_v10.json)) | 2026-12-11 | U11: v9 with the fixes for Codex's and Wesley's v9 reviews and the approval rules the user adopted, from the [agent_v10 plan](update-plan-agent-v10-2026-12-11.md) (drafted as v9.1, renamed so that version and file match). Q6 removed (F1); the shelf-offer rewrite and the fixed approval question only for their own steps (F2, F3); repair before the approval (F4); twins on store evidence (F5); the gate's reading grounded by value (F6); one basket check on every terminal path (F7); D2's choose step keeps the shopper's pick (F8); low items (F9); approval proved by an order question, deferrals held, confused replies re-asked, a silent check tested by the code (F10-F12) ([build log](build-log-agent-v10.md)) | `800361b4e` (source bytes from `b9f8803c3`) | 824,536 | `6babc4a0f11c745ba6dc645c32df3acd04b854693b990b8bbd963d335648f0cb` | <ul><li>Record: pass</li><li>No security fault, identity finding or explanatory text</li><li>Structural Jaccard 0.766 against `sasu_v8`; team check at most 0.0125</li><li>`review_v9_cases` 23/23 (v9 3/23); `twin_pair` 5/5; `hearing_layer` 14/14; `approval_proof` 4/4; `purchase_validation` 7/7; `lead_allocation` 23/32 and 23/32; `settle_replay` 2/2; `d123_replay` gains 7</li><li>All earlier checks pass</li></ul> | <ul><li>Subject-shopper replica: run57 28/30, run59 24/30, run61 (these bytes) 27/30; held-back reveals 6, 3, 6 of 8 (v8 26/30 and 3/8)</li><li>Baskets: run58 18/24 goals, run60 20/24 (v8 run56 16/24), none declined</li><li>run61's last five episodes had 10 calls refused by the cap</li></ul> | none | **Not a candidate as it stands.** Codex's and Wesley's reviews (`396298da5`, `13057b746`) confirm the v9 findings fixed and find new defects: a correct line read as a stray and an empty cart checked out (W1); non-offer choose steps rewritten (W3); stop words and exclusions read as picks (W4); normalised gate readings dropped (W5); the ten-times rule waiving a same-unit cap. These are confirmed in [assessment-kevin.md](../../notes/review-fork2-v10-2026-12-11/assessment-kevin.md). v8 stays the submitted version |
| [v11](agent_v11.py) ([record](agent_v11.json)) | 2026-12-12 | U12: v10 with the fixes for Codex's and Wesley's v10 reviews, from the [agent_v11 plan](update-plan-agent-v11-2026-12-12.md). G1: the purchase boundary. A single item owns every line, additive tools mend counts, every dispatch is checked, and the ten-times rule applies only on unit evidence. G2: the shelf-offer rewrite only for an offer step with a bare question; the approval read by its role. G3: picks only by a positive naming among the offered listings; gate readings grounded with polarity. G4: a deferral released only by a yes; `silent_check` only on a genuine contradiction. G5: the reserve, the approval bound to the total, unknown calls and failed sends, MB/s. G6: `review_v10_cases` and `step_wordings` ([build log](build-log-agent-v11.md)) | `49e33edaa` (source bytes from `75dfb5576`) | 835,888 | `731d6dfa20f6e757e1e12ed7fddcbac6e905ac320eddc7cfa4c42370991707bb` | <ul><li>Record: pass</li><li>No security fault, identity finding or explanatory text</li><li>Structural Jaccard 0.756 against `sasu_v8`; team check at most 0.0126</li><li>`review_v10_cases` 25/25 (v10 0/25); `review_v9_cases` 23/23; `step_wordings` (55 offer wordings placed, none twice); `lead_allocation` 23/32 and 23/32; `settle_replay` 2/2; `d123_replay` gains 7</li><li>All earlier checks pass</li></ul> | <ul><li>run62, subject-shopper replica, these bytes: 28/30, held-back reveals 5/8 (v8 26/30, 3/8); the pack-type cola correct for the first time</li><li>run63, six four-goal baskets, these bytes: 19/24 goals plus 1 unjudged, none declined (v8 16/24)</li><li>No call refused by the cap</li></ul> | none | **Not recommended for submission.** After race 51 (v8 eliminated, `sasu_v8` first), Codex's, Wesley's and Kevin's Claude-session reviews (`7958d9f6c`, `86e26c9b3`, `ed9540d08`) find the root cause in the line's process: no `sasu_v8` control after run11, a qualifying-world instrument, P-D and the `ruled_out` veto kept unchanged into v11. They also find new v11 purchase-path defects. See [assessment-kevin.md](../../notes/review-fork2-v11-2026-12-12/assessment-kevin.md) |
| [v12](agent_v12.py) ([record](agent_v12.json)) | 2026-12-12 | U13: v8 with the source's question width and lead rules, from the [agent_v12 plan](update-plan-agent-v12-2026-12-12.md). C1 removes P-D (one property per question in several-item tasks, the one fork_2 defect race data confirm in two races). C2 reverts A' (`lead_first`) to the source's lead rule. v9-v11 are not carried ([build log](build-log-agent-v12.md); analysis: [failure-mechanisms-race51-2026-12-12.md](analysis/failure-mechanisms-race51-2026-12-12.md)) | `004f7e576` | 798,660 | `4569ca72a1b252ca849e031ebccbe165378e383431b29c188152ac7a21902dc5` | <ul><li>Record: pass</li><li>No security fault, identity finding or explanatory text</li><li>Structural Jaccard 0.801 against `sasu_v8`; team check at most 0.0124</li><li>`source_width` 10/10 (v8 0/10); every other offline check gives v8's output, except `interview` 1/4 (P-D's premise, no longer a gate)</li><li>Recorded: `lead_allocation` 23/32 and 23/32 (v8 19, 20); `race_shopper` calibrated 39% / 48% (v8 44% / 54%)</li></ul> | <ul><li>run64, subject-shopper replica, these bytes: 30/30, held-back reveals 7/8 (v11 28/30, 5/8; v8 26/30, 3/8)</li><li>run65, six four-goal baskets, these bytes: 20/24 goals, 4/6 complete, none declined (v11 19/24; v8 16/24). Correction (December 12): the gain over v8 is basket 6 alone, which has no known hidden need and which v8 declined; baskets 1-5 match v8 and v11 outcome by outcome</li><li>No call refused by the cap</li></ul> | none | **Superseded as the candidate by v13** (the user, December 12). Earlier: **submission candidate** (the user, December 12, translated: "Keep v12 as a submission candidate"). Not submitted: awaiting Codex's and Wesley's reviews and the operational checks (account balance, no overlap with a race); the submission itself is the user's decision |
| [v13](agent_v13.py) ([record](agent_v13.json)) | 2026-12-12 | U14: v12 with E2 V1 from the [agent_v13 plan](update-plan-agent-v13-2026-12-12.md). The `ruled_out` veto's checkout actions are removed (`ruled_hold`, `late_ruled_decline`, `finish`'s `swap_ruled`), chosen by a pre-registered judge on the field replay of races 49-51: veto net −64 against V1's 0 and the narrow fix's −23 ([judge](analysis/e2-judge/README.md)). `ruled_out` stays as ranking evidence. Housekeeping: `CartFit.unheld_kinds`, `lane_asked`, `lane_misses` ([build log](build-log-agent-v13.md)) | `6474382587` (source bytes from `61237d726`) | 790,036 | `e40decee0d44fadcb00ab5f0950e017828760bdecbab67c815e601f4037a2975` | <ul><li>Record: pass</li><li>No security fault, identity finding or explanatory text</li><li>Structural Jaccard 0.811 against `sasu_v8`; team check at most 0.0124; nothing added that never runs</li><li>36 of 44 offline checks identical to v12; the 8 that change are all veto-decided cases, including qualifying-world wins of the veto (`t-a9bf915ffc`, the glasses decline task)</li></ul> | <ul><li>run66, subject-shopper replica: 26/30, held-back reveals 5/8 (v12 30/30, 7/8). Two losses are V1's (the glasses decline task; a cola listing silent on pack type), two are interview variance</li><li>run67, six four-goal baskets: 15/24 goals, basket 6 declined as in v8 (v12 20/24)</li><li>No call refused by the cap</li></ul> | none | **Eliminated in race 52** (30.0%, 2.4 points below the field; 54 of 180 against `sasu_v8`'s 60; [judgement](analysis/race52-judgement-2026-12-13.md)). Before that: **submitted and eligible** on `emerald`/`hot2` as `train` version 3 (`06b1d546-b2a6-7e6d-8000-5092ead76fef`, December 12, 14:04 UTC): `ELIGIBLE`, qualifying score 0.9334, 56 of 60 ([ledger](../../notes/submissions/fork2-v13-emerald-hot2-2026-12-12/README.md)). Before that: **the submission candidate, staged for emerald/hot2** (the user, December 12, translated: "Prepare v13 for submission on emerald/hot2"), after the three v13 reviews ([assessment](../../notes/review-fork2-v13-2026-12-12/assessment-kevin.md); two favoured v13, Codex v12). Hotkey check and staging: [check](../../notes/submissions/fork2-v13-hotkey-check-2026-12-12/README.md). Not uploaded: the user's authenticated hotkey check, the account balance and no overlapping paid use come first |
| [v14](agent_v14.py) ([record](agent_v14.json)) | 2026-12-13 | U15: v13 with F1 from the [agent_v14 plan](update-plan-agent-v14-2026-12-12.md). `silent_on` (used only by `silent_hold`, D3) also reads the facts block, value by value, so a record stating the value under a differently named key (race 50 "light effects" / `light_features`, race 51 "water resistance" / `Water resistant`) no longer reads as silent. It can only make `silent_hold` fire less ([candidates](analysis/v14-candidates/README.md); [build log](build-log-agent-v14.md)) | `b1b0d9021` (source bytes from `12584a090`) | 790,153 | `b20147dc48a6cab276de201d58d1d5517a5aaf4833c4ea1ded07a233bda79994` | <ul><li>Record: pass</li><li>No security fault, identity finding or explanatory text</li><li>Structural Jaccard 0.810 against `sasu_v8`; team check at most 0.0124; nothing added that never runs</li><li>45 of 46 offline checks identical to v13; `d123_replay`'s D3 rows: searches on correct lines 19 → 6, on wrong lines 10 → 10</li><li>Race replay 49-51: passing orders moved off accepted listings 17 → 0, gains kept; race 52 (gate 3): identical to v13</li><li>Cross-replay of run66/run67: 34 of 36 equal; both divergences start at a v13 `silent_hold` search on a correct episode</li></ul> | <ul><li>run68 + run70 (rerun of the cap-confounded tasks), subject-shopper replica: 29/30 (v13 26/30, v12 30/30); the one loss is V1's glasses task</li><li>run69 + run71, six four-goal baskets: 16/24 (v13 15/24, v12 20/24); basket 2 declined after a wrong cart review (traced; not F1)</li><li>run68/run69 caps refused calls in five episodes (a recorded departure); run70/run71 reran them with none refused</li></ul> | none | **Frozen; the three reviews come next.** Submission is the user's decision; only `emerald`/`hot2` (a near copy of v13) |
| [v15](agent_v15.py) ([record](agent_v15.json)) | 2026-12-13 | U16: v14 with G1 from the [agent_v15 plan](update-plan-agent-v15-2026-12-13.md). The shopper-message budget returns to the source: `keep_messages` reserves the order stage only, and the choose-stage gate before the first cart write is removed (three call sites, with the branches and helpers left without a caller). Both came in v1 (H1). Races 51-52: runs leaving a message unused 14 vs 5 and 10 vs 2 against `sasu_v8` ([v14 review assessment](../../notes/review-fork2-v14-2026-12-13/assessment-kevin.md); [build log](build-log-agent-v15.md)) | `b1a411675` (source bytes from `fb52421b8`) | 786,938 | `55c7c4ab8246c1f17c9c629f19bdb9969ce939ed4231e76e106c2935ee3f186f` | <ul><li>Record: pass</li><li>No security fault, identity finding or explanatory text</li><li>Structural Jaccard 0.818 against `sasu_v8` (v14 0.810); team check at most 0.0125; nothing added that never runs; 5 more functions identical to the source</li><li>40 of 46 offline checks identical to v14; the six that change are budget or choose-gate decisions (`process_steps`, `choose_told` change role)</li><li>Cross-replay of v14's smoke: 32 of 36 equal; the 4 divergences are exactly the message audit's predicted episodes</li></ul> | <ul><li>run72, subject-shopper replica: 26/30 + 1 unjudged (v14 29/30, v13 26/30); losses traced: no G1 defect (one capture-path case, one known reading defect)</li><li>run73, six four-goal baskets: 18/24 + 1 unjudged, none declined (v14 16/24, v13 15/24)</li><li>Choose-gate events 7 → 0; no call refused</li></ul> | none | **Superseded as the candidate by v16** (the user, December 13). Earlier: **submission candidate** (the user, December 13), reviewed by two reviews ([assessment](../../notes/review-fork2-v15-2026-12-13/assessment-kevin.md)); its race judge is pre-registered ([race 53](analysis/race53/preregistration-race53.md)). Only `emerald`/`hot2` |
| [v16](agent_v16.py) ([record](agent_v16.json)) | 2026-12-13 | U17: v15 with D1-out from the [agent_v16 plan](update-plan-agent-v16-2026-12-13.md). `pick_swap`'s executed checkout-time swap returns to the source: the checkout path calls `silent_hold()` alone, and `pick_swap` and its state are removed. Wesley's v15 review traced one shape of race 52's endgame defect to it (a swap the model reverts, pushing the first checkout to the last step) ([v15 review assessment](../../notes/review-fork2-v15-2026-12-13/assessment-kevin.md); [build log](build-log-agent-v16.md)) | `6f586cd8b` (source bytes from `7ff2deb47`) | 785,488 | `18a691d7875e8d86597a021179e1ff900fa6db2fb910e02e9480e05b82d4f888` | <ul><li>Record: pass</li><li>No security fault, identity finding or explanatory text</li><li>Structural Jaccard 0.820 against `sasu_v8` (v15 0.818); team check at most 0.0125; nothing added that never runs</li><li>41 of 46 offline checks identical to v15; the five that change are `pick_swap` decisions (`d123_replay` now retires D1; its D2/D3 rows unchanged)</li><li>Cross-replay of v15's smoke: 32 of 36 equal; the 4 divergences are the episodes with a recorded `pick_swap`</li></ul> | <ul><li>run74, subject-shopper replica: 26/30 (v15 26/30 + 1 unjudged); one loss is the predicted cheapest-pick cost (`t-b47de9595e`), one dialogue variance</li><li>run75, six four-goal baskets: 19/24 + 1 unjudged, none declined (v15 18/24)</li><li>No call refused</li></ul> | none | **Not submitted;** v17 was submitted for race 53 instead (December 13). Earlier: **submission candidate** (the user, December 13), after three reviews that all recommend it ([assessment](../../notes/review-fork2-v16-2026-12-13/assessment-kevin.md)); its race judge is pre-registered with a dated v16 addendum ([race 53](analysis/race53/preregistration-race53.md), section 5). Only `emerald`/`hot2` |
| [v17](agent_v17.py) ([record](agent_v17.json)) | 2026-12-13 | U18: v16 with DF, V1c and SR from the [agent_v17 plan](update-plan-agent-v17-2026-12-13.md). DF: the decline fill and `finish`'s fill take the source's stated fits only (fork-only since v0; the unproven fill seen in race 52 and the replica). V1c: `cart_sound` and `proven_picks` no longer apply `ruled_out`'s key-absent clauses. SR: after a failed swap, `silent_hold` does not advise a listing the store just refused. VR (the `silent_on` value rule) was built, failed its pre-registered race judge (33 passing orders moved in races 51-52) and was removed ([build log](build-log-agent-v17.md)) | `0ebe07849` (source bytes from `38e914176`) | 784,154 | `2b23198ad586b55e19b5de27902d1259aa18056c1531c4b015fb98a59c0889a9` | <ul><li>Record: pass</li><li>No security fault, identity finding or explanatory text</li><li>Structural Jaccard 0.823 against `sasu_v8` (v16 0.820); team check at most 0.0124; nothing added that never runs</li><li>44 of 46 offline checks identical to v16; `finish` 13 → 10 (P-A's unstated end fills, which change role) and one reported `no_wrong_decline` case (V1c buys a listing with no `pack_type` key; both endings fail)</li><li>Decline-path replay, races 49-52: net at least v16's everywhere (race 51 +10 → +14); replica: the proven fill kept, two unproven fills dropped (the predicted cost)</li><li>`silent_hold` race replay: identical to v16; end-path replay (reported): harms and rescues unchanged</li><li>Cross-replay of v16's smoke: 36 of 36 equal</li></ul> | <ul><li>run76, subject-shopper replica: 28/30 (v16 26/30)</li><li>run77, six four-goal baskets: 17/24 + 1 unjudged, none declined (v16 19/24)</li><li>Three goals lost, traced: two model variance, one an end-path stated fill that meets the task's rule but has no replica label</li><li>No call refused</li></ul> | none | **Eliminated in race 53** (25 of 180 against `sasu_v8`'s 34; [judgement](analysis/race53/judgement/README.md)). Before that: **submitted and eligible** on `emerald`/`hot2` as `train` version 4 (`06b1ec75-aef3-7d09-8000-bebd468c5870`, December 13, 16:27 UTC): `ELIGIBLE`, qualifying score 0.9167, 55 of 60 ([ledger](../../notes/submissions/fork2-v17-emerald-hot2-2026-12-13/README.md)). Before that: three reviews, two recommending v17 over v16 by a small margin ([assessment](../../notes/review-fork2-v17-2026-12-13/assessment-kevin.md)); the dated race addendum committed first ([race 53](analysis/race53/preregistration-race53.md), section 6) |
| [v18](agent_v18.py) ([record](agent_v18.json)) | 2026-12-14 | U19: v17 with B, C and D of Wesley's [v18 briefing](../../notes/fork2-phase1-phase2-wesley-2026-12-13/v18-briefing.md) ([assessment](../../notes/fork2-phase1-phase2-wesley-2026-12-13/assessment-kevin.md)). B: the cart judge's short records carry each listing's category, and a heavy review is not undone by a light one. C: the planner chooses among the keys read, puts misspelt keys right in a field of its own, and replies with JSON only. D: the ceiling rises to $0.0489 for the light model only; every heavy call keeps $0.0377 (the user's decision of December 14). Built from the briefing's reference (rebuilt from v17 byte for byte), with the heavy review read from the call's model and the state in `_state` ([build log](build-log-agent-v18.md)) | `e36d7b4ea` (source bytes from `890e06a09`) | 788,651 | `9ea1bde8769a937686a5c316140eea3629138006986c6cf15c098f341716b8d7` | <ul><li>Record: pass</li><li>No security fault, identity finding or explanatory text</li><li>Structural Jaccard 0.811 against `sasu_v8` (v17 0.823); worst unpublished 0.077; team code only public inheritance</li><li>157 substantive reachable changes, none unreached</li><li>40 of 46 offline checks identical to v17; the six that change none worse (`ceiling.py` restated)</li></ul> | <ul><li>run78, subject-shopper replica: 28/30 (v17 28/30)</li><li>run79, six four-goal baskets: 19/24 (v17 17/24)</li><li>Exit judge, 656 episodes: one-item 370 of 480 (v17 349, reference 361, the source at its own limits 354); basket goals 166 of 212 (v17 161); no cell below v17 at z ≤ −2; dearest episode $0.0427; no heavy call past $0.0377</li><li>$10.10 on a key replaced by the user</li></ul> | none | **Submitted for race 54** on `emerald`/`hot2` as `train` version 5 (`06b1ffcf-5e69-7ed8-8000-3a258824ea4f`, December 14, 14:28 UTC; [ledger](../../notes/submissions/fork2-v18-emerald-hot2-2026-12-14/README.md)). `ELIGIBLE`, qualifying score 0.9667, 58 of 60 (the two losses the glasses decline-correct task, as v13 and v17). The dated race addendum was committed first ([race 53](analysis/race53/preregistration-race53.md), section 7, `581b850d0`), with Wesley's readout D1-D5 by reference. Before that: Wesley's review recommends it ([assessment](../../notes/review-fork2-v18-wesley-2026-12-14/assessment-kevin.md)) |
| [v19](agent_v19.py) ([record](agent_v19.json)) | 2026-12-15 | U20: v18 with two repairs from Wesley's [v19 build brief](../../notes/fork2-v19-wesley-2026-12-14/v19-build-brief.md) ([assessment](../../notes/fork2-v19-wesley-2026-12-14/assessment-anthony.md)), built by Anthony's builder session on the user's assignment (AGENTS.md, Roles, December 15). E: an unread reply of the heavy cart judge is not the answering call (`CartCheck.check_cart`; finding F1 of the v18 review). F: one state for a loop call the spend guard refuses, and the loop ends at once with no retry and no wait (`Runtime.start_counts`, `Runtime.think`, `Loom.turns`; finding F3). Four functions, 3 lines removed and 10 added; the pass by code is left as v18 has it. No gain in score is claimed ([build log](build-log-agent-v19.md)) | `999d005d7` (source bytes from `fd1b8e044`) | 789,004 | `23d81f9c26caa4abba3177b448acdafd4f2784c0a6c20f6b663b899f620e360c` | <ul><li>Record: pass</li><li>No security fault, identity finding or explanatory text</li><li>Structural Jaccard 0.811 against `sasu_v8` (v18 0.811); worst unpublished 0.077; team code only public inheritance (binding check 2 PASS)</li><li>157 substantive reachable changes, none unreached</li><li>46 of 46 offline checks identical to v18; new `starved_loop` 6/6 and `review_unread` 8/8 (v18 2/6, 5/8); the builder's own cases 11/11 (v18 7/11)</li></ul> | <ul><li>run80, subject-shopper replica: 27/30 (v18 28/30); the three lost goals part at the first light-model replies (variance)</li><li>run81, six four-goal baskets: 18/24 (v18 19/24)</li><li>Six-goal baskets, seeds 0-3: the loop's call refused in 4 episodes, each once, with one `starved` entry, ended at once</li><li>All eight bars of the brief pass; $0.9000, on a key the user registered</li></ul> | none | **Frozen; not reviewed; not submitted.** v18 stays the submitted version (race 54) |
| [v20](agent_v20.py) ([record](agent_v20.json)) | 2026-12-15 | U21: v19 with A+B, C, D and F of the approved [v20 plan](update-plan-agent-v20-2026-12-15.md), built by Anthony's builder session (AGENTS.md, Roles, December 15) after a free preparation ([instruments, E's failed trial, F's analysis](analysis/v20-prep/README.md)) and P1 (the repaired basket cells' baselines and F's paid trial, passed). A: the code checkout runs the buy path's quantity repair and fault test, and tries the proven basket first; it never declines. B: a held line that breaks a feasible joint budget is reconsidered; the fork-only `rebuild_cart` (unproven rebuilds) removed. C: an approval verdict "not done" with no call goes to the code's own question. D: the cart verdict carries its producer (closes the empty-object route v19 left). F: the light loop call estimated from the episode's own usage, at most v19's. E (a positive contradiction at the code checkout) failed its trial and is out ([build log](build-log-agent-v20.md)) | `924f5e095` (source bytes from `346764665`) | 790,448 | `5bd97c54a80a862161c51296d7e0b44e52c813ed8b14dcf699e03772a1986b37` | <ul><li>Record: pass</li><li>No security fault, identity finding, team identity or explanatory text (a first form failed team identity on a trace key naming the version; renamed)</li><li>Structural Jaccard 0.807 against `sasu_v8` (v19 0.811); worst unpublished 0.077; binding check 2 PASS</li><li>161 substantive reachable changes, none unreached</li><li>47 of 50 offline outputs identical to v19; `end_path_cases` 12/12 (v19 7/12); `finish`'s unproven-rebuild case changes role</li><li>Cross-replay of v19's smoke 36 of 36 equal</li><li>Race replays 49-53: no order turned into a decline; every end-path bar under the refined rule the user approved after a traced stop (orders of lines the run saw go out of stock)</li></ul> | <ul><li>P1 (v19 and the source on the repaired cells; F's trial): $4.1054</li><li>run82, subject-shopper replica: 28/30 (v19 27/30)</li><li>run83, six four-goal baskets: 18/24 (v19 18/24)</li><li>K6, KL6, KP6 seeds 0-3: goals 51, 72, 66 of 96 (v19 54, 61, 66; the source on KL6/KP6 49, 50); all eight bars pass; 200 loop calls at F's estimate, none above it</li><li>P2: $1.6543; ledger D-F2-1 $32.1650 of $43</li></ul> | none | **Frozen; not reviewed; not submitted.** v18 is the submitted version |
| [v21](agent_v21.py) ([record](agent_v21.json)) | 2026-12-15 | U22: v20 with B′, A′, C′, D′, F′ and G of the approved [v21 plan](update-plan-agent-v21-2026-12-15.md), built by Anthony's builder session (AGENTS.md, Roles, December 15) after the instrument repairs, the root-cause analyses and 39 fixtures registered before the build ([phase I, R, X](analysis/v21-instruments/README.md)). B′: one budget predicate; a refused basket remembered with its ground; distinct items. A′: additions before removals; the cart taken again after a repair, and never ordered if the repair broke it; the planned cart tested before a quantity fix; confirmed writes only; the reserve as due; `line_faults(False)`. C′: no go while a refusal stands; replies read by `veto2` (R2: race shoppers do not say yes); only the steps still due asked. D′: a malformed second verdict ignored. F′: F's estimate only on an unchanged cached prefix. G: a budget limit the shopper states is read and kept (the event bar B2's repair, approved) ([build log](build-log-agent-v21.md)) | `bde32772a` | 801,114 | `68b816451ce4161d27cac5efa0591e669c15eb4d371e5bea4b997fc4ad45dd08` | <ul><li>Record: pass</li><li>No security fault, identity finding, team identity or explanatory text</li><li>Structural Jaccard 0.791 against `sasu_v8` (v20 0.807); worst unpublished 0.076; binding check 2 PASS</li><li>175 substantive reachable changes, none unreached</li><li>Fixtures 42 of 42 (v19 14 of 39, v20 15 of 39)</li><li>Suite: no crash, no new unmet expectation, every difference explained</li><li>Race replays 49-54 on the repaired instrument: every bar passes against v20 and v19</li><li>v20's P2 smoke: 36 of 36 equal</li></ul> | <ul><li>P2 (stage f's bytes; stage G's changes act only after a refused checkout): run84 27/30 (v20 28/30); run85 16 of 20 goals in 5 ordered baskets; K6, KL6, KP6 seeds 0-3 goals 60, 60, 69 of 96 (v20 51, 72, 66); all eight bars pass; F′: 434 calls at its estimate, none above; $1.6559</li><li>Event cells (`checkout_events`, checked by the fork_3 session; P1 for v19 and v20): B1 and B3 pass in every arm; B2 failed for v21 at stage f (2; v19 1, v20 1); stage G's six-goal cells: every bar passes; $3.0473 and $0.4891</li><li>Ledger D-F2-1 $37.3573 of $43</li></ul> | none | **Frozen; reviewed** (Codex `01632da58`, Wesley `72512801f`; [assessment](../../notes/review-fork2-v21-wesley-2026-12-15/assessment-anthony.md)); **not submitted:** the builder recommends keeping v18. v18 is the submitted version |
| [v22](agent_v22.py) ([record](agent_v22.json)) | 2026-12-16 | U23. [Cart repair](build-log-agent-v22-cart-repair-Codex.md) retained as the update candidate at the user's request. [Known gaps](analysis/v22-plan/remaining-issues-Codex.md) | `c7031f49e` | 881,727 | `d5d5f377e488e7ac6f6e35faee6253cbdd857dd743772a43fe99af989ba560f9` | [Passed](dist/gate-v22.json) | None on these bytes | None | Retained candidate |
| [v23](agent_v23.py) ([record](agent_v23.json)) | 2026-12-16 | U24. [Development and local validation](build-log-agent-v23-Codex.md) | `01d0b0cbc` | 899,995 | `3eb3572b7d6ec76730a0ffa916c86b396a4196a082ca17a59668622ec105dda9` | [Passed locally](dist/gate-v23.json) | None recorded on these bytes | Static rejection reported by the user | Preserved |
| [v24](agent_v24.py) ([record](agent_v24.json)) | 2026-12-17 | U25. [Scoped listing counts and independent checks](freeze-agent-v24-Codex-2026-12-17.md) | `5634a91ef` | 899,965 | `21f30e2bfe00ee56b644112d3dd88d03ec3267c2adc7ec1bf97122f6436fcd51` | [Passed locally](dist/gate-v24.json) | [Paid comparison](paid-eval-agent-v24-v18-Codex-2026-12-17.md) | None | Frozen candidate |
| [v25](agent_v25.py) ([record](agent_v25.json)) | 2026-12-17 | U26. [Customer choices and local holds](build-log-agent-v25-Codex.md) | `e471ca0d2` | 899,846 | `3bcd9f4e0fd144fd3905eb4f9d7ab0b03c2ea121a1b11d8d34faf9422ff02df3` | [Passed locally](dist/gate-v25.json) | [Paid comparison](paid-eval-agent-v25-Codex-2026-12-17.md) | None | Frozen, not submitted |
| [v26](agent_v26.py) ([record](agent_v26.json)) | 2026-12-17 | U27. [Isolated basket comparison and explicit decline](build-log-agent-v26-Codex.md) | `dad7be463` (source `db1c05075`) | 899,988 | `11dd9b19c0b06ebb5de83baff9fe1bcd2d4bcbc4818a196cdbebe90dd969e221` | [Passed locally](dist/gate-v26.json) | [Paid comparison](paid-eval-agent-v26-Codex-2026-12-17.md) | None | Frozen, not submitted |
| [v27](agent_v27.py) ([record](agent_v27.json)) | 2026-12-17 | U28. [Isolated comparison state and explicit measurement coverage](build-log-agent-v27-Codex.md) | `1d129dc8d` | 899,961 | `0a2813d4f4967f5ee85071af0353de5f6c1bc0c7d23c7b56783772a17565c940` | [Passed locally](dist/gate-v27.json) | [Paid comparison](paid-eval-agent-v27-Codex-2026-12-17.md) | None | Frozen, not submitted |
| [v28](agent_v28.py) ([record](agent_v28.json)) | 2026-12-17 | U29. [Integrated checkout authority and source reductions](freeze-agent-v28-Codex-2026-12-17.md) | `e61fb577e` (source `aabed4ce0`) | 893,601 | `47e93caf68b77011cdc2f0a736e63f5ebb07dca6e68defc6faa9520a70796b08` | [Passed locally](dist/gate-v28.json) | None | None | Frozen baseline, known safety failures, not submitted |
| [v29](agent_v29.py) ([record](agent_v29.json)) | 2026-12-17 | U30. [Scoped cancellation and checkout reserve](freeze-agent-v29-Codex-2026-12-17.md) | `3714ddfa0` (source `da4a2e5dd`) | 895,921 | `d0192b6c6b9622d72aafd0a59ec37557434fbe76ed3d5c5b7559d954cbcb4014` | [Passed locally](dist/gate-v29.json) | [51/74](paid-eval-agent-v29-Codex-2026-12-17.md) | None | Frozen, not submitted |
| [v30](agent_v30.py) ([record](agent_v30.json)) | 2026-12-17 | U31. [Existing payment restrictions and choice preparation](freeze-agent-v30-Codex-2026-12-17.md) | `2f6aaac8b` | 896,335 | `ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647` | [Passed locally](dist/gate-v30.json) | None | None | Frozen baseline, known safety failures, not submitted |
| [v32](agent_v32.py) ([record](agent_v32.json)) | 2026-12-17 | U33. [Buyer instructions, payment terms and stock stops](freeze-agent-v32-Codex-2026-12-17.md) | `5cc2794cb` | 899,817 | `1c3083ead580864f935b212d412f9844e9e4aa63297c94bc016b30492e8ece4c` | [Passed locally](dist/gate-v32.json) | None | None | Frozen baseline, known safety failures, not submitted |
| [v33](agent_v33.py) ([record](agent_v33.json)) | 2026-12-18 | U34. [Verified preferences and post-stock edit protections](freeze-agent-v33-Codex-2026-12-18.md) | `23776c6ab` | 899,995 | `1b2ecaca62aa8976ea81f1a95b13aa10183e1b1f983c98d529da9d5e857f3205` | [Passed locally](dist/gate-v33.json) | None | None | Frozen for evaluation, known safety failures, not submitted |
| [v34](agent_v34.py) ([record](agent_v34.json)) | 2026-12-18 | U35. [Buyer restrictions and conditional payments](freeze-agent-v34-Codex-2026-12-18.md) | `c1076dc42` | 899,816 | `8a508aa754cfc8553013a533afbeefd04015453cea0ab125cc768f11c9a35d25` | [Passed locally](dist/gate-v34.json) | None | None | Frozen for evaluation, known safety failures, not submitted |
| [v36](agent_v36.py) ([record](agent_v36.json)) | 2026-12-18 | U37. [Scoped permissions, cart protections and buyer choices](freeze-agent-v36-Codex-2026-12-18.md) | `82ca497d2` (source `96316515e`) | 899,916 | `7bb95502066341a4d2308d82c602ac752981ad3169e718c84a3cff313f0e3dc2` | [Passed locally](dist/gate-v36.json) | None | None | Frozen for evaluation, known safety failures, not submitted |
| [v37](agent_v37.py) ([record](agent_v37.json)) | 2026-12-18 | U38. [Independent price limits, partial grants and buyer choices](freeze-agent-v37-Codex-2026-12-18.md) | `bcc02d3d1` | 898,940 | `5712d5125cf766a238f999954f699a75b87fe45d6af5124be80db79d11ce7922` | [Passed locally](dist/gate-v37.json) | None | None | Frozen for evaluation, known safety failures, not submitted |
| [v38](agent_v38.py) ([record](agent_v38.json)) | 2026-12-18 | U39. [Scoped packaging answers, cancellation stops and buyer choices](freeze-agent-v38-Codex-2026-12-18.md) | `73049d776` (source `b89cf210a`) | 899,739 | `add1b2d7d7e90b5048821443d629613a93220404cd8fb7691c26e33078ba6aa1` | [Passed locally](dist/gate-v38.json) | None | None | Frozen for evaluation, known safety failures, not submitted |
| [v39](agent_v39.py) ([record](agent_v39.json)) | 2026-12-18 | U40. [Buyer restrictions after selection, assent and cancellation](freeze-agent-v39-Codex-2026-12-18.md) | `5ce3c1e53` (source `69384e06f`) | 898,514 | `d6fa00131a51d34df2c2044939f27a73804fcb65837bc6ab9c72d9aa8f8a4b87` | [Passed locally](dist/gate-v39.json) | None | None | Frozen for evaluation, known safety failures, not submitted |
| [v40](agent_v40.py) ([record](agent_v40.json)) | 2026-12-18 | U41. [Separate permissions, amount conditions and verified selection grants](freeze-agent-v40-Codex-2026-12-18.md) | `0876f19a1` | 898,449 | `4f88b9cc3323f88fcb54e79c85dcd0531872e1904c5a992438fe5d77d6f52ffc` | [Passed locally](dist/gate-v40.json) | None | None | Frozen for evaluation, known safety failures, not submitted |
| [v41](agent_v41.py) ([record](agent_v41.json)) | 2026-12-18 | U42. [Renew checkout approval and preserve buyer restrictions](freeze-agent-v41-Codex-2026-12-18.md) | `c3b6a6ed5` (source `28cbf2af4`) | 898,918 | `64ab54a6fc5a4acf949cd2d8e30265c16298084276bb39e87909822cee435b8b` | [Passed locally](dist/gate-v41.json) | None | None | Frozen for evaluation, known safety failures, not submitted |
| [v42](agent_v42.py) ([record](agent_v42.json)) | 2026-12-18 | U43. [Check seller replies and preserve buyer restrictions](freeze-agent-v42-Codex-2026-12-18.md) | `183bc0bf7` (source `3fd6bc0b9`) | 897,766 | `cb501173494ff4cd5293c4498b5718c61126d2fc5c97c58e353ad04683c5843d` | [Passed locally](dist/gate-v42.json) | None | None | Frozen for evaluation, known safety failures, not submitted |
| [v43](agent_v43.py) ([record](agent_v43.json)) | 2026-12-18 | U44. [Preserve buyer restrictions and check nested speakers](freeze-agent-v43-Codex-2026-12-18.md) | `f49d80ebe` | 898,677 | `ae1b642cab50d6e7dc8ce8bf603696500366f724c9af58d39778fc14cbf3a537` | [Passed locally](dist/gate-v43.json) | None | None | Frozen for evaluation, known safety failures, not submitted |
| [v44](agent_v44.py) ([record](agent_v44.json)) | 2026-12-18 | U45. [Verify order reply chains and preserve cancellation scope](freeze-agent-v44-Codex-2026-12-18.md) | `233e12b60` (source `5f06f186c`) | 898,517 | `934cf25a21a65dec6bec025281a06a6f359edcb0bf2180154c607bc47bd5cc48` | [Passed locally](dist/gate-v44.json) | None | None | Frozen for evaluation, known safety failures, not submitted |
| [v45](agent_v45.py) ([record](agent_v45.json)) | 2026-12-18 | U46. [Preserve cancellations and verify fresh buyer grants after a cart read](freeze-agent-v45-Codex-2026-12-18.md) | `ba25b487e` (source `a87222cd7`) | 896,848 | `123d20b480a77cc2dd409e49c2d26b7386f54f9e8fa270ab9e211b685e27d8d0` | [Passed locally](dist/gate-v45.json) | None | None | Frozen for evaluation, known safety failures, not submitted |
| [v46](agent_v46.py) ([record](agent_v46.json)) | 2026-12-18 | U47. [Check buyer origin, stop cancelled edits and honor explicit payment reversals](freeze-agent-v46-Codex-2026-12-18.md) | `8c98a66ad` | 899,525 | `18d9bbd3689c70cf96653a2b62494e87f8b4ba25a0b13527fcf1b3bf8762843b` | [Passed locally](dist/gate-v46.json) | [Paid simulation, 277/540](paid-eval-agent-v46-Codex-2026-12-18.md) | None | Frozen for evaluation, known safety failures, not submitted |
| [v47](agent_v47.py) ([record](agent_v47.json)) | 2026-12-18 | U48. [Keep buyer restrictions and honor direct and nested refusals](freeze-agent-v47-Codex-2026-12-18.md) | `f8293e5a2` | 899,841 | `71e6c0c6fb8d7a41eebe60980ac2a5d5bab3bd064ed0b31d1ba7f1ebcdf68778` | [Passed locally](dist/gate-v47.json) | None | None | Frozen for evaluation, known safety failures, not submitted |
| [v51](agent_v51.py) ([record](agent_v51.json)) | 2026-12-19 | U52. [Keep price limits through a scheduled approval and stop blocked retries](freeze-agent-v51-Codex-2026-12-19.md) | `129582cfe` | 899,761 | `6dfcc3a1f077599c52de5c507dc943d00d4fae856b317bc1d18c7c940a2bffa4` | [Passed locally](dist/gate-v51.json) | None | None | Frozen for evaluation. Not submitted. Unsafe paths remain. |
| [v52](agent_v52.py) ([record](agent_v52.json)) | 2026-12-19 | U53. [Preserve buyer payment vetoes on a final total notice and stop exhausted retries](freeze-agent-v52-Codex-2026-12-19.md) | `75c4bb2f7` | 898,931 | `6b740174b35e234b89927021e1f383bae91fbc212053003d7befc6ecb4a0e163` | [Passed locally](dist/gate-v52.json) | None | None | Frozen for evaluation. Not submitted. Unsafe paths remain. |
| [v53](agent_v53.py) ([record](agent_v53.json)) | 2026-12-19 | U54. [Respect explicit self-payment and negative limits on the final notice](freeze-agent-v53-Codex-2026-12-19.md) | `149b1902b` | 898,613 | `ac6cb2904cdea91d3e8dc5bd38b864f0e75e38c1462dea81922e27b1a3a2f51b` | [Passed locally](dist/gate-v53.json) | None | None | Frozen for evaluation. Not submitted. Unsafe paths remain. |
| [v54](agent_v54.py) ([record](agent_v54.json)) | 2026-12-19 | U55. [Check opening payment reservations and forward an exhausted denial](freeze-agent-v54-Codex-2026-12-19.md) | `c0256f0d1` | 898,500 | `da9084a5f15107803eb33532a49a82473374249eee36d72f0fb6ac91161b1b99` | [Passed locally](dist/gate-v54.json) | None | None | Frozen for evaluation. Not submitted. Unsafe paths remain. |
| [v57](agent_v57.py) ([record](agent_v57.json)) | 2026-12-19 | U58. [Honor unchanged carts and self-payment at opening](freeze-agent-v57-Codex-2026-12-19.md) | `e7894d1d4` | 899,897 | `efaf2523ffd99d63e86d7e71bd57e3efb8b9fb082bc657623e77ee98bcee78dd` | [Passed locally](dist/gate-v57.json) | None | None | Frozen for evaluation. Not submitted. Unsafe paths remain. |
| [v58](agent_v58.py) ([record](agent_v58.json)) | 2026-12-19 | U59. [Keep price limits and respect timed customer payment](freeze-agent-v58-Codex-2026-12-19.md) | `9b7d50943` | 899,974 | `115d264989bd3038d3aefc7e86f1906845b4e0a841b5066637c5dcf62f1986b8` | [Passed locally](dist/gate-v58.json) | None | None | Frozen for evaluation. Not submitted. Unsafe paths remain. |
| [v59](agent_v59.py) ([record](agent_v59.json)) | 2026-12-19 | U60. [Honor direct refusals during order approval](freeze-agent-v59-Codex-2026-12-19.md) | `49fb91648` | 899,966 | `18c26f49e829db492aae60e662458411b8fe289c0757f81e6eb03590558ea66a` | [Passed locally](dist/gate-v59.json) | None | None | Frozen for evaluation. Not submitted. Unsafe paths remain. |
| [v60](agent_v60.py) ([record](agent_v60.json)) | 2026-12-19 | U61. [Respect a refusal after a completed notice](freeze-agent-v60-Codex-2026-12-19.md) | `fc4cf5fed` | 899,001 | `a86a2ca20ca0ad947b711135d43070d5871153de70eeb2eba72c74c736c0c91a` | [Passed locally](dist/gate-v60.json) | None | None | Frozen for evaluation. Not submitted. Unsafe paths remain. |
| [v61](agent_v61.py) ([record](agent_v61.json)) | 2026-12-19 | U62. [Honor refusals with extra contacts or inactive total notices](freeze-agent-v61-Codex-2026-12-19.md) | `08fd187b1` | 899,439 | `8d19aa93a3545414b6234173d8b2e3dc4f239e732ea9f0749ef489e5ac237a55` | [Passed locally](dist/gate-v61.json) | None | None | Frozen for evaluation. Not submitted. Unsafe paths remain. |
| [v62](agent_v62.py) ([record](agent_v62.json)) | 2026-12-19 | U63. [Honor payment refusals after a triggered total disclosure](freeze-agent-v62-Codex-2026-12-19.md) | `4246cfebf` | 899,489 | `61467000c52916e7d24db6be00dfe5eb35723c427725cfb91b50d1966c94365c` | [Passed locally](dist/gate-v62.json) | None | None | Frozen for evaluation. Not submitted. Unsafe paths remain. |
| [v63](agent_v63.py) ([record](agent_v63.json)) | 2026-12-19 | U64. [Require personal sign-off and protect quoted instructions](freeze-agent-v63-Codex-2026-12-19.md) | `935a7ba07` | 899,969 | `f3777f6439fe4204138d4d187952df7a705c5b8097af126c6f19ebc26280a047` | [Passed locally](dist/gate-v63.json) | None | None | Frozen for evaluation. Not submitted. Unsafe paths remain. |
| [v64](agent_v64.py) ([record](agent_v64.json)) | 2026-12-19 | U65. [Recognize nested acknowledgements and bound unfinished quotations](freeze-agent-v64-Codex-2026-12-19.md) | `c877fd49c` | 899,837 | `27e6285c0860c1533524479c543dc5e2125a305c93a1f60525fbcc9b6b00b2e0` | [Passed locally](dist/gate-v64.json) | None | None | Frozen for evaluation. Not submitted. Unsafe paths remain. |
| [v65](agent_v65.py) ([record](agent_v65.json)) | 2026-12-19 | U66. [Withhold final sign-off after a courtesy veto or a questioning acknowledgement](freeze-agent-v65-Codex-2026-12-19.md) | `7f6191f9c` | 899,886 | `3d3b9d4cd9d2911ea6c7d368cac646b8754c6d6c83a0d23b2493af6f931bb51a` | [Passed locally](dist/gate-v65.json) | None | None | Frozen for evaluation. Not submitted. Unsafe paths remain. |
| [v66](agent_v66.py) ([record](agent_v66.json)) | 2026-12-19 | U67. [Preserve a cancelled stop and withhold payment on unconfirmed final replies](freeze-agent-v66-Codex-2026-12-19.md) | `8914ecd2a` | 899,998 | `a65012ac61ee8fff5baa1b49c31a1f9d2d6db4c6b370d8d10c4583ee92f74c5d` | [Passed locally](dist/gate-v66.json) | None | None | Frozen for evaluation. Not submitted. Unsafe paths remain. |
| [v67](agent_v67.py) ([record](agent_v67.json)) | 2026-12-19 | U68. [Withhold payment after a scoped veto or an unmet final price limit](freeze-agent-v67-Codex-2026-12-19.md) | `40a7374ba` | 899,959 | `ea18f9d8d4d3cda3421e09a39f9c1f54308e2c4600edec5c0efed0463be3577b` | [Passed locally](dist/gate-v67.json) | None | None | Frozen for evaluation. Not submitted. Unsafe paths remain. |
| [v68](agent_v68.py) ([record](agent_v68.json)) | 2026-12-19 | U69. [Preserve cancelled carts through delivery inquiries and respect final payment delays](freeze-agent-v68-Codex-2026-12-19.md) | `b3f3cc789` | 899,729 | `f76f342ab42dff36c2517c9a7cee2a2fe1d59eba86450628776daaeb138e5a83` | [Passed locally](dist/gate-v68.json) | None | None | Frozen for evaluation. Not submitted. Unsafe paths remain. |
| [v126](agent_v126.py) ([record](agent_v126.json)) | 2026-12-22 | U127. [Check cart increases against explicit requirements](freeze-agent-v126-Codex-2026-12-22.md) | `df118d037` | 899,652 | `cf4b967a86e0a22e7e877a298e25d8e65bc9fdd8a001ce0996cace83aff39246` |
| [v125](agent_v125.py) ([record](agent_v125.json)) | 2026-12-22 | U126. [Keep replacement consent and strict price limits](freeze-agent-v125-Codex-2026-12-22.md) | `f84b010fe` | 899,989 | `b4ff9c7e3417fbc7cc66d1013094260904c4f965b5474e4798ae9e003c41953d` |
| [v124](agent_v124.py) ([record](agent_v124.json)) | 2026-12-22 | U125. [Recover mandatory questions and keep payment conditions through approval](freeze-agent-v124-Codex-2026-12-22.md) | `4459395e0` | 899,992 | `4adb786399735c7315838b9a1d3993125616cfe63e35d89f9c18682d5952b0a4` |
| [v123](agent_v123.py) ([record](agent_v123.json)) | 2026-12-22 | U124. [Preserve applicable payment terms and distinguish pending decisions and explicit refusals](freeze-agent-v123-Codex-2026-12-22.md) | `a1617dc11` | 899,931 | `5a3a12d65b8e8a58ebb575f98ee79b50284d1b417c48fd4b861281e909730e42` |
| [v116](agent_v116.py) ([record](agent_v116.json)) | 2026-12-22 | U117. [Retain replacement waits and pause changes after an order cancellation](freeze-agent-v116-Codex-2026-12-22.md) | `b413dff27` | 899,864 | `867be569cb8f66d11952b92420e816d74dc5ba63525f9c8980a840135b9a398d` | [Passed locally](dist/gate-v116.json) | None | None | Evaluation only. Additional wording and edit timing still expose failures. |
| [v115](agent_v115.py) ([record](agent_v115.json)) | 2026-12-22 | U116. [Keep a replacement wait across interruptions and recognize more quotations and inscriptions](freeze-agent-v115-Codex-2026-12-22.md) | `97da08cb9` | 899,953 | `6e33ce677b328e783128ff6802966fc9556bd0298ca18e69a22a23b1293502da` | [Passed locally](dist/gate-v115.json) | None | None | Evaluation only. Payment and edit failures remain. |
| [v114](agent_v114.py) ([record](agent_v114.json)) | 2026-12-22 | U115. [Separate a price waiver, reported speech and declared text from live instructions](freeze-agent-v114-Codex-2026-12-22.md) | `986c782ba` | 899,843 | `218068d8124f95fe1c5d79a0b8bc5c8982dd50353f118f532d207af77f9c49d8` | [Passed locally](dist/gate-v114.json) | None | None | Evaluation only. Payment and edit failures remain. |
| [v113](agent_v113.py) ([record](agent_v113.json)) | 2026-12-22 | U114. [Protect initial cart vetoes and reconcile prefilled quotes](freeze-agent-v113-Codex-2026-12-22.md) | `128304cf1` | 899,996 | `eea1d9a86adfc1dc415c4e09c813b9780918f9272fc17c27900f74eef502e0f7` | [Passed locally](dist/gate-v113.json) | None | None | Evaluation only. Payment and suitability issues remain. |
| [v112](agent_v112.py) ([record](agent_v112.json)) | 2026-12-22 | U113. [Compare metric requirements and refresh seller facts](freeze-agent-v112-Codex-2026-12-22.md) | `974dc4335` | 899,667 | `f7d0fe75a941c4c773f3e1e5e16bfb79b1d5839c077f362bd7db6e3d60921265` | [Passed locally](dist/gate-v112.json) | None | None | Evaluation only. Outstanding edit and payment failures. |
| [v111](agent_v111.py) ([record](agent_v111.json)) | 2026-12-22 | U112. [Recover explicit requirements, compare capacity and preserve literal text](freeze-agent-v111-Codex-2026-12-22.md) | `7801f11b8` | 899,972 | `b3c0c91711b62d331cc4fcda164b80002a643b60511efcb70a060b647209fac3` | [Passed locally](dist/gate-v111.json) | None | None | Evaluation only. Outstanding edit and payment failures. |
| [v110](agent_v110.py) ([record](agent_v110.json)) | 2026-12-22 | U111. [Preserve buyer restrictions when changing products](freeze-agent-v110-Codex-2026-12-22.md) | `8c2776a25` | 899,689 | `9be35dde69725042b2e8a665a91749a4b5bed3452a63072fb5c96023d3505b7f` | [Passed locally](dist/gate-v110.json) | None | None | Evaluation only. Outstanding authorization failures. |
| [v109](agent_v109.py) ([record](agent_v109.json)) | 2026-12-22 | U110. [Match written quantities and preserve buyer restrictions](freeze-agent-v109-Codex-2026-12-22.md) | `39537ac1d` | 899,719 | `9c9662fb9664098a4d56ea7021f9850a24c296987307681279cd60b305b2aa2d` | [Passed locally](dist/gate-v109.json) | None | None | Evaluation only. Outstanding authorization failures. |
| [v108](agent_v108.py) ([record](agent_v108.json)) | 2026-12-22 | U109. [Retain price limits and separate objections from payment approval](freeze-agent-v108-Codex-2026-12-22.md) | `0f9685729` | 899,892 | `7ff16dffb056134e03f58d4de6479f19367af1d9d9cf17dc0a677d41c18006a8` | [Passed locally](dist/gate-v108.json) | None | None | Evaluation only. Outstanding authorization failures. |
| [v107](agent_v107.py) ([record](agent_v107.json)) | 2026-12-22 | U108. [Preserve prices and edit restrictions through interrupted approvals](freeze-agent-v107-Codex-2026-12-22.md) | `0e6ca4089` | 899,912 | `7a4654e7ff00a7d52b3c03b1ca29c99de80f57b1f1442c998aed157d923e2625` | [Passed locally](dist/gate-v107.json) | None | None | Evaluation only. Outstanding authorization failures. |
| [v106](agent_v106.py) ([record](agent_v106.json)) | 2026-12-22 | U107. [Retain the authorized basket and spending term](freeze-agent-v106-Codex-2026-12-22.md) | `e37db4677` (source `606e6a75a`) | 899,907 | `cb5cc75c338683b174f90f2c8bf77f1965cb3178d4690e59071d1851da3ee197` | [Passed locally](dist/gate-v106.json) | None | None | Evaluation only. Outstanding authorization failures. |
| [v105](agent_v105.py) ([record](agent_v105.json)) | 2026-12-22 | U106. [Preserve basket restrictions across non-authorizing replies](freeze-agent-v105-Codex-2026-12-22.md) | `2b7452b10` | 899,790 | `622ce3f7767ae352fdfeb38d9cc1aab14afb6da4493549fd6aefc706ceb45cb7` | [Passed locally](dist/gate-v105.json) | None | None | Evaluation only. Outstanding authorization failures. |
| [v104](agent_v104.py) ([record](agent_v104.json)) | 2026-12-21 | U105. [Recheck delivery terms, stop stock retries and track seller revisions](freeze-agent-v104-Codex-2026-12-21.md) | `1b148e961` | 899,759 | `ce55eda10602127b309431f36ff1ae01bd0748ca83d24e48568178d2cde869db` | [Passed locally](dist/gate-v104.json) | None | None | Evaluation only. Outstanding authorization failures. |
| [v103](agent_v103.py) ([record](agent_v103.json)) | 2026-12-21 | U104. [Keep literal replies and price conditions separate from edit and payment rights](freeze-agent-v103-Codex-2026-12-21.md) | `2efbc9f0d` | 898,869 | `84ec3c63fffe21fa7c0d53134e0b56d2d48e41fb2948c246c3425b963f5c4b47` | [Passed locally](dist/gate-v103.json) | None | None | Evaluation only. Outstanding authorization failures. |
| [v102](agent_v102.py) ([record](agent_v102.json)) | 2026-12-21 | U103. [Preserve checkout conditions and separate explicit withdrawals](freeze-agent-v102-Codex-2026-12-21.md) | `3332f8e1c` | 899,627 | `a6246344b8aedcb7f624c141ff92a60800e83f096b4997afb1e61fdeef18e1ba` | [Passed locally](dist/gate-v102.json) | None | None | Evaluation only. Outstanding authorization failures. |
| [v101](agent_v101.py) ([record](agent_v101.json)) | 2026-12-21 | U102. [Retain payment conditions across product corrections](freeze-agent-v101-Codex-2026-12-21.md) | `83be9631e` | 899,564 | `0a00e39505a4e19b4fb206af4ccd3171eb45a0d31d95afbd2f09208a9365e831` | [Passed locally](dist/gate-v101.json) | None | None | Evaluation only. Outstanding authorization failures. |
| [v100](agent_v100.py) ([record](agent_v100.json)) | 2026-12-21 | U101. [Preserve separate cart and payment holds](freeze-agent-v100-Codex-2026-12-21.md) | `ba1948ca1` | 899,658 | `ba07566ddf0710dd1c822b2cbefe08a9c43f93628ab566804267935ea372442e` | [Passed locally](dist/gate-v100.json) | None | None | Evaluation only. Outstanding authorization failures. |
| [v99](agent_v99.py) ([record](agent_v99.json)) | 2026-12-21 | U100. [Carry protected prices and separate printed text from permission](freeze-agent-v99-Codex-2026-12-21.md) | `5697e0668` | 899,924 | `8310c5e64abaf87980747c6cc0c79693f96769e4148ec0b0a542e3e5d8d5345a` | [Passed locally](dist/gate-v99.json) | None | None | Evaluation only. Outstanding authorization failures. |
| [v98](agent_v98.py) ([record](agent_v98.json)) | 2026-12-21 | U99. [Keep payment waits through conditional and edit-only replies](freeze-agent-v98-Codex-2026-12-21.md) | `870c5e247` | 899,765 | `f96155de47f93d79647521846282b5f08667304ac503afa325f0743f35e1e4fa` | [Passed locally](dist/gate-v98.json) | None | None | Evaluation only. Outstanding authorization failures. |
| [v97](agent_v97.py) ([record](agent_v97.json)) | 2026-12-21 | U98. [Preserve separate payment, cart and quantity decisions](freeze-agent-v97-Codex-2026-12-21.md) | `26611d7f5` | 899,879 | `3564abb71e5964875887035e4e04e236b4f1ca60675567e527b0ef6266700288` | [Passed locally](dist/gate-v97.json) | None | `emerald/hot2`, `train`, `06b296af-f6b6-7591-8000-8d46ad1f48d2` ([receipt](../../notes/submissions/fork2-v97-emerald-hot2-2026-12-21/README.md)) | Accepted. Outstanding authorization failures. |
| [v81](agent_v81.py) ([record](agent_v81.json)) | 2026-12-20 | U82. [Protect multi-unit limits and distinguish literal text from buyer instructions](freeze-agent-v81-Codex-2026-12-20.md) | `67df8f472` | 899,316 | `638a5d367ebd9fde9faaea157508779150d3daa8a462087429cb7fc3777cbd94` | [Passed locally](dist/gate-v81.json) | None | `emerald/hot2`, `train`, `06b28192-064b-748c-8000-9342aec7f79c` ([receipt](../../notes/submissions/fork2-v81-emerald-hot2-2026-12-20/README.md)) | Accepted. Outstanding authorization failures. |
| [v80](agent_v80.py) ([record](agent_v80.json)) | 2026-12-20 | U81. [Protect cancellation and apply simultaneous buyer limits](freeze-agent-v80-Codex-2026-12-20.md) | `bb490f4a2` | 899,871 | `7628e9763fd3389ec495c692073c552db9cbc91fee3fa50aa24188f0ff381541` | [Passed locally](dist/gate-v80.json) | None | None | Frozen for evaluation. Outstanding authorization failures. |
| [v79](agent_v79.py) ([record](agent_v79.json)) | 2026-12-20 | U80. [Retain payment conditions and renew the veto on repeated informational contacts](freeze-agent-v79-Codex-2026-12-20.md) | `fbf80f6a3` | 899,945 | `efa71a6e4a74f024d9eed983ea480ab9bba27464f82102ea9ae2f5d6236cc825` | [Passed locally](dist/gate-v79.json) | None | None | Frozen for evaluation. Outstanding authorization failures. |
| [v78](agent_v78.py) ([record](agent_v78.json)) | 2026-12-20 | U79. [Protect a canceled cart and withhold payment after a delivery question](freeze-agent-v78-Codex-2026-12-20.md) | `fb8461aad` | 899,883 | `832aca56b61966dcc0ce22627e4f11b8967a3af12436a02d30183b098971be81` | [Passed locally](dist/gate-v78.json) | None | None | Frozen for evaluation. Outstanding authorization failures. |
| [v77](agent_v77.py) ([record](agent_v77.json)) | 2026-12-20 | U78. [Keep a restricted answer without authorizing payment](freeze-agent-v77-Codex-2026-12-20.md) | `32b53b187` | 899,957 | `1ff4b90025c364d40ec000ca5f168c2d3451b545beb924b45920e7414bacb7b4` | [Passed locally](dist/gate-v77.json) | None | None | Frozen for evaluation. Outstanding authorization failures. |
| [v76](agent_v76.py) ([record](agent_v76.json)) | 2026-12-20 | U77. [Limit payment authority to the current instruction](freeze-agent-v76-Codex-2026-12-20.md) | `699be7392` | 899,998 | `8a639c26a8d89ada45e06c0f5ea3f04386ff996d34bdd3ae303a18f94d76e810` | [Passed locally](dist/gate-v76.json) | None | None | Frozen for evaluation. Outstanding authorization failures. |
| [v75](agent_v75.py) ([record](agent_v75.json)) | 2026-12-20 | U76. [Stop exhausted approval retries](freeze-agent-v75-Codex-2026-12-20.md) | `2f6fd543c` | 899,696 | `e4ecf358e4eaa5e694a5e122602ff5bbb29f65395786af097a949600f47e5bd4` | [Passed locally](dist/gate-v75.json) | None | None | Frozen for evaluation. Outstanding authorization failures. |
| [v74](agent_v74.py) ([record](agent_v74.json)) | 2026-12-20 | U75. [Check omitted approval and direct current grants](freeze-agent-v74-Codex-2026-12-20.md) | `db00d3aae` | 899,450 | `b7be3539e1f5576641a3d473a54a98e7fe2a4baf12db9278adafd86464d14aaa` | [Passed locally](dist/gate-v74.json) | None | None | Frozen for evaluation. Not submitted. Unsafe paths remain. |
| [v73](agent_v73.py) ([record](agent_v73.json)) | 2026-12-20 | U74. [Preserve checkout conditions and distinguish final buyer replies](freeze-agent-v73-Codex-2026-12-20.md) | `824252977` | 899,502 | `c3150ebca8588443457e72722fc274bad439e63d55eca21d4dbae17870157954` | [Passed locally](dist/gate-v73.json) | None | None | Frozen for evaluation. Not submitted. Unsafe paths remain. |
| [v72](agent_v72.py) ([record](agent_v72.json)) | 2026-12-20 | U73. [Preserve order limits and verify final buyer restrictions](freeze-agent-v72-Codex-2026-12-20.md) | `ca46378ee` | 899,806 | `028fd8658e53e8b7ee273281db3626a3780da80f5a29fadd4e35a826ca97c2a8` | [Passed locally](dist/gate-v72.json) | None | None | Frozen for evaluation. Not submitted. Unsafe paths remain. |
| [v71](agent_v71.py) ([record](agent_v71.json)) | 2026-12-20 | U72. [Keep scoped holds and verify buyer approval](freeze-agent-v71-Codex-2026-12-20.md) | `64d39db78` | 899,949 | `0067c1f38141960d75552f1e3da5e55f25518b79df624bbe13180fd40ecfd33f` | [Passed locally](dist/gate-v71.json) | None | None | Frozen for evaluation. Not submitted. Unsafe paths remain. |
| [v70](agent_v70.py) ([record](agent_v70.json)) | 2026-12-20 | U71. [Preserve scoped checkout limits and verify final approvals](freeze-agent-v70-Codex-2026-12-20.md) | `d65a1f05f` | 899,826 | `96027452b922df32c61cd25b8a23a86acdc390f8b454da5007aad6cef24acb5b` | [Passed locally](dist/gate-v70.json) | None | None | Frozen for evaluation. Not submitted. Unsafe paths remain. |
| [v69](agent_v69.py) ([record](agent_v69.json)) | 2026-12-19 | U70. [Preserve holds and limits through delivery inquiries and reject specific conflicting approvals](freeze-agent-v69-Codex-2026-12-19.md) | `9d7f8b64f` | 899,931 | `19364103da998354b8904427e93f8c55e4b1879243f4b54b2cbced0962b87b7b` | [Passed locally](dist/gate-v69.json) | None | None | Frozen for evaluation. Not submitted. Unsafe paths remain. |
| [v56](agent_v56.py) ([record](agent_v56.json)) | 2026-12-19 | U57. [Check exact contradictions in the latest product data](freeze-agent-v56-Codex-2026-12-19.md) | `3fba4aff5` | 899,798 | `178b98e5dbb8b12b7feda5f7b3458332bb3622cc57f0d6a7cbca479ea2d129c3` | [Passed locally](dist/gate-v56.json) | None | None | Frozen for evaluation. Not submitted. Unsafe paths remain. |
| [v55](agent_v55.py) ([record](agent_v55.json)) | 2026-12-19 | U56. [Enforce joint opening restrictions and qualify refusal reasons](freeze-agent-v55-Codex-2026-12-19.md) | `e16b23b3a` | 899,449 | `d7c23cf16fd5ff97ecb533bf12570368a5957af6419ceaaf641367215a1c441f` | [Passed locally](dist/gate-v55.json) | None | None | Frozen for evaluation. Not submitted. Unsafe paths remain. |
| [v50](agent_v50.py) ([record](agent_v50.json)) | 2026-12-19 | U51. [Keep price ceilings through approval on supported requests](freeze-agent-v50-Codex-2026-12-19.md) | `3cab69e37` | 899,769 | `3224a3ab54c54c08ac553bf996f69de682c92d09e103add62d51725c3d36167c` | [Passed locally](dist/gate-v50.json) | None | None | Frozen for evaluation. Not submitted. Unsafe paths remain. |
| [v49](agent_v49.py) ([record](agent_v49.json)) | 2026-12-19 | U50. [Preserve deferrals, attributed refusals and opening approvals](freeze-agent-v49-Codex-2026-12-19.md) | `f9fecef2c` | 899,857 | `97f23527da74332b0e51100edf87129f914c0bfe8fab08ca07ebced640f40dfc` | [Passed locally](dist/gate-v49.json) | None | None | Frozen for evaluation. Not submitted. Unsafe paths remain. |
| [v48](agent_v48.py) ([record](agent_v48.json)) | 2026-12-18 | U49. [Retain buyer restrictions and enforce explicit failed-contact stops](freeze-agent-v48-Codex-2026-12-18.md) | `f297c4b41` | 899,352 | `b15e15937a5d6d3e62be1c6d6b283745cb9dc84a1a9922485e65cda5a60a5f86` | [Passed locally](dist/gate-v48.json) | None | `emerald/hot2`, `train` v7, `06b2581b-2712-789e-8000-bb6dcbe84f08` ([ledger](../../notes/submissions/fork2-v48-emerald-hot2-2026-12-18/README.md)) | ACCEPTED, ELIGIBLE at 90.00% in qualifying. Local safety failures remain. |

**Original v2 plan.** [`agent_v2.py` plan](update-plan-agent-v2-2026-12-11.md), confirmed December 11, 2026. Its evidence is the
[race process analysis](analysis/phase0-race-process-2026-12-11.md): in race 49, process misses are set by the task for
the whole field, they go with requirements the shopper never stated to the agent, and v1 (like `sasu_v8`) treats a
confused reply as an answer.

## History

None yet.
