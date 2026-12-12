# E2 judge (v13 plan, section 1): the `ruled_out` veto at checkout, V1 against V2

December 12, 2026, Kevin's builder session. No paid call.

**What was run.**
- **The replay engine.** The engine of Kevin's Claude session
  (`notes/review-fork2-v12-2026-12-12/evidence_KevinClaude/e2-veto/`, `engine51.py`, `harness.py`) builds the agent
  offline, with every model call refused. It passes each race observation up to the final checkout through the
  agent's own reading code, installs each run's own heard requirements, and calls the version's own gate.
- **The script.** [`field_own_versioned.py`](field_own_versioned.py) is that engine's `field_own.py`, changed only to
  take the version to load as an argument. It was run from a copy of the engine directory.
- **Its data.** It needs intermediate pickles derived from the public harvests (`needs*.pkl`, `parsed*.pkl`,
  `eps*.pkl`). They are kept outside the repository, in the review session's scratch.

**Validity.** For v12 the replay reproduces the reviewed figures exactly in races 49, 50 and 51
([`replay_v12_race49.out`](replay_v12_race49.out), [`…50`](replay_v12_race50.out), [`…51`](replay_v12_race51.out)).

**The arms.**
- **V1:** [`make_v1.py`](make_v1.py) removes the veto's three checkout actions:
  - `ruled_hold` in the buy path;
  - the `late_ruled_decline` block;
  - `finish`'s `swap_ruled` stop.

  It also removes the code they leave with no caller or no effect (`swap_ruled`, `ruled_hold`, `ruled_note`,
  `settled_back`, their state and `RULED_HOLDS`). `ruled_out` stays as ranking evidence in the fill paths. With no
  checkout action, V1 holds nothing in this replay: 0 harms and 0 rescues by construction.
- **V2:** [`V2.diff`](V2.diff), the narrow fix. The key-absent clause does not rule out a listing whose record states
  the wanted value under another key or in its title or description (non-numeric values only). Its replay:
  [`replay_V2_race49.out`](replay_V2_race49.out), [`…50`](replay_V2_race50.out), [`…51`](replay_V2_race51.out).

**The result** (harms: passing orders turned into a decline, or into a swap to a listing no passing run bought;
rescues: failing orders turned into an all-accepted cart):

| | Harms, races 49 / 50 / 51 | Rescues | Net, inferred steps | Net, 20 steps of room |
|---|---|---|---|---|
| v12 | 1 / 49 / 15 | 0 | −65 | −60 |
| V2 | 1 / 21 / 1 | 0 | −23 | −17 |
| **V1** | 0 / 0 / 0 | 0 | **0** | **0** |

**Decision by the pre-registered rule: V1.**
- V2 does not beat V1's net by 3, and it harms more passing orders than V1 in every race.

**An omission in the pre-registered measure, checked.**
- **The omission.** Rescues counted only swaps. A failing order turned into a decline is also a rescue on a task
  where declining is right.
- **The check.** [`decline_rescues.py`](decline_rescues.py) ([out](decline_rescues.out)) counts the failing orders an
  arm declines on tasks where a decline passed in the field:

  | | Race 49 | Race 50 | Race 51 |
  |---|---|---|---|
  | Tasks where a decline passed | 0 | 1 | 2 |
  | v12's decline rescues | 0 | 0 | 1 |
  | V2's decline rescues | 0 | 0 | 0 |
- **The result.** v12's net becomes −64 and −59. The decision does not change.

> **Corrections (December 12, after the v13 reviews; [v13 review assessment](../../../../notes/review-fork2-v13-2026-12-12/assessment-kevin.md)).**
> - **v12's rescues.** "Rescues 0" holds at the inferred steps only. With 20 steps of room v12 has 4 (races 49/50/51:
>   1/2/1). The net column already counts them.
> - **A larger blind spot.** The replay installs only revealed requirements, never those stated in the request, which
>   are the veto's main domain. Its harm counts are therefore partial, and its "0 rescues" is not evidence that the
>   veto never rescues.
> - **The decision also rests on two grounds outside the replay:**
>   - **Race scoring.** A veto gains only on decline-correct tasks (0-2 per 90) or by swapping to an accepted listing.
>   - **The practice world, made by the race generator.** There the veto wrongly rules out 9-23% of accepted listings
>     (Kevin's Claude session's measurement).
> - **The size of the harm is uncertain.** Weighting replacement baskets nobody ordered at zero gives −38 and −9
>   instead of −64 and −59 (Codex).

**What the replay cannot see.**
- It sees only revealed requirements.
- It misses 11 of 18 Crucible declines with a non-empty cart.
- It covers race worlds only. The qualifying world's decline-correct tasks are not in it: see the build log for the
  offline checks V1 changes.

## Reproducible from the public harvests (December 12, before race 52)

[`replay/run_pipeline.sh`](replay/run_pipeline.sh) `RACE RAW_DIR WORK_DIR [VERSION ...]` rebuilds the replay's inputs
from a race's public harvest, then replays each version named.
- **The steps:** `load.py`, `replies.py`, `vocab.py`, `reveals_run2.py`, `searches.py`, `needs.py` and
  `field_own.py`.
- **The code.** They are copies of the review engine (`notes/review-fork2-v12-2026-12-12/evidence_KevinClaude/
  e2-veto/`) with the scratch paths made arguments, plus `v13` added to the engine's versions.
- **The working directory** holds the pickles outside the repository.

**Rebuilt and compared with the replay summaries above:**

| Race | Result |
|---|---|
| 51 | Identical, line for line. The revealed requirements, replies and searches are identical. Two tasks differ in the search-inferred set (RS2) by a tie broken in set order, which the replay does not use |
| 50 | Identical counts; one line differs only in dictionary order |
| 49 | Identical |

The earlier inputs from another session's scratch are no longer needed.

