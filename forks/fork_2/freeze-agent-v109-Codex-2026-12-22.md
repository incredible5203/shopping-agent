# fork_2 v109 freeze

22 December 2026 in Berlin · Evaluation only

[Version 109](agent_v109.py) recognizes additional written quantities, retains a fixed basket when the buyer asks to wait and handles specific direct withdrawals and final price conditions. The [manifest](agent_v109.json) identifies build commit `39537ac1df8198785ac4f12900a717b4c97bf5bc`. The source, distribution and numbered file agree at 899,719 bytes, with SHA-256 `9c9662fb9664098a4d56ea7021f9850a24c296987307681279cd60b305b2aa2d`. The strict local limit leaves 280 usable bytes.

The [local gate](dist/gate-v109.json) and [verification record](analysis/v109-build/validation-Codex.json) cover the evaluated bytes. The paired product study gained 240 correct visits out of 4,576. The price study reached 788 of 788 distinct cases. The extended dialogue panel gained 144 correct visits and still has 4,917 forbidden edits. The main panel retains 16 premature cart changes. In a separate approval panel, 16 purchases recovered and eight other visits needed one extra scripted model request each. Five historical checks remain partial. See the [build log](build-log-agent-v109-Codex.md) and [reproduction steps](analysis/v109-build/README.md).

No paid evaluation, public qualification or submission took place. Keep this version available for comparison while authorization failures remain open.
