# fork_2 v56 implementation

December 19, 2026 in Berlin · [Decision](update-plan-agent-v56-Codex-2026-12-19.md) · [Verification](analysis/v56-build/README.md) · [Audit](analysis/v56-build/audit-Codex.json)

U57 implements only the selected C source. The artifact has 899,798 bytes, SHA-256 `178b98e5dbb8b12b7feda5f7b3458332bb3622cc57f0d6a7cbca479ea2d129c3`, leaving 201 bytes. All 1,279 definitions retain their signatures and the syntax outside three method bodies is unchanged.

* [CatalogRows._state](agent.py#L3616) creates per-episode storage for the latest observed attributes. [CatalogRows.absorb](agent.py#L3678) assigns them on every identified observation, even if the attribute field is absent. The merged row and full record are unchanged.
* [CartCheck.review_requirement](agent.py#L12924) confirms an otherwise unresolved conflict only for one exact property with a literal `not ` followed by the required value. There must be no known property pair or detailed record. This check grants no positive evidence or authority. A newer observation can clear the evidence, including a partial cart record.
* The existing [review](agent.py#L12564) and [checkout](agent.py#L14026) paths enforce the conflict. They still check stock, line ownership, price, previous refusals, approval and process obligations. A product veto may precede a payment veto. In twelve earlier combined cases this changed the internal explanation only.

The [independent catalog](analysis/v56-build/independent-Codex.json) improved from 234 to 270 correct decisions in 324 histories, retaining 108 valid purchases. Earlier studies retained 1,000 complete store histories, 1,318 preservation cases, 3,531 passes across 4,156 cases and 252 wins in 362 complete archived runs out of 370. Eight prior divergences and earlier failures remain. Sixteen decision reports reproduced exactly. The team check, current tests and refreshed builder are separate from that comparison.

This is an evaluation build. The authority panel still reports 156 prohibited payments and 24 prohibited cart writes, with twelve overlaps in 672 histories. Unresolved product and authorization failures prevent submission. No new paid or official score was obtained.
