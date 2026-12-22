# fork_2 v108 freeze

22 December 2026 in Berlin · Evaluation only

[Version 108](agent_v108.py) retains an earlier spending ceiling when the buyer adds another payment condition. A negative command or a question about paying can still block payment when that condition is true. Selected substitutions followed by an explicit wait preserve the existing basket restriction.

The common version writer archived the [manifest](agent_v108.json) and [local gate](dist/gate-v108.json) at commit `0f96857290c2663117eca2e4c62102b3b3b0f9ef`. The working source at that commit, distribution and numbered file agree at 899,892 bytes with SHA-256 `7ff16dffb056134e03f58d4de6479f19367af1d9d9cf17dc0a677d41c18006a8`. The local limit leaves 107 usable bytes. See the [build record](build-log-agent-v108-Codex.md), [reproduction instructions](analysis/v108-build/README.md) and [independent verification](analysis/v108-build/validation-Codex.json).

The 496 distinct price scenarios gained 48 correct outcomes and retained all 96 correct purchases. Thirty-four required purchases still failed. The 7,541 conversation scenarios gained 168 correct outcomes. The main shopping panel still has 16 early cart changes and the chronology panel still contains 2,816 forbidden edits. Five older checks remain partial. This freeze records a tested local candidate with outstanding failures. No paid evaluation, public qualification or submission took place.
