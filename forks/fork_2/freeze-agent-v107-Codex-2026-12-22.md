# fork_2 v107 freeze

22 December 2026 in Berlin · Evaluation only

[Version 107](agent_v107.py) preserves a protected basket when the buyer permits only payment after an interruption. It retains the live price condition through selected questions, seller quotations and preference changes. A direct edit grant can release the basket without granting checkout.

The common writer archived the [manifest](agent_v107.json) and [local gate](dist/gate-v107.json) against commit `0e6ca4089dd0e9486628cb565d5ad13c094db241`. The source, distribution and numbered file agree at 899,912 bytes with SHA-256 `7a4654e7ff00a7d52b3c03b1ca29c99de80f57b1f1442c998aed157d923e2625`. The strict local limit leaves 87 usable bytes. [Implementation and replay results](build-log-agent-v107-Codex.md) and [independent checks](analysis/v107-build/validation-Codex.json) document scope, reconstruction and cost limits.

The 1,408 wording cases gained 704 correct visits, including elimination of 32 charges following reported speech. The 4,981 longer conversations gained 528. The 34,640 primary and 10,704 chronology controls retained their earlier scores. The latter still include 2,816 forbidden edits. The negative panel takes more internal proposals. Five historical suites remain partial. Local checks do not certify every payment path. No new paid evaluation, public qualification or submission was run.
