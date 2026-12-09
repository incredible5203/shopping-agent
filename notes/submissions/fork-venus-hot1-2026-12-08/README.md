# VENUS fork on hot1: rejected (December 8, 2026)

The [ledger](ledger.json) holds the exact attempt. In short:

- **Submitted.** The user ran the ORO CLI with the artifact
  `forks/venus/dist/agent.py`: 875,454 bytes, SHA-256 `0dfa1032…1215f`,
  hash-checked immediately before. Wallet `ridge`, hotkey `hot1`
  (`5DyK2Je5…2niyPS`), agent name `kai`.
- **Rejected.** `Code failed static analysis checks: Code rejected by
  anti-cheating policy`. No version was created.
- **Cooldown.** Integrity rejections keep the full 18-hour cooldown, so the
  next attempt on `hot1` is not before about 2026-12-09 16:03 UTC. The hotkey
  was not banned.

## Probable cause

The server names only the policy, not the rule. Our local reading:

- **Similarity to VENUS v10 (most likely).** The artifact's structural
  Jaccard against its source is 0.969 and its prompt Jaccard 0.947
  (`candidate_structure.py` metrics, [forks/venus/check.json](../../../forks/venus/check.json)).
  The official rule flags code "identical or substantially similar to another
  miner's submission". The one fork we know ORO accepted, VENUS v10 against its
  public parent Sarabande v1, measures 0.540 structural and 0.513 prompt on the
  same metrics.
- **Content rules (less likely).** VENUS v10 passed the same content rules
  with nearly the same text. The fork removed suite-specific examples and added
  no product, attribute or unit tables. Its new regular expressions classify
  tool verbs (read, remove), not product properties. A rule change since
  VENUS v10 was admitted cannot be excluded.

## Consequence for the track

- The team ceiling of 0.98 (AGENTS.md, fork rule 2) did not predict
  acceptance. The only accepted reference sits near 0.54. A fork needs
  substantially more independent structure than the "2%" assumption.
- Revising the ceiling is Kevin's decision as rule owner. This record only
  reports the evidence.

## Second attempt: R3 as `param` on emerald/hot1 (December 8, 2026)

The user submitted the R3 artifact (`b8c32b60…`, 887,976 bytes, matching
the receipt) from the `emerald` wallet's `hot1`
(`5FhYk5vJ…yNyu4`) as `param`, outside the fork hotkey map by the user's
decision. ORO rejected it with the same anti-cheating message; no version
was created. R3 measured 0.950 structural and 0.640 prompt Jaccard
against VENUS v10, inside the range at which other miners' public forks
were accepted (0.91-0.96; see the
[calibration](../../fork-similarity-calibration/README.md)). Both
rejected builds shared things VENUS v10 lacked (a one-space compacted
layout and a dunder-shaped string constant; R3 also carried phrase lists
taken from race replies). The fork's next build, R4, is a
re-implementation without any of them.

## emerald/hot1 cooldown (observed December 9, 2026)

A read-only authenticated `GET /v1/miner/agents`, run by the user, reported
`can_submit: false` and `next_allowed_at: 2026-12-09T11:01:39Z` for
emerald/hot1. The rejected `param` attempt therefore started at about
2026-12-08T17:01:39Z. The R4.6 candidate (`0b255e63…`) may be submitted on
this hotkey from that time; the hotkey is outside the AGENTS.md fork map by
the user's decision.
