# fork_2 v110 freeze

22 December 2026 in Berlin · Evaluation only

[Version 110](agent_v110.py) preserves an active price and the instruction to wait across specified changes of product. It also retains that amount for a following delivery question and pauses editing on a related cancellation. [The manifest](agent_v110.json) identifies build commit `8c2776a255c8b4ea85ae1cf210949442a3dd2848`. Source, distribution and numbered file are 899,689 bytes each with SHA-256 `9be35dde69725042b2e8a665a91749a4b5bed3452a63072fb5c96023d3505b7f`. The strict local limit leaves 310 usable bytes.

The [local gate](dist/gate-v110.json) and [verification record](analysis/v110-build/validation-Codex.json) bind the observations to these bytes. Correct outcomes rose by 312 on 2,056 product visits, 176 on 624 additional combinations and 24 on 8,597 dialogue visits. Counts from different panels must be kept separate. The first panel still has 184 unauthorized charges and 16 misses. The main panel still has 16 premature cart changes. The scheduled approval panel retains six unauthorized payments and twelve missed purchases. Five older checks remain partial.

The [build log](build-log-agent-v110-Codex.md) records operational costs, independent checks and limitations. The [reproduction guide](analysis/v110-build/README.md) includes the offline frozen check. No paid evaluation, public qualification or submission took place.
