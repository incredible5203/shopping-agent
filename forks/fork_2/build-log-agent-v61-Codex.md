# fork_2 v61 implementation

December 19, 2026 in Berlin · [Approved scope](update-plan-agent-v61-Codex-2026-12-19.md) · [New shop and regression reports](analysis/v61-build/README.md)

The working source and distribution match the selected WCE trial. The change adds 438 bytes to v60. The resulting 899,439 bytes leave room for 560 more under the strict limit. SHA-256 is `8d19aa93a3545414b6234173d8b2e3dc4f239e732ea9f0749ef489e5ac237a55`.

1. [CartGate.after_total](agent.py#L11481) accepts the verified disclosure and approval when at least two contacts were used within the actual allowance. The two unconditional one-message order duties, current basket, amount, unit and active approval tests remain in force.
2. [CartGate.inactive_notice](agent.py#L11484) recognizes one conditional disclosure with no recorded triggering event, no prior total and an unconditional reply duty. [CartGate.reply_holds](agent.py#L11488) uses this evidence for a complete payment refusal. A missing event record can also mean the observation was lost. This path can only withhold payment.
3. [Interview.note_reply](agent.py#L8932) keeps the permission reset and refusal record, then permits the existing refusal marker when the unused contact belongs to an inactive notice. [Loom.turns](agent.py#L15872), [Ending.quiet](agent.py#L14098) and [decline_now](agent.py#L14915) retain the existing ending and schema checks. Price handling, affirmative permission, prompts, model options, search, item selection, scheduling and writes are unchanged.

The selected change recovers six bakery and 28 ceramic refusals without losing legal orders. An independent yarn shop preserves every previous order outcome and avoids four repeated questions. [Detailed limitations](analysis/v61-build/README.md) include lost event evidence, refusals after an active conditional total and missed corrections. Roll back the two uses of the inactive check and its helper together. Restore the former contact count independently if the completed-notice branch regresses. The freeze is for offline evaluation. Unsafe payment and edit paths still block submission.
