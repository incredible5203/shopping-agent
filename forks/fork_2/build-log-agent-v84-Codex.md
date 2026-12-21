# fork_2 v84 implementation

21 December 2026 in Berlin · [Decision](update-plan-agent-v84-Codex-2026-12-20.md) · [Independent results](analysis/v84-build/README.md) · [Validation](analysis/v84-build/validation-Codex.json)

U85 implements the six selected dialogue changes from `e658a21eb6562fa61faabec4a3f2dda855536555`. SHA-256 is `9f6c716bc2e8f21a36d8acd0c57c3e8357342c33dc21b0735ef678cb27102cb5`. The source has 899,893 bytes, 46 more than v83. Reversing the seven changed lines restores the complete v83 syntax tree.

1. Recognize a plaque in the existing literal inscription reader.
2. Share the same quoted printing instruction for boxes, parcels and plaques in three contexts. Preserve the identity of a cancelled order, a product answer and the next dialogue turn.
3. Recognize a separate real cancellation next to a supported inscription, including alternate quotation marks.
4. Keep a prior cancellation through a supported follow-up about a plaque.
5. Keep an existing wait through a delivery question qualified by next weekday.
6. Keep the wait through a short acknowledgement after the supported delivery exchange.

The reader for an affirmative grant is unchanged. The separate journal shop recovers 24 authorized purchases in each format, prevents 132 prohibited charges and avoids 30 prohibited edits. The primary comparison is unchanged. Payer changes, customer-defined signals, lost initial limits, repeated attribute replies and genuine restarts require separate work. There are no new tool calls or inference requirements. This is a local evaluation build.
