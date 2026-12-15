# fork_2 `agent_v19.py`: build log

Kept by Anthony's builder session. **The plan is Wesley's**
[v19 build brief](../../notes/fork2-v19-wesley-2026-12-14/v19-build-brief.md), revision `52aaabb70`. The first
version (`730b48347`) is not built. The brief was assessed in
[assessment-anthony.md](../../notes/fork2-v19-wesley-2026-12-14/assessment-anthony.md) (`a5256dd9d`): both repairs
agree with v18's code, and the brief's bytes are the bytes to build.

**The instruction** (December 15, 2026, translated): "You take charge of the fork_2 v19 build. Wesley has written a
concrete document for the v19 build. Build by following the document closely, and when the build is done, review
yourself whether all the logic was implemented correctly."
- **Recorded in AGENTS.md** ("Public-winner fork submissions", "Roles") in `2a4e252ff`.
- **The submission decision** is not part of the instruction. It stays with the fork's author.

**The starting point.** v18's bytes (`agent_v18.py`, `9ea1bde8…`, 788,651 bytes). Step 2 of the brief held:
- `agent.py`, `dist/agent.py` and `agent_v18.py` were v18's;
- the last commit on `agent.py` was `890e06a09`;
- no v19 path existed;
- the brief's manifest verified. It lists 81 files; "80" was written here first (corrected December 15, approved
  by the user, after Wesley's v19 review, R4).

**v19 claims no gain in score.** Both repairs act on rare paths:
- E's path occurred in none of 5,979 recorded cart reviews;
- F's path occurred in 1 of v18's 656 exit-judge episodes.

Outside them v19 does what v18 does.

## The two repairs: root cause and general change

The brief states both in full: section 2.1 for E, section 2.2 for F.

| | Root cause | The change in general terms | Code |
|---|---|---|---|
| **E** (finding F1 of the v18 review) | v18 took "the last judgment call that answered" to mean "came back without a status". A reply can come back and be thrown away: `ask_models` marks it `unread` and `judged_check` keeps the light verdict | A row counts only when its reply was read | `CartCheck.check_cart`: `and (not row.get('unread'))` in the filter |
| **F** (finding F3; [f3-root-cause.md](../../notes/review-fork2-v18-wesley-2026-12-14/f3-root-cause.md), section 6, points 1 and 2) | The episode had no state for "the loop's call no longer fits". The guard's refusal reached the loop as the same empty answer as a provider failure, so the loop retried and slept until its 150-second outage timer | The guard sets one state when it has refused every model of the loop's call; on that state the loop ends at once | `Runtime.start_counts` (the state), `Runtime.think` (counts refusals; sets the state and one `starved` trace entry), `Loom.turns` (`or self.starved` in the exit) |

**Left out on purpose** (brief, section 7):
- **The pass by code on the new state.** In the paid test it completed no basket, it pays light-model calls, and it
  has no clock of its own.
- **Change G** (Appendix B of the brief).
- **The route E leaves:** an empty object as a heavy reply.

## The build

[`make_v19.py`](analysis/v19-build/make_v19.py) is the brief's script, copied unchanged (6,892 bytes,
`5d1ebf7d…`). [Its output](analysis/v19-build/out/make_v19.out):
- v18 was read and its SHA-256 checked;
- 6 edits were made;
- exactly the four units differ from v18 (`CartCheck.check_cart`, `Loom.turns`, `Runtime.start_counts`,
  `Runtime.think`), no unit was added or removed, and no top-level statement differs.

**The result.** **789,004 bytes, SHA-256 `23d81f9c26caa4abba3177b448acdafd4f2784c0a6c20f6b663b899f620e360c`.**
- It is equal byte for byte to the brief's `reference/agent_v19_reference.py`.
- `diff -u` against v18 equals the brief's `out/diff_v18_v19.txt`: five hunks, 3 lines removed, 10 added, read by
  eye. No comment, constant, prompt or model changes.

**Two offline checks added** (copied unchanged from the brief;
[new_checks.out](analysis/v19-build/out/new_checks.out), equal to the brief's line for line):

| Check | SHA-256 | v18 | v19 |
|---|---|---|---|
| [`checks/starved_loop.py`](checks/starved_loop.py) | `0e93c54a…` | passed 2 of 6 (18 refused attempts, 15 sleeps, no `starved` entry) | **passed 6 of 6** (1 refused attempt, no sleep, one `starved` entry; the pass by code still runs on its own rule with $0.002 left; a provider failure is still an outage) |
| [`checks/review_unread.py`](checks/review_unread.py) | `31bb7676…` | passed 5 of 8 (an unread heavy reply gives the light verdict the heavy rights) | **passed 8 of 8** (no listing named and no review that stands after an unread heavy reply; v18's rule holds for a read one) |

## The offline gates (on the bytes `23d81f9c…`)

Every value the brief expects was met. **The build commit is `fd1b8e044e62d32b6682cae726234bbd90eae4d0`** (step 9:
`BUILD` for any paid run).

| Gate | Result |
|---|---|
| Build gate ([`dist/gate-v19.json`](dist/gate-v19.json), [out](analysis/v19-build/out/gate.out); exit 0) | **ok: true.** 789,004 bytes, `23d81f9c…`; size and `agent_main` true; no security fault, identity finding, explanatory text or team identity; 56 accepted collisions, the words `free` and `single` only; 369 compared; against `sasu_v8` structural Jaccard 0.810706, prompt 0.892027, 985 identical functions (v18 0.811428, 0.892027, 985); worst unpublished 0.077308 / 0.360532. `dist/agent.py` is `23d81f9c…` |
| Binding check 2 ([team_overlap_public.out](analysis/v19-build/out/team_overlap_public.out)) | **PASS.** 1,140 normalised functions and 192 long paragraphs, 982 and 173 of them in a public agent. fork_3's `agent_v0.py` and `dist/agent.py` share 85 functions and 82 paragraphs, **none outside public agents** |
| Originality against the source ([source_similarity.out](analysis/v19-build/out/source_similarity.out)) | **157 substantive reachable changes, none unreached** (v18 the same); 2 unreachable functions, the source's 2; reachable structural Jaccard 0.8342 (v18 0.835) |
| The suite, 46 checks, v18 against v19 ([suite_v18_v19.txt](analysis/v19-build/out/suite_v18_v19.txt)) | **46 identical, 0 different, 0 missing.** This includes the four the brief did not run (`lead_allocation`, `race_shopper`, `review_v9_cases`, `review_v10_cases`). The raw outputs are outside the repository, in `/work/_tensor/oro/local-runs/anthony-2026-12-15/v19-suite/` |

## The builder's self-review: is every piece of logic implemented correctly?

Asked for by the instruction. Its parts are the assessment (code reading against v18), the brief's two checks, and
the builder's own cases.

**The builder's own cases.** [`selfcheck_v19.py`](analysis/v19-build/selfcheck_v19.py) holds 11 cases beyond the
brief's checks: the edges of the code as written, and the rules around it that must stay as v18 has them
([out](analysis/v19-build/out/selfcheck_v19.out)).
- **v19 passes 11 of 11.**
- **v18 passes 7 of 11.** It fails exactly the four cases that need the state: F2, F3, F4 and F9.

| Case | What it asserts | v19 |
|---|---|---|
| F1 | light refused by the guard, spare fits and answers: the reply is returned, no state | ok |
| F2 | every model of the loop's call refused: `None`, the state set, one `starved` entry carrying the spend and the steps left | ok |
| F3 | refused again: still one entry; the state stays set | ok |
| F4 | after the state, a loop call that fits is sent and answered (the state never blocks a call) | ok |
| F5, F6 | the two early returns above the guard (call count; too little time): no state | ok |
| F7, F8 | other kinds refused (`note`, which asks the loop's two models; a one-model call as `ask_models` makes it): no state | ok |
| F9 | the finish turned back by the store: the loop is re-entered once, its call is refused once more and the loop leaves at once; the episode orders; no wait of a second or more; one `starved` entry. In v18, the same case waits 150 seconds in 15 sleeps | ok |
| E1 | a check of a lead (no light pre-check): heavy reply unread, then a light "not right" read: no listing named, no review that stands | ok (v18 the same) |
| E2 | light pre-check unread, heavy "not right" read: the listing is named and the review stands. An unread light row does not take away the heavy verdict's rights | ok (v18 the same) |

**The verdict of the self-review.**
- **Both repairs are implemented as the brief states them,** and nothing else changed:
  - the four units only;
  - `Loom.code_pass`, `Loom.end_episode` and the finish are byte-identical to v18's;
  - F's three units are node for node those of the paid test arm;
  - no state is set except where every model of the loop's call is refused.
- **No defect was found in the bytes.**

**One finding, in the paid step's instrument, not in the agent: bar 8 can fail a correct v19.**
- **What `run_lines.py` does.** It counts a "refused call sent again at once" whenever two refused (light, spare)
  pairs are adjacent in the trace (`b == a + 2`).
- **The sequence that trips it.** In case F9 the trace reads: refused pair (loop), `starved`, `forced_buy`
  (refused), refused pair (`note`, reading the store's refusal), refused pair (loop, on re-entry), `forced_buy`
  (ordered). The `note` pair and the loop pair are adjacent, so bar 8 reports "state recorded 1 times … (1 at once
  after another)" and fails.
- **Why v19 is still right.** The `fits` wrapper in the case shows that the loop's call was refused exactly once
  per entry.
- **What the brief covers and what it does not.** It allows the second refusal after a turned-back finish (section
  5) and names `note` and `dropped` as possible look-alikes. It did not foresee them directly before the loop's
  refusal.
- **What it takes to happen.** A starved episode whose finish the store turns back with a note. It did not occur in
  the 16 runs of the paid test.
- **What to do.** Before any paid step, the script's owner (Wesley) or the user should settle how bar 8 reads such
  a trace. For example, it could judge `again` only up to the first `starved` entry. The case's output prints bar
  8's reading.
- **The script was not changed here.**
- **Corrected since** (December 15, approved by the user): Wesley corrected bar 8 in his v19 review (`d6040d645`,
  R1, `notes/review-fork2-v19-wesley-2026-12-15/scripts/run_lines.py`). Under the corrected rule the six paid runs
  pass as before, and the case F9 sequence passes.

## The paid steps (brief, section 5)

**The instructions** (December 15, translated):
- "Run the paid smoke and the six-goal baskets first."
- On the key: "I will register an OpenRouter key for the paid judging; give me the commands." Then: "I have
  registered the key. Proceed."

**The key.** The user wrote it to `/home/anthony/.oro-openrouter-key` (mode 600, owner `anthony`). It is not
recorded here.

**The account: a stop, then the user's decision.**
- **What the headroom check read** ([`key_headroom.py`](../../notes/fork2-v19-wesley-2026-12-14/scripts/key_headroom.py),
  02:03 UTC, numbers only):
  - the key: $17.81 used of its $250.00 limit;
  - the account: $995.99 used of $1,163.00 of credit, **$167.01 left**;
  - exit 0 for the wave's $2.02 plus $3.
- **The credit total equals that of the account behind the team's hotkeys** ($1,163.00 in the
  [v18 ledger](../../notes/submissions/fork2-v18-emerald-hot2-2026-12-14/README.md), $981.80 used at 14:28 UTC on
  December 14). Section 5.1 of the brief and the v18 ledger rule out local paid runs on that account while race 54
  runs, so this session stopped and asked.
- **The user's decision** (translated): "Race 54's evaluation has already finished. Proceed with this key."

**The ledger.** D-F2-1 was at $25.5053 of $27.
- The wave's run limits come to $2.02. The user gave the word to run after being told this, and that the expected
  spend was about $0.90.
- **The wave spent $0.9000, which leaves the ledger at $26.4053 of $27.**

| Run | When (UTC) | What | Bytes | Cost | Result |
|---|---|---|---|---|---|
| run80-f2v19-subject-replica | 02:08-02:23 Dec 15 | Smoke on the bytes to freeze (`23d81f9c`, build `fd1b8e044`): the subject-shopper replica, 30 tasks (`replica_eval.py ... --limit-usd 0.60 --workers 1 --per-episode-calls 120 --store-variants subject_shopper`) | 789,004 | $0.4016 | **27/30**; 432 calls, all answered |
| run81-f2v19-basket4-subject | 02:08-02:18 Dec 15 | The same bytes: six four-goal baskets (`fork_eval.py --replica-basket 4 --replica-variants subject_shopper --limit-usd 0.22 --workers 1 --per-episode-calls 120`) | same | $0.1069 | **18/24 goals**, 2/6 complete; 105 calls, all answered |
| K6-v19-s0 … s3 | 02:08-02:17 Dec 15 | Six-goal baskets, seeds 0-3, with `run_cell_v18.sh` (limit $0.30 a run), in `/work/_tensor/oro/local-runs/anthony-2026-12-15/v19k6/` | same | $0.3915 | 16 episodes, 1 whole basket; 298 calls, all answered |

### The eight bars: all pass

([`run_lines.py`](../../notes/fork2-v19-wesley-2026-12-14/scripts/run_lines.py),
[out](analysis/v19-build/out/run_lines.out); exit 0, "every bar judged passes", runs 6 of 6.)

- **Bars 1 to 7:**
  - every run whole;
  - no 402 or 403, and no other non-200 status at all (835 calls);
  - no error, hang, costless episode or crash;
  - every run on `23d81f9c…`;
  - the dearest episode $0.0396, below $0.0489;
  - the most spent after a heavy call $0.0241, below $0.0377;
  - no episode of 300 seconds or more.
- **Bar 8, F on v19's own bytes:** the guard refused the loop's call in **4 episodes**, as the brief expected
  ("about 4"). All four are the same six-goal basket, one in each seed.

| Seed | Refusal at | Episode ended | Loop call refused | `starved` entries | Pass by code | Ending |
|---|---|---|---|---|---|---|
| 0 | 174.0 s | 174.0 s | once | 1 | no | ordered (incomplete) |
| 1 | 169.0 s | 169.0 s | once | 1 | no | declined |
| 2 | 150.0 s | 150.0 s | once | 1 | no | declined |
| 3 | 162.1 s | 162.2 s | once | 1 | no | ordered (incomplete) |

- **F does what section 2.2 says.** There is one refusal, the state is recorded once, and the episode ends at once
  through the finish. Each refusal came more than $0.004 under the line, so the pass by code did not run.
- **The bar-8 sequence that the self-review found** (a refused `note` pair directly before the loop's refusal, after
  a turned-back finish) did not occur.

### The smoke against v18's (run78, run79)

([smoke_compare.out](analysis/v19-build/out/smoke_compare.out))

| Measure | v19 (run80, run81) | v18 (run78, run79) |
|---|---|---|
| Correct of 30 | 27 | 28 |
| Basket goals of 24 | 18 | 19 |

- **Gained:** `t-6fd2a792df` (the cola with a held-back pack type).
- **Lost:** three goals, each traced ([`smoke_parting.py`](analysis/v19-build/smoke_parting.py),
  [out](analysis/v19-build/out/smoke_parting.out)).
- **The stop signatures are absent.** None of the three v19 episodes, and none of run80's and run81's 36, holds a
  `starved` entry or an unread heavy `check.judges` row. Those are the only two places where v19 can act unlike v18.

| Goal v18 passed | v19 | Where the traces first part | Cause |
|---|---|---|---|
| `t-3254025544` (replica cola) | `p-f7a3ce088ba4`, unjudged | event 1: the light model's `forbid` reply ("isn't found" against "is not found"); the request readings and the first search then differ | model variance at the first call |
| `t-e622afe641` (replica; held-back "neckline: boat neck") | `p-0ceb7b672714`, `request_not_met` | event 2: the request reading; the loop then opens other listings, and the question plan leads with "collar, sleeves" instead of "pattern, neckline" | model variance (v17's run76 lost it the same way) |
| `t-dea5de2a48` (basket 6, jam) | unjudged | event 4: the request reading of the four-goal request | model variance |

**The stop condition is traced.** Every loss is variance before either repair could act. Two runs of the same bytes
differ by about this much: v18's exit judge passed 27 to 29 of 30 over four seeds.

## Status

**Built (`fd1b8e044`); every paid bar passes; frozen (below).** The paid records were committed (`47511082d`)
before the freeze (step 12). v18 is the submitted version, for race 54. The submission of v19 is not part of this
build.

## Frozen

The bytes are frozen as `agent_v19.py` ([record](agent_v19.json); [out](analysis/v19-build/out/freeze.out),
exit 0):
- **Label:** "U20 (v19: v18 with two repairs from the v18 review: an unread reply of the heavy cart judge is not its
  answer; a loop call the spend guard refuses ends the loop at once)".
- **Build commit:** `999d005d7`, as the record gives it. That was HEAD at the freeze, a fork_3 commit of another
  session. The source bytes are unchanged since `fd1b8e044`, the build the paid steps measured.
- **Size:** 789,004 bytes.
- **SHA-256:** `23d81f9c26caa4abba3177b448acdafd4f2784c0a6c20f6b663b899f620e360c`. `agent_v19.py`, `agent.py`
  and `dist/agent.py` are equal.
- **Gate report:** `dist/gate-v19.json`, rewritten by the freeze run, which passed again (`ok: true`, every list
  empty).

**Not reviewed.** Who reviews v19 is the user's to say.

**Submission.** It is not part of this build. v18 stays the submitted version (race 54). A submission of v19 follows
fork rule 11 and "Submission wallet and hotkey: check, then recommend", on the decision of the brief's section 3,
row 3.
