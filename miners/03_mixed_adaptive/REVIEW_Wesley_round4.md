# Fourth review of `mixed_adaptive` (unchanged control `preserved_round3`): Wesley

| | |
|---|---|
| Reviewed artifact | [`agent.py`](agent.py): 272,012 bytes, SHA-256 `71e26ed4…`, byte-identical to the round-3 file at `9fff25e` (as [refactor-control.json](../refactor-control.json) records) |
| Commit reviewed | `1211214` (this file intentionally unchanged) |
| Documents reviewed | [wesley-round3-decisions.md](../../notes/wesley-round3-decisions.md) ("Why preserve mixed adaptive", Phase 5), [independent-family-remediation.md](../../notes/independent-family-remediation.md) |
| Date | 2026-12-03 |
| Method | Suite re-run (1,070 passed). The structural-independence analysis (§2). The round-3 routing probes re-run against this file. The round-2 probes were last run on these same bytes in round 3. No network, no inference, no archived code execution. Nothing in the repository was changed except adding this file. |

---

## 1. Summary

- **Preserved deliberately.** This is the control for the two rewrites (Kevin's Phase 0). It is now the only file containing the old shared engine, and it no longer overlaps structurally with the other two (§2).
- **Every known defect remains,** re-verified today where it concerns routing:
  - **M1:** the local practice harness's default `SANDBOX_MODEL` aborts every task with zero actions.
  - **M2:** `INFERENCE_PROVIDER=chutes` aborts.
  - **M3:** one transient error, a 429 included, disables Sonnet for the episode.
  - **M4:** an actor-only 400 moves planning to the fallback model.

  The round-2 defects are unchanged on the same bytes: X1, X2/MA3, X3, X4/MA1, X5, X6, X9 (see `REVIEW_Wesley_round2.md` and `REVIEW_Wesley_round3.md` in this folder).
- **The three families are now uneven.** The rewrites fixed M1, M3 for 429s, and M4; mixed has none of those fixes, and with default settings it can't even run locally. A practice comparison now would compare two repaired rewrites with an unrepaired control, and mixed would score 0 locally for configuration reasons, not strategy.
- **Recommendation:** do Kevin's **Phase 5** (a repaired mixed version under a new identity) before any comparison or any `hot3` deployment decision. Keep the current file as the control.

---

## 2. Compliance with ORO's code requirements

The governing rules, from ORO's public code-requirements page (oroagents.com/docs/miners/code-requirements, read 2026-12-03):

- Submissions are checked for **structural** similarity against other miners' agents.
- Each hotkey counts as a separate miner, **including hotkeys on the same coldkey**, and "submitting the same agent from multiple hotkeys" is flagged.
- An agent "must contain meaningfully different logic". Renaming, reordering, model or configuration changes and unreachable padding don't count.
- Code and prompts are checked separately.
- Unpublished work from another hotkey may not be reused.

[wesley-round3-decisions.md](../../notes/wesley-round3-decisions.md) set the right goal: genuinely independent implementations, not cosmetic edits tuned to a detector. I checked whether `1211214` meets that goal. I did not try to estimate or reduce any detector score.

| Check (read-only, nothing executed) | Result |
|---|---|
| Structural overlap. AST with every identifier, attribute name and literal normalised away, compared as 12-node shingles. | New single vs new multi: about **3%** containment each way. Each new agent vs the old shared engine (still in mixed): about **3–4%**. Calibration: the pre-rebuild single bundle vs mixed scores **100%**. |
| Whole functions with identical normalised structure (≥ 25 nodes) | Single ↔ mixed: 1 (`_decimal`-style parser). Multi ↔ mixed: 1 (token counter). Single ↔ multi: 0. The near-identical ones are a path helper, the approved-model fallback chain (the same policy, implemented twice) and the telemetry writer. |
| Prompts (string literals ≥ 200 characters) | Single ↔ multi: one shared run of 65 characters (a JSON-shape fragment). The 0.24 sequence ratio comes from common English, not copied passages. Single or multi ↔ mixed: about 0.09. |
| Archived winners and raw leaders (333 sources) | Highest structural containment of either new agent in any one of them: about **5%** (generic Python patterns). |
| Banned constructs | No `base64`/`binascii`/`codecs`/`zlib` imports, no `exec`/`eval`/`__import__`, no non-ASCII or bulk-renamed identifiers. The short names are ordinary loop and comparator variables. |
| Submission history | `miners/registry.json` records `submitted: false` for all three, so no earlier copy of the shared engine is live on another hotkey. |

**Conclusion:** the two replacements are independent rewrites, not disguised copies. Mixed is now the only file carrying the old engine, and it no longer overlaps structurally with the other two. My shingle metric is not ORO's detector, and ORO publishes no threshold, so this is evidence, not clearance. Keep the decision record's rule: don't iterate submissions against the detector.

---
## 3. Weak points of `mixed_adaptive` (all carried over), ranked for Phase 5

| Priority | Item | Status today | Where verified |
|---|---|---|---|
| 1 | **M1:** default local `SANDBOX_MODEL` aborts every task | Open | Round-3 probe R1, re-run today |
| 2 | **X4/MA1:** a free-text budget or value revision latches as pending and blocks every finish | Open | Round-2 V5/V6, round-3 re-run (same bytes) |
| 3 | **X3:** membership, opening and binding confirmations need an exact `yes` ("Yes." fails) | Open | V1 (same bytes) |
| 4 | **X2/MA3:** an approved listing still fails membership; the agreed fix is a combined membership-and-purchase question | Open | Approval probe (same bytes) |
| 5 | **M3:** any failed request without a cost receipt, a 429 included, disables Sonnet | Open | Specialist probe, re-run today |
| 6 | **X1:** decline and optimum are unreachable with ordinary tools | Open; same policy decision as single S5 and multi O1/O2 | V3/V4 (same bytes) |
| 7 | **M4:** an actor-only 400 quarantines the model for planning too | Open | Round-3 probe R4, re-run today |
| 8 | **X5, X6, X9, MA2:** an unbound field blocks the whole plan; oversized questions are silently dropped; search hits are pending across items; opening claims need an exact `yes` | Open | Round 2 |

## 4. Phase 5 guidance

1. **Port the routing fixes first, as behaviour.** M1, M3 and M4 are fixed in the rewrites: ignore `SANDBOX_MODEL`, use `ORO_MINER_MODEL_PIN`, and scope quarantine to the request shape. They are small and policy-defined.
   - Implement them inside mixed's own `InferenceModelPolicy`, rather than pasting the rewrites' modules in. The three hotkeys should keep genuinely separate logic, and copying a module into all three would recreate shared code.
   - Re-run the §2 independence analysis after Phase 5.
2. **Then X3 and X4.** Add proposition-aware reply interpretation and grounded free-text revisions with confirmation questions, per the round-2 decisions.
3. **Avoid the new brittleness found in this round's single and multi reviews:**
   - Don't classify tools or replies by keyword when a compiled, schema-checked role exists (single S3, multi O3).
   - Don't end the episode on a recoverable error observation (single S4, multi O8).
   - Never re-send an identical approval after a refusal or a counter-question (single S6, multi O4).
4. **Give the repaired file a new identity**, as the decision record says. Keep the current bytes as the control, and keep `mixed_adaptive.v1` frozen.

---
## Appendix: evidence and method

- **Suite.** `pytest -q tests` → **1,070 passed**. `implementations/*/agent.py` are byte-identical to `miners/01_*` and `miners/02_*`. `miners/03_mixed_adaptive/agent.py` is byte-identical to `9fff25e`. All three `baselines/v1/agent.py` keep their recorded SHA-256 values.
- **Independence analysis.**
  - Python `ast`, with every identifier, attribute name and literal normalised.
  - 12-node shingle containment and Jaccard.
  - Whole-function matches of at least 25 nodes (exact, and ≥ 0.85 sequence ratio).
  - Prompt comparison of string literals of at least 200 characters.
  - Calibrated with the pre-rebuild single bundle, which scores 1.0 against mixed.
  - Scanned against 333 archived winner and raw-leader sources.
  - Read-only throughout; no source was executed.
- **Single and multi probes.** Run through scripted proxies against the actual files.
  - The plain world has BM25 top-10 search with no total, a view tool, a message tool, buy and decline.
  - The scripted model returns ideal, grounded extractions unless a probe says otherwise, so the failures are in agent code, not model quality.
  - The probes do not measure real model interpretation, latency or live scores.
- **Upstream evidence cited.**
  - `public/oro/src/search_engine/worlds.py:213-237`: BM25 top-k search, with no total or continuation.
  - `public/oro/subnet/tests/world_pack_fixture.py:79-82`: the test world's tools `find(query)`, `ask(text)` "Message the shopper; the reply is the result." and `buy(id)` "Order one listing and finish.", with no detail tool and no quantity parameter.
  - `private/oro/winners/research/public-request-taxonomy.json` (from `raw/suite-160-problems.json`): all 30 public suite-160 requests state budgets in "US cents", mention stock wording and carry a decline / "nothing found" rule; 9 of 30 have a cheapest objective.
- **Probe scripts.** The scripts are not committed. Each finding states the inputs and the observed result, which is enough to turn it into a regression test.
