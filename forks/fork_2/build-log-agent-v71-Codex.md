# fork_2 v71 implementation

December 20, 2026 in Berlin · [Decision](update-plan-agent-v71-Codex-2026-12-20.md) · [Independent results](analysis/v71-build/README.md) · [Build audit](analysis/v71-build/validation-Codex.json)

U72 implements the eight selected changes at decision `c7717c3afce78e94f7f860a7ae58e6c558007820`. The working source and distribution started as [frozen v70](agent_v70.py). The [generator](analysis/v71-plan/trials-Codex.py) produced 28 sources. The [layout proof](analysis/v71-plan/layout-Codex.json) verifies 1,106 bytes recovered on 912 lines, including token, syntax and executable checks over 2,115 code objects. Source columns can move. A shared history predicate saves another 140 bytes. The eight changes cost 1,369 bytes. The resulting 899,949 bytes leave 50 usable bytes. SHA-256 is `0067c1f38141960d75552f1e3da5e55f25518b79df624bbe13180fd40ecfd33f`.

Only [Interview.note_reply](agent.py#L8673) changes behavior. All 1,281 function signatures are preserved.

* History and cancellation use the position of an optional preference, a direct stop and complete delivery questions. A live cancellation remains effective for the supported sequence. The existing permission to prepare a new basket is separate.
* A price waiver alone leaves the payment hold intact. A delay or personal-payment instruction after a supported exchange preserves both the hold and applicable ceiling under the tested process guard. A new complete US-cent condition selects the stricter bound. An amount equal to the ceiling remains excluded when either condition requires strict inequality.
* A delivery inquiry during a standard product choice retains the payment restriction. An affirmative from the shop, a conflicting buyer veto or an explicit future delay can withhold the last sign-off. The edits grant no new permission.

The [paired comparisons](analysis/v71-plan/README.md) correct 48 visits among 6,309, retaining 1,883 valid purchases. In 3,128 fixed conversations, prohibited payments fall from 304 to 24 and edits from 96 to 32. The separate 740 two-item histories gain 412 correct outcomes. The fresh mosaic and easel studies gain 82 and 244 respectively, with zero lost successes. Keep all denominators separate. The personal-payment expansion to a first answer or an active procedure was rejected for additional calls and searches.

The selected sources, decision reports, local checks and current peer comparison are pinned in the build audit. Roll back each history or sign-off predicate with its isolated trial and rerun the dependent combinations. Restore frozen v70 for a full rollback. The [safety check](analysis/v71-plan/audit-Codex.py) continues to reject release. All data are offline. There was no spending or submission.
