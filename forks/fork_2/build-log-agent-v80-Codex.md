# fork_2 v80 implementation

20 December 2026 in Berlin · [Decision](update-plan-agent-v80-Codex-2026-12-20.md) · [Independent results](analysis/v80-build/README.md)

A buyer may ask for “Please pay now” to be printed on a sign, inquire about postage and then say they will pay personally. v80 recognizes more complete fee questions and quoted instructions. It preserves a payment hold on two exact nested forms of a shipping question and on specified direct requests to wait. After a qualifying exchange it enforces both the original and new amount conditions, keeping the strict comparison at equality.

The [implementation verifier](analysis/v80-build/implement-Codex.py) independently reverses the changes in the syntax tree. Semantic edits are confined to `note_reply`. The resulting agent is 899,871 UTF-8 bytes with 128 usable bytes. SHA-256 is `7628e9763fd3389ec495c692073c552db9cbc91fee3fa50aa24188f0ff381541`.

The two fresh studies preserve 192 valid orders, prevent 176 charges and prevent 16 cart changes. The multi-unit shop exposes a remaining failure before dialogue begins. The initial request parsers miss the hold and limit. This evaluation build still has unauthorized effects, missed orders and repeated rejected writes.
