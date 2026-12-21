# fork_2 v86 freeze

21 December 2026 in Berlin · U87 · [Build record](build-log-agent-v86-Codex.md) · [Verification](analysis/v86-build/README.md) · [Version metadata](agent_v86.json) · [Local builder report](dist/gate-v86.json)

The common writer archived [agent_v86.py](agent_v86.py) from the committed working and distribution sources. All three are byte-identical at 899,957 bytes, SHA-256 `2570d27ed7472c04b378af9b33890de5aed220e4fc69c3611d9698df78c5da65`. Reversing the three reviewed edits restores the complete v85 input. The [selected trial](update-plan-agent-v86-Codex-2026-12-21.md) adds an edit restriction and keeps sender checks active after a direct cancellation. The rejected direction and payment alternatives remain outside the archive.

The main local set stays at 7,024/7,392. The [independent orchard](analysis/v86-build/orchard-results-Codex.md) gains 192 complete successes with no lost success or increased effort. The remaining 280 failures include edits after cancellation, missed new orders and over-limit or unapproved payments.

**Evaluation only.** No new submission, paid inference, wallet action, release recommendation or estimate of future race performance accompanies this checkpoint.
