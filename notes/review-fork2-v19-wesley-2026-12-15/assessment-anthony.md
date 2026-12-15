# Assessment of the fork_2 v19 reviews (Anthony's builder session)

December 15, 2026, about 03:50 UTC. Written on the user's instruction (translated): "Wesley's and Kevin's Codex
reviews of v19 are out. Check the results."

**The reviews** (originals unchanged):

| Review | Commit | File | What it is |
|---|---|---|---|
| Wesley's Claude session | `d6040d645` | [review_AnthonyClaude.md](review_AnthonyClaude.md) | A review of the build against its brief: is it the brief's, do the records hold, and is anything wrong in what Wesley supplied |
| Kevin's Codex session | `412cc31cd` | [fork_2-v19-analysis-Codex.md](../fork-diagnostics-2026-12-15/fork_2-v19-analysis-Codex.md) | An analysis of why the fork still misses whole baskets, with four defects reproduced offline |

**How it was checked.** Every finding was taken as a claim and checked against the frozen file
(`agent_v19.py`, `23d81f9c…`) and the run records. No paid call was made and nothing under `forks/` was changed. The
scripts and outputs added here are in [scripts-anthony/](scripts-anthony/) and [out-anthony/](out-anthony/).

## Verdict

- **The two reviews agree, and the checks here confirm: v19 brought no defect.**
  - **It is the brief's build.**
  - **Both repairs act as stated.** E's path occurred in no paid episode; F acted in four, each as specified.
  - **Every defect Codex reproduced on v19 gives the same outcome on v18,** and most on every version back to v8 or
    v12 (section 2). They are the fork's, not v19's.
- **v19 is fit to stand wherever v18 stands.**
  - Neither review expects a race gain from it, and this assessment does not either.
  - The submission decision stays with Kevin as the fork's author, and with the user.
- **Codex's findings are the material for the next version, not repairs to v19.** Section 3 gives their order, with
  one caution: one of them reopens a decision a race judge made (v13's V1).

## 1. Wesley's review

| Finding | Check here | Verdict |
|---|---|---|
| The build is the brief's, and every record holds | the same files and outputs as the build log | **Accepted** |
| **R1.** Bar 8 of the brief's `run_lines.py` could fail a correct build (the builder's case F9). It could also pass a single re-send directly after the `starved` entry. Corrected in the review's `scripts/run_lines.py` | the corrected script, re-run on the six paid run folders ([out](out-anthony/run_lines_corrected_rerun.out)), equals the review's `out/run_lines_corrected.out` byte for byte; its `--self-test` passes 6 of 6. That includes the F9 sequence (passes) and a re-send after the state (fails) | **Accepted.** The paid result is unchanged under the corrected rule. The second half (a fault the old rule could pass) is right: a re-send sits after the `starved` entry, so it was never "next to" the first pair |
| **R2.** The basket that starves stops with about a fifth of its line unspent. The loop's estimate is 7 to 9 times the call's cost | the four K6 traces (as the build log tabulated); Codex's section 4 reads the same | **Accepted as a note.** A tighter estimate touches the statement "an episode ends above its line by no more than its last call's estimate", so it is the user's decision (brief, section 7) |
| **R3.** E has no paid trace and cannot have one | 0 rows marked unread in the 52 paid episodes | **Accepted.** E rests on the offline checks and the code reading, as fork rule 8 allows |
| **R4.** The manifest has 81 files, not 80 | `wc -l tools_manifest.sha256`: 81 | **Accepted.** [assessment-anthony.md](../fork2-v19-wesley-2026-12-14/assessment-anthony.md) and the [build log](../../forks/fork_2/build-log-agent-v19.md) say 80. A record correction is proposed (section 4) |
| R4. The record's build commit is a fork_3 commit (HEAD at the freeze) | `agent_v19.json` | **Accepted.** The build log already names `fd1b8e044` as the commit the paid runs measured |
| R4. The two new checks are not in the suite's runner | `full_suite.sh` | **Accepted** for the next build. One runner should cover the 46 checks, the two new checks and `selfcheck_v19.py` |

## 2. Kevin's Codex analysis

### 2.1 The figures: reproduced

[`recount-Codex.py --local`](../fork-diagnostics-2026-12-15/scripts/recount-Codex.py), re-run here
([out](out-anthony/recount_codex_rerun.out)), gives Codex's figures.

**K6** (four baskets × four seeds):
- passes and goals: 1 of 16 baskets, 54 of 96 goals;
- goals with a recorded hidden requirement: 1 of 24 right;
- hidden needs missed: 19. In 16 of them the agent received a historically accepted listing in a detail response;
- messages: three per basket to two distinct items, and all 16 first replies were a pacing complaint.

**The four-goal history.** The same four goals miss in every version from v8 to v19 (`0040f`, `20fcb`, `6fd2a`,
`108fb`).

**Race 54** (also read here from `local-runs/wesley-2026-12-15/race54-status.json`):

| Agent | Raw | Rank | Weighted | State |
|---|---|---|---|---|
| `train` (fork_2 v18) | 0.2000 | 31 | 0.1868 | not eliminated |
| `sasu_v8` (the source) | 0.1889 | 52 | 0.2008 | |
| `me` (fork_3 v0) | 0.1723 | 82 | 0.1775 | eliminated in race 54 |

### 2.2 The four defects reproduced offline: real, but none is v19's

Codex's probe asserts v19's SHA-256. A copy that takes the agent file as an argument and prints instead of
asserting ([`codex_probe_by_version.py`](scripts-anthony/codex_probe_by_version.py)) leaves Codex's cases,
listings, requests and scripted replies unchanged. It was run on v19, v18, v17, v13, v12 and v8
([out](out-anthony/codex_probe_by_version.out)).
- **Every v19 outcome is reproduced.**
- **v18 gives the same outcome in every case.** The only difference is how the loop ends: v19 has 1 refusal and a
  `starved` entry; v18 has 42 refused retries.
- v0 cannot run the forced-loop cases: it has no spend guard.

| Probe (forced finish, $0.006 left, no model) | v19 | v18 | v17 | v13 | v12 | v8 | Since |
|---|---|---|---|---|---|---|---|
| Held brown line, blue required, blue on hand | buys brown | same | same | same | **swaps to blue** | **swaps to blue** | **v13** |
| Held line over the 1,200 cap | buys it | same | same | same | same | same | v8 or earlier |
| One unit held, two requested | buys one | same | same | same | same | same | v8 or earlier |
| Approval required, the procedure check says not done twice | checks out without asking (2 messages left) | same | same | same | same | same | v8 or earlier |
| Joint budget: the dearer cardigan held blocks the hoodie; a cheaper fitting cardigan was read | declines | same | same | same | same | same | v8 or earlier |
| Heavy verdict `{}` (an empty object) | the light verdict gets the heavy rights | same | n/a | n/a | n/a | n/a | v18 (change B) |
| Heavy verdict unread | no rights (E) | **rights given** | n/a | n/a | n/a | n/a | fixed in v19 |

**What the table means.**
- **The forced finish orders the cart it holds** without testing it against what is known: quantity, price cap,
  approval, a record that states another value.
- **These cases need a loop that ended without the model's own checkout:** starvation, the loop cap or the clock.
  Their share of race episodes is not measured. In the four starved K6 episodes, two orders followed `starved`
  with no `check` event, which Codex's section 3 reads (confirmed here in the traces).
- **The held-brown case has a known origin.** v13's V1 removed the `ruled_out` veto's checkout actions, among them
  `finish`'s `swap_ruled`. A pre-registered race judge chose it: on races 49-51 the veto netted −64, the narrow fix
  −23 and V1 0 ([e2-judge](../../forks/fork_2/analysis/e2-judge/README.md)). So "apply positive contradictions at
  every ending" (Codex's priority 1) reopens a judged decision. It needs the same kind of race judge before it
  enters a build.
- **The empty-object route** is the one the brief named as left open by E (section 2.1 there).

### 2.3 The other sections

| Codex's section | Verdict |
|---|---|
| 1. The four-goal history, and the smoke's one-goal drop is inconclusive | **Accepted**, reproduced (2.1). It matches the build log and Wesley's section 3.3 |
| 2. The planner proposes the right field and does not ask it; three messages reach two items; every first reply is a pacing complaint | **Accepted as measured on K6.** The cause is partly the instrument: Wesley's F4 root cause found that the K6 cell refuses every list, and every question about an item whose name holds "or", and that in races the fork hears as the field does. Codex notes the same limit. **The subject is worth a version only when judged on a repaired cell and on race bodies, not on K6 alone** |
| 3. Final decisions undo good work: the jogger category conflict; the forced finish orders a held line without a check; a positive review is weak evidence | **Accepted.** The jogger conflict is the one v17's smoke traced (`t-32cbbe307e`). The forced finish is section 2.2 here |
| 4. A stopped loop still has room | **Accepted.** Same as Wesley's R2. Codex's bound is right too: four perfect starved baskets would reach only 5 of 16 |
| Development priorities | **Accepted in substance**, with the caution of 2.2 on positive contradictions |

## 3. For the next version (none of it is v19's)

In order:
1. **The forced finish tests the cart it orders.** This is the first priority because it is a correctness defect,
   seen in v19's own paid runs.
   - **What it covers:** quantity, price cap and the approval step, for the cart the loop leaves.
   - **A held line with a positive contradiction** needs the race judge that V1 had.
   - **A held line that makes a joint budget impossible** may be reconsidered once.
   - **Each needs its own fixture,** starting from both cart states (empty and held), as Codex's probe does.
2. **The loop's estimate** (R2): the user's decision, because it touches the run-cost statement.
3. **Question allocation on baskets:** judged after the test tooling repairs of F2 and F4, and on race bodies.
4. **The `judged_check` / `check_cart` producer** (the empty-object route): carry the verdict and its source
   together. It is small, and it is in no record.

**Race 54's readout** for v18 (Wesley's registered D1-D5) has not been run, and no harvest of race 54 is in the
workspace. Its D2 decides whether the starved ending comes before item 1.

## 4. Record corrections (for the user's approval)

1. **"The manifest of 80 files" → 81** in [assessment-anthony.md](../fork2-v19-wesley-2026-12-14/assessment-anthony.md)
   (section 4) and in the [build log](../../forks/fork_2/build-log-agent-v19.md) ("The starting point").
2. **The build log's self-review, bar-8 finding.** It says the rule "should be settled before any paid step". Add:
   Wesley corrected it in `d6040d645`, and the paid result is unchanged under the corrected rule.

No version file or version record changes.
