# fork_2 v79 implementation

20 December 2026 in Berlin · [Decision](update-plan-agent-v79-Codex-2026-12-20.md) · [Independent results](analysis/v79-build/README.md)

A buyer may ask for the words “I approve” on an item, ask about shipping twice and finally permit payment. v79 keeps a recognized payment restriction during the questions and checks the original price ceiling after a qualifying short grant. An instruction to wait for permission now preserves the adjoining ceiling just as an instruction to wait for approval does. Extra spaces in a previously recognized inscription no longer change the cancellation decision on the tested paths.

The [implementation verifier](analysis/v79-build/implement-Codex.py) pins the planning commit and the full source inventory, verifies the 365-byte layout reduction independently of behavior, checks every generated source and reverses the executable changes in the AST. They are confined to the opening condition in `read_budget` and the history, snapshot and renewal branches of `note_reply`. No new approval, tool, model call, question or additional read was introduced.

The evaluated source is 899,945 UTF-8 bytes with 54 usable bytes remaining. SHA-256 is `efa71a6e4a74f024d9eed983ea480ab9bba27464f82102ea9ae2f5d6236cc825`. The two independent store tests preserve 152 valid purchases and avoid 136 unauthorized payments and eight prohibited edits. More failures remain in both the fresh tests and the prior controls. This is an evaluation build only.
