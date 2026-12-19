# fork_2 v68 evaluation freeze

December 19, 2026 in Berlin · [Implementation](build-log-agent-v68-Codex.md) · [Frozen source](agent_v68.py) · [Metadata](agent_v68.json) · [Build gate](dist/gate-v68.json) · [Independent results](analysis/v68-build/README.md)

**Evaluation only.** The offline release audit rejects this version because unauthorized purchases and cart edits remain reproducible. The local build passes its technical checks. No external submission, qualification, main race or paid run was made.

[Decision](update-plan-agent-v68-Codex-2026-12-19.md) `177d71fefb7b94078224c994cd34b145aca408e2` selected the same source as implementation `b3f3cc7897531063e9e6b8446faad09fa104c421`. The archive, source, distribution and selected trial match at 899,729 bytes with 270 bytes of usable room. SHA-256 is `f76f342ab42dff36c2517c9a7cee2a2fe1d59eba86450628776daaeb138e5a83`. Only the two reply decisions change behavior. All 1,281 function signatures match.

Two installed builds agree across 107 comparisons. The [team comparison](analysis/v68-build/team-Codex.txt) matches the fresh pre-freeze check. The [49 current checks](analysis/v68-build/gates-Codex.json) pass and earlier exceptions remain recorded. All [27 study reports](analysis/v68-build/validation-Codex.json) reproduce the decision results. The 4,941 store visits preserve all 1,457 valid purchases and improve 113 refusals, leaving 479 prohibited purchases. The independent railway store still has 45 prohibited purchases in 260 visits. The separate cart study still has 12 unauthorized edits and eight prohibited payments per 128 visits. No race score follows from these studies.

After freezing, the [decision audit](analysis/v68-plan/audit-Codex.py) with `--release` reproduced the [original findings](analysis/v68-plan/audit-Codex.json) and returned failure as expected. The audit evaluates the approved trial. A byte comparison independently binds that trial to this archive.
