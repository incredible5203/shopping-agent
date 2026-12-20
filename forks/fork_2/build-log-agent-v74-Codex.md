# fork_2 v74 implementation

20 December 2026 in Berlin · [Decision](update-plan-agent-v74-Codex-2026-12-20.md) · [Independent results](analysis/v74-build/README.md) · [Validation](analysis/v74-build/validation-Codex.json)

U75 starts at frozen v73 and reproduces the v74 decision from commit dfa5cf718. The first technical build matched SHA-256 `7d9936144ddd851a6715f57975123313d66266cfbae87a308ad33963606ba342`. The [first report](analysis/v74-build/first-Codex.json) passed technical checks, yet the independent fixed dialogues lost eight valid orders when the buyer had already approved the current displayed bill. The decision's regression rule excluded those bytes.

The corrected version checks original payment duties in `CartGate.purchase_duty_hold` and retains narrowly verified direct approval in `Interview.note_reply`. It changes only these two method bodies. All 1,281 signatures are preserved. A larger indentation-only pass, already tested in the plan, saves 1,455 bytes on 201 continuation lines. Token, AST and 2,122 compiled block comparisons cover the layout separately. The executable changes use 1,403 bytes. The [installed artifact](analysis/v74-build/development-Codex.json) has 899,450 UTF-8 bytes with 549 usable bytes and SHA-256 `b7be3539e1f5576641a3d473a54a98e7fe2a4baf12db9278adafd86464d14aaa`.

The fixed dialogues retain all 32 valid purchases and prevent 16 unauthorized payments. The original 138 runs retain all 20 passes and prevent two wrong orders. The 74 extra stress cases expose additional repeated inference after a blocked purchase. Five prior legacy subsets remain partial and outstanding unsafe cases block release. No provider, payment or submission was used.
