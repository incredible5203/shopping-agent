# VENUS fork attempt with wallet emerald, hotkey hot1 (December 8, 2026)

The user reported on December 8, 2026 that an attempt to submit the VENUS fork
with wallet `emerald`, hotkey `hot1` also failed. The user had chosen that
wallet to avoid the similarity check. Before the attempt, the assistant
explained that ORO compares the submitted code against other miners' agents
whatever the wallet, so a wallet change cannot avoid the check. The assistant
also supplied a staging step that stops when code or prompt similarity to the
source exceeds the then-current team ceiling of 0.90.

**Artifact measured before the attempt** (`forks/venus/dist/agent.py`):

- 887,976 bytes, SHA-256 `b8c32b60…`.
- Against VENUS v10: structural Jaccard 0.950, source containment 0.983,
  prompt Jaccard 0.64, 1,518 identical normalised functions.

**Not supplied:** the CLI output. Unknown:

- whether ORO rejected the upload, which would start the full 18-hour cooldown
  on `emerald`/`hot1`;
- whether the local staging check stopped it before any upload;
- the registration and OpenRouter state of `emerald`/`hot1`.

Add the exact output when available. Never record keys or wallet secrets.

**Consequence.** The user lowered the fork track's binding check to code
structural Jaccard 0.60 or below
([AGENTS.md](../../../AGENTS.md#public-winner-fork-submissions-user-december-8-2026)).
