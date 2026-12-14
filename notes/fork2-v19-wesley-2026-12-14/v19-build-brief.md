# fork_2 v19: the build brief

**Written.** December 14, 2026, 19:05 to 20:09 UTC, by Wesley's Claude session, on the user's instruction (translated:
"Make a concrete document for the v19 that is to be built. Anthony takes this build, so write it in great detail, so
that no mistake is made in the build"). **No paid call was made for it, and nothing under `forks/` was changed.**
The reference, the scripts and the checks are in commit `ea7dc095f`; this brief is in the commit after it.

**For.** Anthony and Anthony's builder session, which builds fork_2 v19. Also the user, and Kevin's builder session,
which built every fork_2 version up to v18.

**How to read it.**

- It is written for a builder who did not follow the v18 work. Section 10 explains the terms.
- Every statement is a claim for the builder to check (AGENTS.md, "Review assessment"). Each names the file, script
  or output that carries it.
- Paths start at the repository root, `/work/_tensor/oro/private/oro`, and commands are run from the root unless one
  says otherwise. The files of this brief are in [`notes/fork2-v19-wesley-2026-12-14/`](.), called "the brief's
  folder" below.
- Expected values are exact unless they are marked "about". **When something does not match, stop.** Do not change
  a step to make it pass. Section 6 lists the stops and what each one means.

## 1. In brief

1. **v19 is v18 with two repairs and nothing else.** Five functions change: four lines go and eleven come. No
   prompt, no constant, no model and no other function changes.

   | | Repair | Functions | Where it came from |
   |---|---|---|---|
   | **E** | A reply of the heavy cart judge that could not be read no longer counts as its answer | `CartCheck.check_cart` | finding F1 of [the v18 review](../review-fork2-v18-wesley-2026-12-14/review_KevinClaude.md) |
   | **F** | When the spend guard refuses the loop's call, the episode knows it: the loop ends at once and the pass by code runs | `Runtime.start_counts`, `Runtime.think`, `Loom.turns`, `Loom.code_pass` | finding F3; [its root cause](../review-fork2-v18-wesley-2026-12-14/f3-root-cause.md), sections 6 and 9 |

2. **There is one artifact, and its bytes are fixed in advance**: 789,029 bytes, SHA-256
   `43a738e744f85f00d3252508d95f4d320103fef1ffceff0605b6117e34f92110`. The build is a script that makes exactly
   those bytes from `forks/fork_2/agent_v18.py` or writes nothing. A copy is in the brief's folder as
   [`reference/agent_v19_reference.py`](reference/agent_v19_reference.py).
3. **v19 claims no gain in score.** Both repairs act on rare paths. E's path has never occurred in 5,979 recorded
   cart reviews. F's path occurred in 1 of v18's 656 exit-judge episodes; the paid test of F (92 paired baskets,
   $1.68) showed the handling repaired and no basket completed by it. Outside those two paths v19 does what v18
   does.
4. **What the builder does**, in order (section 4): assess this brief; check the starting state; copy and run the
   make script; add two offline checks; run the build gate, the two originality checks and the suite; commit; with
   the user's word, run a paid smoke and four basket runs and read eight bars; freeze; write the records.
5. **Three things only the user can give** (section 3): the assignment recorded in AGENTS.md, the word for paid
   runs together with credit (the evaluation account behind my session's key held **$3.50 at 19:32 UTC**), and
   the submission decision.
6. **What is not in v19** is listed with the reason in section 7. The prompt example of finding F6 is prepared in
   Appendix B and left out on purpose: it changes a measured prompt, and measuring it again costs about $9.

## 2. What changes, exactly

### 2.1 Repair E: an unread heavy reply is not "the call that answered"

**Where.** `CartCheck.check_cart`, one line.

```python
# v18
answered = [row for row in self.model_rows[rows_before:] if row.get('call') in ('check', 'check.judges') and 'status' not in row]
# v19
answered = [row for row in self.model_rows[rows_before:] if row.get('call') in ('check', 'check.judges') and 'status' not in row and (not row.get('unread'))]
```

**What the code around it does.** A review of the cart is a model call. v18 gave a review two rights when the
heavy model made it and it named a better listing: that listing, once it is alone in the cart, is kept without a
second review (`review_named`), and the same cart coming back is answered with the same review once
(`review_stands`). `check_cart` decides "the heavy model made it" from the last row of this check in `model_rows`
that answered.

**The fault.** `ask_models` marks a reply that is not the JSON asked for with `unread` on its row and goes on.
`check_cart` left out rows with a `status` (failed calls) and kept rows marked `unread`. So when the light
pre-check says "not right", the heavy judge is asked and its reply cannot be read, `judged_check` keeps the light
verdict, and v18 treats it as a heavy review.

**The root cause.** v18's rule was written as "the last call that answered", and "answered" was taken to mean "came
back without a status". **The assumption that does not hold**: a call that came back was used. A reply can come
back and be thrown away.

**The change in general terms.** The rule reads the reply that was used: a row counts only when its reply was read.

**How often.** Never in 5,979 recorded cart reviews of eleven arms: the rule as v18 has it and the rule as v19 has
it agree in every one
([`out/run_facts_all_arms.out`](../review-fork2-v18-wesley-2026-12-14/out/run_facts_all_arms.out), part 1: the first
and the third value of each triple). An unread heavy cart reply occurred twice in 1,738 heavy cart calls, and both
times a read reply followed.

### 2.2 Repair F: one state for "the loop's call no longer fits"

**Where.** Four functions: three lines changed and seven added.

```python
# Runtime.start_counts: one line added after `self.misses = 0`
self.starved = False

# Runtime.think: the loop over models counts the refusals of the guard ...
asked = call.models if models is None else models        # was: for model in call.models if models is None else models:
refused = 0
for model in asked:
    ...
    if not self.fits(model, messages, kind):
        refused += 1                                      # added
        continue
    ...
# ... and before the final `return None`:
if kind == 'loop' and refused == len(asked) and (not self.starved):
    self.starved = True
    self.trace.append({'kind': 'starved', 'cost': round(self.cost, 4), 'left': self.left()})
return None

# Loom.turns: on a miss
if self.no_credit or self.starved or self.calls >= self.limits.all_calls:      # `or self.starved` added
    break

# Loom.code_pass: the gate
if self.finished or self.broke or self.left() <= self.tail() + 2 or (self.cost + self.limits.light_room <= self.limits.spend_hard and (not self.starved)):
    return                                                # was: ... or self.cost + self.limits.light_room <= self.limits.spend_hard:
```

The comments above are for this brief only. **The submitted source carries no comment**; the make script writes
none.

**What the code around it does.** Before every model call the guard (`Runtime.fits`) estimates the call's cost and
refuses the call when the episode's spend plus the estimate passes the episode's line ($0.0489 for the light
model). The loop (`Loom.turns`) is the agent's main cycle: one model call a turn. The pass by code
(`Loom.code_pass`) was written for an episode whose model budget is spent with steps left: it reads the cart's
lines, opens the nearest unread listings for items that have no candidate, and runs the value search, all without
the loop's model. `end_episode` calls it before the finish.

**The fault** ([the analysis](../review-fork2-v18-wesley-2026-12-14/f3-root-cause.md), sections 1 and 2).

- The guard's refusal comes back to the loop as the same empty answer a provider failure gives. The loop treats it
  as one: it sends the same call again, and from the third miss on it sleeps ten seconds a pass until its outage
  timer at 150 seconds.
- The pass by code has a test of its own, "less than $0.004 of the line is left" (`light_room`). The loop's call
  is refused with far more left: $0.0068 at the median under the $0.0377 line and $0.0081 under $0.0489, because
  the estimate of that call is about six times its cost. Between the two neither runs.
- Measured on 6,056 recorded episodes: the loop's call was refused in 50. In the arms that hold the pass, it ran
  in 6 of 44 such episodes, exactly those with under $0.004 left.

**The root cause.** The episode has no state for "the loop's call no longer fits". Three changes of December 10
and 11 were never brought together: the guard entering `think` (`e3965bbb6`), the pass by code with a fixed
constant as its gate (`4639c1a3b`), and the estimate that made that constant wrong (`1aaac159a`).
**The assumptions that do not hold**: "an empty answer from `think` is a provider that may come back", and "the
loop stops with less than $0.004 left".

**The change in general terms.** The fact is recorded where it is known. The guard knows when it has refused every
model of the loop's call; that event sets one state. On that state the loop ends at once, because money does not
come back, and the routine written for a starved episode runs with the steps, seconds and money that are left.

**What v19 does differently at run time**, and only in an episode where the guard refuses the loop's call:

| | v18 | v19 |
|---|---|---|
| The refused call | sent again: 3 attempts at the median in the records, 10 at most | not sent again at once |
| Waiting | from the third miss on, 10 seconds a pass while the clock is under 150 seconds | none |
| The pass by code | runs only with under $0.004 left | runs |
| The trace | `spend_skip` entries only | one entry of kind `starved` |
| Every later model call | checked by the guard | checked by the guard, as before |

- **The state is never reset.** A later loop call that fits is still sent; the state stops the retry and the wait,
  not the call. When the store turns the finish back, the loop is entered once more and its call is refused once
  more. That is by design and the bars allow it (section 5).
- **The episode's line is untouched.** F adds no model call and changes no estimate.

**What F does not do.** It does not complete baskets. In the paid test the pass by code ran in 12 of 12 starved
episodes, opened 27 listings and put one in a cart; whole baskets were 30 against 30 over all 92 pairs
([the analysis](../review-fork2-v18-wesley-2026-12-14/f3-root-cause.md), section 9). What the unspent room could
buy beyond that is an open question (section 7).

### 2.3 The whole difference

[`out/diff_v18_v19.txt`](out/diff_v18_v19.txt) is the complete `diff -u` of v18 against the reference: six hunks,
four lines removed, eleven added. Nothing else may differ. In particular these stay as v18 has them:

- every prompt, `PLAN` included (the example `closuretype` of finding F6 stays; Appendix B);
- `RUN_CAPS`, `CAP_SHARE = 1.0`, `HEAVY_SHARE = 0.8`, `VALIDATOR_SHARE = 0.0067` and every limit in `_Limits`
  (`light_room` stays 0.004 and is still used by the gate for an episode that did not starve);
- the models and their settings.

AGENTS.md's run-cost statement for forks (the cap itself; $0.0489 an episode, with heavy calls held to $0.0377)
needs no change for v19.

## 3. Before the build: what only the user can give

| | What | Why it is needed | State on December 14, 20:09 UTC |
|---|---|---|---|
| 1 | **The assignment, recorded.** | AGENTS.md's roles table says that Kevin's session builds and updates every fork line since the handover. The user gave this build to Anthony in an instruction to my session. AGENTS.md is the builder's file to change, so the builder records the instruction there, dated, before building. | Not recorded. If Anthony's session has not been told by the user directly, confirm it with the user first. Kevin's session should know too, so that two sessions do not build the same line. |
| 2 | **The word for paid runs, and credit.** | Fork rule 8: a paid run happens only on the user's instruction. The paid steps of section 5 cost about $0.90. | No instruction given. The account behind my session's key held **$3.50** at 19:32 UTC, and by its balances it is the account v18's paid runs drew on. The check of section 5.1 asks for the cost and $3 more, so on that account it fails today. Whatever key Anthony's session is given, section 5.1 reads its own state. |
| 3 | **The submission decision.** | AGENTS.md gives it to the fork's author, who is Kevin since the handover. Whether it moves with this build is the user's to say. | Open. This brief ends at the frozen and recorded version. It does not submit. |

**v18 is entered for race 54.** v18 was submitted on `emerald`/`hot2` as `train` version 5 on December 14 at 14:28
UTC and is eligible (0.9667). The race was to start after 19:00 UTC; I have not read its state. What an upload of
v19 does to a version that is in a race I have not checked either. Whoever decides the submission checks both first.

## 4. The build, step by step

**Time.** The gate takes about ten minutes and runs twice; binding check 2 takes about ten. The suite runs its 46
checks one after another, once for each agent, and I did not time it: 38 of them on two files took four minutes on
eight workers, which is about a quarter of an hour an agent one after another, before the four I did not run. The
paid part takes about twenty minutes.

**Rules that hold in every step.**

- Work on `master` and commit there, as every session of this repository does. Stage files by name. Never
  `git add -A`: other sessions have files in the tree (`forks/fork_3/…` belongs to another session).
- Use `git -c safe.directory=$PWD …` if git refuses the repository.
- Run Python as `python3 -I -B`, as every command here does: it leaves no bytecode in the tree.
- Never print, copy or record a key. Paid commands read it from a file named by `KEY_FILE`.
- Do not open `/work/_tensor/oro/heldout-interface/` or `/work/_tensor/oro/quarantine-unpublished/`.
- Section 8 lists the files this build may create or change. Everything else stays as it is.

### Step 1. Assess this brief

AGENTS.md, "Review assessment": a brief is a set of claims, not an order. Read section 2 against the code of
`forks/fork_2/agent_v18.py` (the five functions) and against the two analyses it names. Write the assessment as
`assessment-anthony.md` in the brief's folder, as the builder of v18 did for its briefing, and commit it. **If you
disagree with a change, stop and say so before building**; the bytes of section 1 are then not the bytes to build.

Points worth your own look:

- `Runtime.think` has two callers: `ask_models`, always with one model in a list, and `Loom.turns` with kind
  `loop` and the call's own models (light, then spare). `asked` is never empty for the loop.
- The state is set only when the loop over models ends with every model refused by `fits`. The two early returns
  above `fits` (the call count, and too little time left) do not set it.
- `code_pass` keeps its three other exits: the episode is finished, the store broke, or too few steps are left.
- Reading the cart's lines in full can change what the finish decides. The paid test showed no harm in 12 starved
  episodes; that is a small number (section 9).

### Step 2. Check the starting state

```bash
cd /work/_tensor/oro/private/oro
git -c safe.directory=$PWD status --short -- forks/fork_2
git -c safe.directory=$PWD log --oneline -1 -- forks/fork_2/agent.py
sha256sum forks/fork_2/agent_v18.py forks/fork_2/agent.py forks/fork_2/dist/agent.py
ls forks/fork_2/agent_v19.py forks/fork_2/agent_v19.json forks/fork_2/analysis/v19-build 2>&1
sha256sum -c --quiet notes/fork2-v19-wesley-2026-12-14/out/tools_manifest.sha256 && echo "the tools are as the brief found them"
```

**Expected.**

- `git status` prints nothing for `forks/fork_2`.
- The last commit that touched `agent.py` is v18's build, `890e06a09`.
- The three files have the same SHA-256, v18's:
  `9ea1bde8769a937686a5c316140eea3629138006986c6cf15c098f341716b8d7` (788,651 bytes).
- `ls` reports that none of the three v19 paths exists.
- The last command prints only "the tools are as the brief found them".

**If one of the first four does not hold**, someone has started a change or a build of fork_2. Stop and ask the user
which session owns it.

**If the last command names a file as `FAILED`**, that file has changed since this brief was written.
[`out/tools_manifest.sha256`](out/tools_manifest.sha256) lists 80 files the steps rely on: v18 and its records, the
gate and what it reads, the suite's checks and runners, the originality tools, the paid runner and the replica, and
the files of this brief. Another session works on fork_3 and shares the gate. A changed tool can move an expected
value of this brief without any fault in the build: look at the file's history (`git log -3 -- FILE`), and settle
with the user or the file's owner what the value should now be **before** you go on. Do not go on and explain a
difference afterwards.

### Step 3. Record the assignment

Add the user's instruction to AGENTS.md, dated, in the section "Public-winner fork submissions", under "Roles":
who builds fork_2 v19, and who decides its submission if the user has said so (section 3, rows 1 and 3). Commit
that change by itself. The wording is yours and the user's; this brief does not supply it.

### Step 4. Make the source

```bash
mkdir -p forks/fork_2/analysis/v19-build/out
cp notes/fork2-v19-wesley-2026-12-14/build/make_v19.py forks/fork_2/analysis/v19-build/make_v19.py
sha256sum forks/fork_2/analysis/v19-build/make_v19.py
python3 -I -B forks/fork_2/analysis/v19-build/make_v19.py | tee forks/fork_2/analysis/v19-build/out/make_v19.out
```

**Expected.** The script's SHA-256 is `f6db870447899b0635444088bc8ff4fab775c3f72e2370dddd52b750854deb48` (7,161
bytes). It prints these four lines and exits 0:

```text
v18 read: 788651 bytes, 9ea1bde8769a9376… (equal)
edits made: 7; units that differ from v18: CartCheck.check_cart, Loom.code_pass, Loom.turns, Runtime.start_counts, Runtime.think
units added or removed: none; top-level statements that differ: none
written forks/fork_2/agent.py: 789029 bytes, SHA-256 43a738e744f85f00d3252508d95f4d320103fef1ffceff0605b6117e34f92110
```

**What the script does.** It reads `agent_v18.py` as text and checks its SHA-256. It makes seven replacements, each
inside the function named, where the old text must occur exactly once. It compiles the result and compares it with
v18 by syntax tree: exactly the five functions differ, none is added or removed, no top-level statement differs.
It checks the size and the SHA-256 of the result against the two values above. Only then does it write
`forks/fork_2/agent.py`. **If any check fails it raises an error and writes nothing.** It runs nothing of the agent.

**Then verify the bytes yourself:**

```bash
sha256sum forks/fork_2/agent.py
cmp forks/fork_2/agent.py notes/fork2-v19-wesley-2026-12-14/reference/agent_v19_reference.py && echo "equal to the reference"
diff -u forks/fork_2/agent_v18.py forks/fork_2/agent.py | tail -n +3 | cmp - <(tail -n +3 notes/fork2-v19-wesley-2026-12-14/out/diff_v18_v19.txt) && echo "the diff is the brief's"
```

**Expected.** `43a738e7…2110`, "equal to the reference", "the diff is the brief's". Read the diff once with your
own eyes: 15 changed lines.

### Step 5. Add the two offline checks

The fork's suite has no case that reaches either path. Both files below locate the suite's helper `finish.py`
beside themselves, as the fork's other checks do.

```bash
cp notes/fork2-v19-wesley-2026-12-14/checks/starved_loop.py notes/fork2-v19-wesley-2026-12-14/checks/review_unread.py forks/fork_2/checks/
sha256sum forks/fork_2/checks/starved_loop.py forks/fork_2/checks/review_unread.py
for c in starved_loop review_unread; do for a in forks/fork_2/agent_v18.py forks/fork_2/agent.py; do
  echo "== $c.py on $a"; python3 -I -B forks/fork_2/checks/$c.py $a; echo; done; done \
  | tee forks/fork_2/analysis/v19-build/out/new_checks.out
```

**Expected.**

| File | SHA-256 | On v18 | On v19 |
|---|---|---|---|
| `checks/starved_loop.py` (4,397 bytes) | `82726d9178b60833f8f61382f02a756ac1d8012f0661ed506cdea8597d961a88` | `passed 1 of 5` | `passed 5 of 5` |
| `checks/review_unread.py` (6,306 bytes) | `de3cbabd7e09fa0c7721d9110d3c50c0ba703f4f25b89eebe04e9b0d35acc705` | `passed 5 of 8` | `passed 8 of 8` |

Appendix A gives every line. The outputs repeat from run to run. The lines must equal
[`out/new_checks.out`](out/new_checks.out) of the brief but for the path in each `==` line:

```bash
diff <(grep -v '^== ' forks/fork_2/analysis/v19-build/out/new_checks.out) \
     <(grep -v '^== ' notes/fork2-v19-wesley-2026-12-14/out/new_checks.out) && echo "equal to the brief's"
```

**What they test.**

- **`starved_loop.py`** reaches the refusal through the loop itself, with $0.006 left under the line, on a basket
  of two items that holds one line while the other item's fitting listing was shown and never opened. It asserts:
  one refused attempt; no sleep; the pass by code runs; the pass opens the listing and the finish orders the whole
  basket; and a provider failure is still handled as an outage and does not set the state. No model is called.
- **`review_unread.py`** scripts the models' replies at the proxy client, so the agent's own `check_cart`,
  `judged_check`, `ask_models`, `think` and `account` run. Three cases: the heavy reply unread (no listing named,
  no review that stands, the named listing reviewed when it is alone in the cart); the heavy reply read (v18's
  rule itself, which must still hold); the heavy call failed.

### Step 6. The build gate

```bash
python3 -I -B forks/fork_1/build_fork.py --line fork_2 --all-public --json forks/fork_2/dist/gate-v19.json \
  > forks/fork_2/analysis/v19-build/out/gate.out
python3 -I -B - <<'EOF'
import json
r = json.load(open('forks/fork_2/dist/gate-v19.json'))
print({k: r[k] for k in ('artifact_bytes', 'artifact_sha256', 'size_ok', 'agent_main', 'security_faults', 'identity_findings',
                         'explanatory_text', 'team_identity', 'compared', 'similarity_worst_unpublished', 'similarity_ok', 'ok')})
print(len(r['identity_collisions_accepted']), r['similarity'][0])
EOF
```

The gate takes about ten minutes, because it compares the build with every archived public agent. It copies
`forks/fork_2/agent.py` to `forks/fork_2/dist/agent.py` with no transform and writes the report. The second command
prints the fields of the table below.

**Expected in `dist/gate-v19.json`** ([`out/gate_expected.out`](out/gate_expected.out): the gate's own functions,
run on the reference by [`scripts/gate_expected.py`](scripts/gate_expected.py)):

| Field | v19 | v18's record, for comparison |
|---|---|---|
| `artifact_bytes`, `artifact_sha256` | 789029, `43a738e7…2110` | 788651, `9ea1bde8…b8d7` |
| `size_ok`, `agent_main` | true, true | the same |
| `security_faults`, `identity_findings`, `explanatory_text`, `team_identity` | all `[]` | the same |
| `identity_collisions_accepted` | 56 entries, the words `free` and `single` only | the same |
| `compared` | 369 | 369 |
| Against `source.sasu_v8`: `structural_jaccard`, `prompt_jaccard`, `identical_functions` | 0.810671, 0.892027, 985 | 0.811428, 0.892027, 985 |
| `similarity_worst_unpublished` | about 0.0773 and 0.3605 | 0.077316 and 0.360532 |
| `similarity_ok`, `ok` | true, true | the same |

- `compared` and `similarity_worst_unpublished` depend on files of other lines (the public archive, fork_3's
  builds). A different last digit there is no fault. `ok` must be true.
- `sha256sum forks/fork_2/dist/agent.py` must give `43a738e7…2110` again.

### Step 7. The two originality checks

```bash
python3 -I -B forks/fork_3/analysis/v0-build/team_overlap_public.py forks/fork_2/dist/agent.py \
  | tee forks/fork_2/analysis/v19-build/out/team_overlap_public.out
python3 -I -B forks/fork_2/analysis/tools/source_similarity.py \
  winners/research/consistency-2026-12-09/sources/06b18422-cab0-7988-8000-c61201e76116/agent.py \
  v18=forks/fork_2/agent_v18.py v19=forks/fork_2/agent.py \
  | tee forks/fork_2/analysis/v19-build/out/source_similarity.out
```

**Binding check 2 (no unpublished team code).** The first command is the one v18's build log used. It takes about
ten minutes. Expected, with fork_3's files as they stood at 20:00 UTC
([`out/team_overlap_public.out`](out/team_overlap_public.out): the same script, run on the reference with the list
of team files it takes for fork_2):

```text
artifact forks/fork_2/dist/agent.py: 1140 normalised functions, 192 long prompt paragraphs; 982 and 173 of them occur in a public agent
forks/fork_3/agent_v0.py                      shared: functions   85, paragraphs   82 | not in any public agent: functions 0, paragraphs 0
forks/fork_3/dist/agent.py                    shared: functions   85, paragraphs   82 | not in any public agent: functions 0, paragraphs 0
binding check 2 with public inheritance set apart: PASS
```

- **The last line must be `PASS`, and every line for a team file must end with the two zeros.** v18's own output
  was the same but for the first line's path.
- fork_3 is being built by another session. A new file of its line adds a line here and can move the counts of
  shared items; it cannot move the zeros unless that line copied from fork_2.
- By another route ([`out/team_overlap_fork3.out`](out/team_overlap_fork3.out)): none of v19's five changed
  functions is in fork_3's `agent_v0.py` or in its `dist/agent.py` as it stood at 19:28 UTC.
- `forks/fork_1/analysis/tools/team_check.py --artifact forks/fork_2/dist/agent.py` counts the raw overlap and
  reports `"ok": false` for fork_2, as it did for v18, because it does not set the public inheritance apart. Run
  it if your practice records it; the line above is the binding reading.

**Originality against the source.** The second command reads only. Expected for `v19`
([`out/source_similarity.out`](out/source_similarity.out)):

```text
== v19 (789,029 bytes, 43a738e744f8)
   whole file:     structural Jaccard 0.8107, source in fork 0.9459, fork in source 0.8501, identical functions 958 of 1114, prompt Jaccard 0.892, long prompts shared verbatim 51 of 57
   reachable only: structural Jaccard 0.8341, source in fork 0.9621, fork in source 0.8625, identical functions 956 of 1112, prompt Jaccard 0.8909
   functions: 1133 in the fork (1131 reachable), 1043 in the source (1041 reachable); unchanged 973, renamed or literals only 3, changed logic 63, added 94, removed 4
   substantive and reachable (changed logic or added): 157; added or changed but never reached: 0 []
   unreachable functions: fork 2, source 2
```

- **157 substantive reachable changes, none unreached**: the same counts as v18, because the five functions
  already differed from the source.
- **v19 adds no claim of strengthening** (fork rule 4). Its repairs sit inside v18's changes. The execution trace
  of each is in step 5; for F there is also the paid test, and step 11 if it is run.

### Step 8. The suite

The suite is 46 checks, run by the builder's script for one agent at a time. Run it on v18 and on v19 into one
folder **outside the repository**, then compare.

```bash
S=/work/_tensor/oro/local-runs/YOUR-FOLDER/v19-suite        # yours; outside the repository
mkdir -p $S
bash forks/fork_2/analysis/v14-candidates/full_suite.sh v18 forks/fork_2/agent_v18.py $S
bash forks/fork_2/analysis/v14-candidates/full_suite.sh v19 forks/fork_2/agent.py $S
bash notes/fork2-v19-wesley-2026-12-14/scripts/suite_compare.sh v18 forks/fork_2/agent_v18.py v19 forks/fork_2/agent.py $S \
  | tee forks/fork_2/analysis/v19-build/out/suite_v18_v19.txt
```

**Expected.** The last line reads `checks: 46; identical 46; different 0; missing 0`.

- **Why all 46.** Neither repair acts unless the guard refuses the loop's call or a heavy reply is unread, and no
  check of the suite reaches either. I ran 42 of the 46 on v18 and on the reference: 42 identical
  ([`out/suite_42_v18_v19.txt`](out/suite_42_v18_v19.txt)).
- **The four I did not run**: `lead_allocation`, `race_shopper`, `review_v9_cases`, `review_v10_cases`. They need
  the practice pack or write files of their own, and they are the builder's. Identical output is expected for the
  same reason.
- **"Identical" is the measure, not "passed".** Several checks print `passed 3 of 4`, `passed 1 of 6` or an
  `AttributeError` for v18 too: they are cases of earlier designs that changed role. Do not repair them here.
- **The two new checks are not in `full_suite.sh`'s list.** Step 5 ran them. Adding them to the suite's runner is
  the builder's to decide; if you do, do it in a new script under `analysis/v19-build/`, not by editing
  `analysis/v14-candidates/`.

### Step 9. Commit the build

```bash
git -c safe.directory=$PWD add forks/fork_2/agent.py forks/fork_2/dist/agent.py forks/fork_2/dist/gate-v19.json \
  forks/fork_2/checks/starved_loop.py forks/fork_2/checks/review_unread.py forks/fork_2/analysis/v19-build
git -c safe.directory=$PWD status --short
git -c safe.directory=$PWD commit -m "fork_2 v19 build (43a738e7, 789,029 bytes): v18 with two repairs; offline gates pass"
git -c safe.directory=$PWD rev-parse HEAD
```

- Before the commit, `git status --short` must show staged lines for those paths only. Unstaged or untracked
  files of other sessions may be listed below them; leave them.
- **Write down the commit hash.** It is `BUILD` in step 11 and it is the commit the bytes are measured from.
- End the message with your session's own attribution line.

### Step 10. Start the build log

Create `forks/fork_2/build-log-agent-v19.md` in the form of
[`build-log-agent-v18.md`](../../forks/fork_2/build-log-agent-v18.md): the instruction as the user gave it, the
starting point, the build, the offline gates as a table, then the paid steps. The standing guidelines ask for the
root cause and the general change before the code change; sections 2.1 and 2.2 state both for each repair, and the
log can point here. State plainly that v19 claims no gain in score.

### Step 11. The paid steps (only on the user's instruction)

Section 5 has the commands, the bars and the costs. **Do not start it without the user's word for paid runs.** If
the user grants none, go on to step 12 and say so in the log: fork rule 8 requires no paid evaluation. The
execution trace of F is then step 5's check and the paid test of the same four functions on v18's base (section
9).

### Step 12. Freeze

Only when: steps 4 to 9 gave the expected values; step 11 was either run with every bar passing or not granted;
and the working source is committed.

```bash
git -c safe.directory=$PWD status --short -- forks/fork_2/agent.py        # must print nothing
python3 -I -B forks/fork_1/build_fork.py --line fork_2 --all-public --json forks/fork_2/dist/gate-v19.json --freeze \
  --label "U20 (v19: v18 with two repairs from the v18 review: an unread reply of the heavy cart judge is not its answer; a loop call the spend guard refuses ends the loop at once and the pass by code runs)" \
  > forks/fork_2/analysis/v19-build/out/freeze.out
tail -1 forks/fork_2/analysis/v19-build/out/freeze.out
sha256sum forks/fork_2/agent_v19.py forks/fork_2/agent.py forks/fork_2/dist/agent.py
```

**Expected.** The gate runs again (ten minutes) and passes, and the last line reads

```text
frozen as version 19: forks/fork_2/agent_v19.py (789029 bytes, 43a738e744f85f00d3252508d95f4d320103fef1ffceff0605b6117e34f92110)
```

- The three files have the SHA-256 `43a738e7…2110`.
- `forks/fork_2/agent_v19.json` exists, with `"version": 19` and `"same_bytes_as_artifact": true`.
- **The freeze refuses** when a gate fails, when the source is not committed, or when the bytes are already a
  version. Read its message; do not work around it.
- **Version files are never edited** (AGENTS.md, "Version directories for forks and X agents"). If `agent_v19.py`
  is wrong, it is not repaired: say so, and the next build is v20.

### Step 13. Records

1. **The build log**: the frozen section (label, build commit as `agent_v19.json` gives it, size, SHA-256, gate
   report), the paid steps with their costs and the bars, and "not reviewed".
2. **`forks/fork_2/README.md`**, section "Versions": one row for v19 in the table's ten columns, as v18's row.
   Status: "not submitted". Fork rule 2 asks that each decision and its evidence be in the README; the row can
   carry both, as v18's does.
3. **The paid ledger** the fork's logs keep (decision D-F2-1; v18's log leaves it at $25.5053 of $27): add what
   step 11 spent. The two smoke runs and four basket runs cost about $0.90, which fits the $1.49 left. If the
   user's instruction names another limit, record that.
4. **Commit**: `agent_v19.py`, `agent_v19.json`, `dist/gate-v19.json`, the log, the README, the run records under
   `forks/fork_2/eval/`, and the outputs under `analysis/v19-build/out/`.
5. **Tell the user** that v19 is frozen and not reviewed, with the SHA-256, and ask who reviews it.

**Not in this brief: the submission.** It follows fork rule 11 and "Submission wallet and hotkey: check, then
recommend" in AGENTS.md, on the decision of section 3, row 3. v18's
[ledger](../submissions/fork2-v18-emerald-hot2-2026-12-14/README.md) shows the steps as they were last done.

## 5. The paid steps

**What they are for.** Not for a score. v19 behaves as v18 outside two rare paths, so a matrix of the size of v18's
exit judge ($9.62) would measure the noise between two runs of the same agent.

| Run | What it shows | Episodes | Cost |
|---|---|---|---|
| The smoke: the 30 one-item tasks, and six baskets of four goals | The bytes to freeze run whole against the real provider. It is the fork's standing practice for every version | 36 | about $0.49 (v18's: $0.4872) |
| Baskets of six goals, seeds 0 to 3 | **F on v19's own bytes, at v19's line.** The paid test of F ran at the $0.0377 line, where the loop starved 107 to 172 seconds into the episode. At v19's line the replica starves later: 174 to 193 seconds in all six recorded cases, with less time left for the pass and the finish | 16 | about $0.40 (the v18 prototype's: $0.3819) |

- **How many starved episodes to expect**: the v18 prototype starved in 4 of its 16 six-goal baskets. So about 4,
  and possibly none. **None is not a failure**; say so in the log and do not chase it with more runs.

### 5.1 Before any paid run

```bash
export KEY_FILE=/path/to/the/key/file/of/your/session        # never print its content
python3 -I -B notes/fork2-v19-wesley-2026-12-14/scripts/key_headroom.py 0.90
```

- It prints what is left on the key and on the account and exits 0 when the cost and $3 more are left on both.
  The $3 is for requests in flight, which reserve credit. **If it exits 1, stop and tell the user.**
- **Set `KEY_FILE` yourself in every paid shell.** `run_cell_v18.sh` falls back to Kevin's session's key file when
  it is unset; do not rely on that.
- **No other paid run may be in flight on the same account.** Another session of the user was spending on it on
  December 14. Ask the user.

### 5.2 The smoke

```bash
BUILD=THE-COMMIT-OF-STEP-9          # the 40-character hash that step 9 printed
SHA=43a738e744f85f00d3252508d95f4d320103fef1ffceff0605b6117e34f92110
python3 -I -B forks/fork_2/replica_eval.py --out forks/fork_2/eval/run80-f2v19-subject-replica \
  --slots X0 --build $BUILD --path X0=forks/fork_2/agent.py --artifact X0=$SHA --key-file "$KEY_FILE" \
  --limit-usd 0.60 --workers 1 --per-episode-calls 120 --store-variants subject_shopper
python3 -I -B forks/fork_1/fork_eval.py --out forks/fork_2/eval/run81-f2v19-basket4-subject \
  --slots X0 --build $BUILD --path X0=forks/fork_2/agent.py --artifact X0=$SHA --key-file "$KEY_FILE" \
  --limit-usd 0.22 --workers 1 --per-episode-calls 120 --replica-basket 4 --replica-variants subject_shopper
```

- The flags are v18's (its build log). `run80` and `run81` are the next free numbers today; take the next free
  ones if others exist. The `--out` folder must not exist.
- The runner takes the artifact from git at `$BUILD` and checks its SHA-256, so a file changed after step 9 cannot
  be run by mistake.
- Each run takes ten to twenty minutes. The two can run side by side.

**Compare with v18's smoke** (run from `forks/fork_2`):

```bash
cd forks/fork_2
python3 -I -B analysis/v17-build/smoke_compare.py run78-f2v18-subject-replica run80-f2v19-subject-replica \
  run79-f2v18-basket4-subject run81-f2v19-basket4-subject | tee analysis/v19-build/out/smoke_compare.out
cd ../..
```

- v18's smoke: 28 of 30 correct; 19 of 24 basket goals, 3 baskets whole, none declined.
- **Two runs of the same bytes differ.** Over the four seeds of v18's exit judge on this condition it passed 27 to
  29 of 30, and between two seeds 0 to 3 tasks passed in one run and failed in the other (1.1 on average). Basket
  goals move by more.
- **Every task v18's smoke passed and v19's does not is traced**, as v18's log traced its one: read the two
  episodes' traces side by side and name where they part. If they part at a place none of the five changed
  functions can reach (a different reply of a model, a different question), it is variance. **If they part at a
  `starved` entry, at a pass by code or at a cart review, stop** (section 6).

### 5.3 The baskets of six goals

```bash
OUT=/work/_tensor/oro/local-runs/YOUR-FOLDER/v19k6          # yours; outside the repository
mkdir -p $OUT
for s in 0 1 2 3; do echo "$OUT $BUILD v19:forks/fork_2/agent.py:$SHA K6 $s 1.5"; done > $OUT/jobs.txt
xargs -P 4 -L 1 bash forks/fork_2/analysis/v18-build/run_cell_v18.sh < $OUT/jobs.txt
```

- This is the runner of v18's exit judge with the same limit a run ($1.50, a safety bound; a run costs about
  $0.10). It prints one line a run, `K6-v19-sN exit 0 …`. An exit status other than 0 means the run is not whole.
- Four runs of four baskets each. About ten minutes.

### 5.4 Read the bars

```bash
python3 -I -B notes/fork2-v19-wesley-2026-12-14/scripts/run_lines.py --artifact $SHA \
  forks/fork_2/eval/run80-f2v19-subject-replica forks/fork_2/eval/run81-f2v19-basket4-subject \
  $OUT/K6-v19-s0 $OUT/K6-v19-s1 $OUT/K6-v19-s2 $OUT/K6-v19-s3 \
  | tee forks/fork_2/analysis/v19-build/out/run_lines.out
```

It prints one line a run, every episode in which the guard refused the loop's call, and then the bars. It exits 0
only when every bar passes.

| Bar | Passes when | Why |
|---|---|---|
| 1 | every run has a summary and the runner refused no call for the run's limit | a cut run is not a measurement |
| 2 | every call was answered with status 200 | a 402 or 403 means the key or the account ran out: the wave is spoiled |
| 3 | no episode has an error, hung, cost nothing or holds a `crash` in its trace | a soft crash in `think` or `turns` would show here |
| 4 | every run ran the artifact `43a738e7…2110` | the bytes measured are the bytes to freeze |
| 5 | no episode cost more than $0.0489 | the episode's line (AGENTS.md, "Run cost and key refusals") |
| 6 | no call of the heavy model was paid with more than $0.0377 spent after it | the heavy line |
| 7 | no episode took 300 seconds or more | the task's time limit; F makes a starved episode do more before it ends |
| 8 | in every episode with a refused loop call: one `starved` entry, the refused call not sent again at once, and the pass by code after it (unless 4 steps or fewer were left) | F does what section 2.2 says, on these bytes |

- **Calibration on recorded runs** ([`out/run_lines_calibration.out`](out/run_lines_calibration.out)): on v18's
  two smoke runs with `--no-state` bars 1 to 7 pass; on the 16 runs of the paid test of F every bar passes, with
  12 starved episodes; on the v18 prototype's six-goal runs bar 8 fails, as it must for a build without the state.
- **A second reading, not a bar**: the paired report against the v18 prototype on the same baskets and seeds.

  ```bash
  python3 -I -B notes/review-fork2-v18-wesley-2026-12-14/scripts/starved_test_report.py capl v19 \
    /work/_tensor/oro/local-runs/wesley-2026-12-13/e14 $OUT | tee forks/fork_2/analysis/v19-build/out/k6_pairs.out
  ```

  The prototype (`capl`) is v18 before the builder's two points, and its six-goal runs met 59 goals of 96 with one
  whole basket. Sixteen pairs show only a large difference. A race counts whole baskets alone.

**After the runs**: add the costs to the ledger, and commit the two `forks/fork_2/eval/run8*` folders and the
outputs. The folders under `local-runs` stay where they are; name them in the log.

## 6. Stops

| Where | What you see | What it means | What to do |
|---|---|---|---|
| Step 1 | you disagree with a change of section 2 | the bytes of this brief are not the bytes to build | stop; write the disagreement into your assessment and tell the user |
| Step 2 | `agent.py` is not v18's bytes, or a v19 path exists | another session is working on fork_2 | stop; ask the user which session owns the build |
| Step 2 | the manifest names a file as `FAILED` | a tool or an input changed after this brief was written | stop; read the file's history; settle the expected value before going on |
| Step 4 | the make script raises `AssertionError` | v18's file, the script or the tree is not what this brief was written against | stop; do not edit the script; report the message |
| Step 4 | the bytes differ from the reference | the same | the same |
| Steps 4 to 9 | `PermissionError`, or git refuses to write | files of the tree belong to another user | stop; ask the user; do not change owners or modes yourself |
| Step 5 | a line differs from Appendix A | the check or the agent is not the brief's | stop; compare the SHA-256 of all three files |
| Step 6 | `"ok": false`, or any of the four lists is not empty | a gate fails | stop; the gate report names the finding |
| Step 7 | the last line is not `PASS` | a function or paragraph of another team line is in the build and in no public agent | stop; this blocks submission (fork rule 3, binding check 2) |
| Step 7 | "added or changed but never reached" is not 0 | code that never runs | stop; it fails binding check 3 |
| Step 8 | a check is `DIFFERENT` or `MISSING` | a repair reaches a case the suite holds, which this brief says it does not | stop; diff the two outputs and trace the difference to one of the five functions |
| Step 11 | `key_headroom.py` exits 1 | not enough credit | stop; tell the user the two figures it printed |
| Step 11 | a bar fails | see the bar | stop; do not freeze; report the lines `run_lines.py` printed under the bar |
| Step 11 | a lost smoke task parts from v18 at `starved`, the pass by code or a cart review | a repair changed an outcome | stop; this is a finding for the user before any freeze |
| Step 12 | the freeze refuses | its message says which condition | fix the condition, not the tool |

**In every stop**: leave the tree as it is, write down the command and its output, and report to the user. A build
that does not match is not adjusted until it does.

## 7. What is not in v19, and why

| Subject | Why it is not in v19 | Where it stands |
|---|---|---|
| **The plan prompt's example `closuretype`** (finding F6) | It is a change of a measured prompt. Its judge was not run, and the user's rule is to verify a change before it enters a design. Measuring the prompt again costs about $9, ten times the paid part of this build, for a change from which no effect on a race is expected | Prepared: Appendix B. It can ride with the next build that changes or measures the plan prompt, or be a build of its own on the user's word |
| **A whole-order budget read from one item's sentence** (F2) | The cause is in the test world: the basket replica joins one-item requests into a text that contradicts itself. The agent gets no rule for it | [f2-root-cause.md](../review-fork2-v18-wesley-2026-12-14/f2-root-cause.md), section 7: a repair of the composer |
| **Held-back needs on baskets are rarely heard** (F4) | The figure is made by the measuring cell, which refuses every list and every question about an item whose name holds "or". The source's own functions hear as little there. In races the fork hears as the field does | [f4-root-cause.md](../review-fork2-v18-wesley-2026-12-14/f4-root-cause.md), section 7: repairs of the test tooling; one candidate for the user (H1, below) and one small one (naming an item without the "or" of its name), neither built |
| **The worst case of a run is the cap itself** (F5) | No fault of the code. What is missing is a reading of what a live run costs, and that reading is free | [f5-root-cause.md](../review-fork2-v18-wesley-2026-12-14/f5-root-cause.md), section 6 |
| **Repairs of the test tooling** (from F2 and F4) | They change the instrument. During this build the instrument stays as it is, so that v19's runs can be read beside v18's | a work package of its own, after v19 |
| **The fork's loss after the hearing** | In race 53 v17 declined 17 of the 31 runs on tasks of several items in which it had heard every known point; the leaders declined 20% of theirs. No root-cause analysis exists yet | the next analysis; [f4-root-cause.md](../review-fork2-v18-wesley-2026-12-14/f4-root-cause.md), section 6 |
| **What the room left at a starved moment can buy** | Completion by code completes no basket (measured). Model calls smaller than the loop's are not built or measured. A tighter estimate of the loop's call touches the guarantee | [f3-root-cause.md](../review-fork2-v18-wesley-2026-12-14/f3-root-cause.md), section 7 |
| **`create year` said as "created year"** | Seen 3 times in 3,308 plan replies; the helper that joins two spellings allows one added letter. Not analysed | [f6-root-cause.md](../review-fork2-v18-wesley-2026-12-14/f6-root-cause.md), section 7 |

**Decisions that are the user's**, none of which this build waits for:

- one name a message when the shopper allows two messages (candidate H1): it gains where the shopper refuses
  lists and loses where it does not;
- the estimate of the loop's call, which touches the statement "an episode ends above its line by no more than
  its last call's estimate";
- a reserve under the run's cap, against re-runs and spend the agent does not see;
- change G of Appendix B.

**Race 54 can change the order of the next work, not this build.** The readout registered for v18
([race54-readout-preregistration.md](../review-fork2-v18-wesley-2026-12-14/race54-readout-preregistration.md), D2)
reads how often v18 still ends early on tasks of three items and more. At 17% or more the starved ending comes
first in the next build; at 10% or less F is the repair it is here.

## 8. Files this build creates or changes

| Path | How |
|---|---|
| `AGENTS.md` | the assignment only (step 3) |
| `notes/fork2-v19-wesley-2026-12-14/assessment-anthony.md` | new: the builder's assessment (step 1) |
| `forks/fork_2/analysis/v19-build/make_v19.py` | a copy from the brief's folder |
| `forks/fork_2/analysis/v19-build/out/` | outputs of the steps |
| `forks/fork_2/agent.py` | written by the make script |
| `forks/fork_2/dist/agent.py`, `forks/fork_2/dist/gate-v19.json` | written by the gate |
| `forks/fork_2/checks/starved_loop.py`, `forks/fork_2/checks/review_unread.py` | copies from the brief's folder |
| `forks/fork_2/eval/run80-…`, `forks/fork_2/eval/run81-…` | written by the paid smoke |
| `forks/fork_2/build-log-agent-v19.md` | new |
| `forks/fork_2/agent_v19.py`, `forks/fork_2/agent_v19.json` | written by the freeze |
| `forks/fork_2/README.md` | one row in "Versions" |

**Not to be changed by this build:**

- `forks/fork_2/agent_v0.py` to `agent_v18.py` and their records, and `forks/fork_2/control/`;
- `forks/fork_1/` (the gate and the runner live there) and `forks/fork_3/` (another session's line);
- the instrument: `tests/r20_replica_world.py`, `forks/fork_1/replica_basket.py`, `forks/fork_1/fork_eval.py`,
  `notes/submissions/r18-paid-eval-2026-12-08/paid_eval.py`, and the scripts under
  `notes/fork2-phase1-phase2-wesley-2026-12-13/scripts/`;
- the folders of other sessions under `notes/`, the X family (`xfamily/`, `release/`, `miners/`,
  `implementations/`), and `winners/`.

## 9. What I verified, and what I did not

**Verified** (every command is in the brief's folder or named beside its output):

| Claim | How | Output |
|---|---|---|
| The make script gives the reference's bytes, from the brief's folder and from the fork's layout, and writes nothing when v18's file is not v18 | run with `--out`, and in a scratch copy of the layout with a damaged v18 | this brief, step 4 |
| Exactly five functions differ from v18; no top-level statement differs | syntax trees, inside the make script | step 4's output |
| F's four functions are, node for node, those of the arm tested with paid runs, and that arm's base had v18's four | syntax trees | section 2.2; [the paid test](../review-fork2-v18-wesley-2026-12-14/f3-root-cause.md) |
| The two new checks: v18 fails 4 of 5 and 3 of 8, the reference passes all; outputs repeat | run three times, from both folders | [`out/new_checks.out`](out/new_checks.out) |
| The gate's values for the reference | the gate's own functions, read-only | [`out/gate_expected.out`](out/gate_expected.out) |
| No comment, docstring, forbidden call or identity-shaped string | my own static reading | [`out/static_checks.out`](out/static_checks.out) |
| None of the five changed functions is in fork_3 | by arguments and body | [`out/team_overlap_fork3.out`](out/team_overlap_fork3.out) |
| Binding check 2 passes for the reference | the builder's script, with the list of team files it takes for fork_2 | [`out/team_overlap_public.out`](out/team_overlap_public.out) |
| Originality counts against the source | the fork's own tool | [`out/source_similarity.out`](out/source_similarity.out) |
| 42 of the suite's 46 checks give the same output on v18 and the reference | 38 by `fork_checks.py`, 4 by [`scripts/suite_extra.sh`](scripts/suite_extra.sh) | [`out/suite_42_v18_v19.txt`](out/suite_42_v18_v19.txt) |
| E's rule agrees with v18's on every recorded cart review | the review's script | [`run_facts_all_arms.out`](../review-fork2-v18-wesley-2026-12-14/out/run_facts_all_arms.out), part 1 |
| The three paid command lines are accepted by the runner | run with a file that holds no key: each stops at the key check, before any call | this brief, section 5 |
| `run_lines.py` judges recorded runs as it should | v18's smoke, the paid test's 16 runs, the v18 prototype's six-goal runs | [`out/run_lines_calibration.out`](out/run_lines_calibration.out) |

**Not verified, and why.**

- **No paid run of v19's bytes exists.** F was tested on v18's base before change D (the arm
  `v17_j5k6_starved`, at the $0.0377 line). On v19's bytes it has run only offline.
- **F in a late starved moment** (after 174 seconds) is not in any record. Read in the code: the pass by code stops
  opening listings when the episode is rushed, the value search does not start after 200 seconds, and the loop of
  an episode that does not starve runs to 240 seconds anyway. Step 11's basket runs are there to show it.
- **Whether the pass by code can turn a passing order into a decline.** It reads the cart's lines in full before
  the finish, and what is read can change the finish. In the paid test the 74 pairs that did not starve stood at 26
  whole baskets against 25, and among the starved ones 3 of 12 against 2 of 14. Twelve episodes cannot show a
  harm of one basket in ten.
- **The four suite checks named in step 8.**
- **The gate and the two originality tools on a file inside `forks/fork_2`.** I ran their functions on the
  reference from outside, which is why steps 6 and 7 can give expected values. The builder's runs are the binding
  ones.
- **The exact command lines of v18's smoke are not recorded** beyond their flags. Section 5.2 assembles them from
  the build log and the runner's usage, and they pass the runner's argument checks.
- **The hotkey, the account behind it and the rules of an upload during a race.** They belong to the submission.

## 10. Terms

| Term | Meaning |
|---|---|
| **fork_2** | The team's fork of the public agent `sasu_v8`, in `forks/fork_2/`. Its versions are `agent_v0.py` to `agent_v18.py`; the working source is `agent.py` |
| **The source** | `sasu_v8`, kept unmodified under `winners/research/consistency-2026-12-09/sources/06b18422-…/agent.py` and never run |
| **Light, heavy, spare model** | `anthropic/claude-haiku-5.5`, `anthropic/claude-sonnet-5.5`, `openai/gpt-6-luna`. The loop's call asks the light model and then the spare one |
| **The line, the ceiling** | The most an episode may spend: $0.0489 for calls of the light model, $0.0377 for calls of the heavy model |
| **The guard** | `Runtime.fits`: before a call, spend plus the call's estimate must fit under the line; a refusal leaves a `spend_skip` entry in the trace |
| **The loop** | `Loom.turns`: the agent's main cycle, one model call a turn, which chooses the next store action |
| **Starved** | The guard has refused the loop's call for every model. In the trace: a `spend_skip` for the light model directly followed by one for the spare model |
| **The pass by code** | `Loom.code_pass`: reading and opening by code alone, before the finish, for an episode that can no longer pay its loop |
| **The finish** | `Ending.finish`: decides between an order and a decline. It never orders a short basket |
| **The trace** | The agent's own list of events for an episode; the runner saves it under `events/` |
| **The replica** | The local copy of the qualifying world: 30 real one-item tasks (`tests/r20_replica_world.py`) |
| **Basket, K6** | A task of several goals made by joining one-item tasks of the replica (`forks/fork_1/replica_basket.py`). K6 is the cell of six-goal baskets; its shopper refuses every list of names |
| **Seed** | The shopper's random seed of a run (`REPLICA_SHOPPER_SEED`) |
| **The smoke** | One run of the 30 one-item tasks and one of six four-goal baskets on the bytes to freeze |
| **The exit judge** | v18's 656-episode matrix against earlier arms. v19 does not repeat it (section 5) |
| **The gate** | `forks/fork_1/build_fork.py --line fork_2`: size, entry point, security, identity, explanatory text, similarity; with `--freeze` it writes the version file |
| **Freeze** | Writing `agent_vN.py` and `agent_vN.json`. A version file is never edited afterwards |
| **`BUILD`** | The commit a paid run takes the artifact from. The runner reads the file from git at that commit and checks its SHA-256 |
| **`capl`, `v18b`** | Evaluation arms of my earlier work: v18's prototype with the raised light line, and the same at $0.0377. Their runs are under `/work/_tensor/oro/local-runs/wesley-2026-12-13/` |
| **F1 to F6** | The findings of [the v18 review](../review-fork2-v18-wesley-2026-12-14/review_KevinClaude.md); each of F2 to F6 has a root-cause document beside it |

## Appendix A. Expected output of the two new checks

On `forks/fork_2/agent_v18.py`:

```text
BAD the refused loop call is not sent again | 18 refused attempts
BAD the loop does not sleep after a money refusal | 15 sleeps, 150 seconds
BAD the pass by code runs with $0.006 left under the line | ['short_cart_refused']
BAD the pass opens the unread fitting listing and the finish orders the whole basket | (False, ('declined', {}))
ok  a provider failure is still an outage: the loop waits, and the state is not set | 16 sleeps, 0 money refusals of the light model, state absent
passed 1 of 5
```

```text
ok  unread heavy reply: the case is reached (light verdict in use, heavy row marked unread) | …
BAD unread heavy reply: no listing is named for keeping and no review stands | (['p-c00002'], True)
BAD unread heavy reply: the same cart is not answered with a standing review | (1, 'This cart was reviewed and has not changed. A careful review')
BAD unread heavy reply: the listing the light verdict named is judged when it is alone in the cart | (True, True, ['claude-haiku-5.5', 'claude-sonnet-5.5'])
ok  read heavy reply: the listing is named and the review stands | …
ok  read heavy reply: the same cart is answered once with the standing review | (1, 'This cart was reviewed and has not changed. A careful review')
ok  read heavy reply: the named listing alone in the cart is kept without a second review | (True, True, ['claude-haiku-5.5', 'claude-sonnet-5.5'])
ok  failed heavy call: no listing is named for keeping and no review stands | ([], False, False, 4)
passed 5 of 8
```

On `forks/fork_2/agent.py` after step 4:

```text
ok  the refused loop call is not sent again | 1 refused attempts
ok  the loop does not sleep after a money refusal | 0 sleeps, 0 seconds
ok  the pass by code runs with $0.006 left under the line | ['starved', 'code_pass', 'near_open', 'filled_line']
ok  the pass opens the unread fitting listing and the finish orders the whole basket | (True, ('bought', {'p-q00001': 1, 'p-w00001': 1}))
ok  a provider failure is still an outage: the loop waits, and the state is not set | 16 sleeps, 0 money refusals of the light model, state False
passed 5 of 5
```

```text
ok  unread heavy reply: the case is reached (light verdict in use, heavy row marked unread) | …
ok  unread heavy reply: no listing is named for keeping and no review stands | ([], False)
ok  unread heavy reply: the same cart is not answered with a standing review | (0, '')
ok  unread heavy reply: the listing the light verdict named is judged when it is alone in the cart | (True, False, ['claude-haiku-5.5', 'claude-sonnet-5.5', 'claude-haiku-5.5'])
ok  read heavy reply: the listing is named and the review stands | …
ok  read heavy reply: the same cart is answered once with the standing review | (1, 'This cart was reviewed and has not changed. A careful review')
ok  read heavy reply: the named listing alone in the cart is kept without a second review | (True, True, ['claude-haiku-5.5', 'claude-sonnet-5.5'])
ok  failed heavy call: no listing is named for keeping and no review stands | ([], False, False, 4)
passed 8 of 8
```

The lines shortened here with "…" are whole in [`out/new_checks.out`](out/new_checks.out).

## Appendix C. The files of the brief's folder

| Path | What it is | The builder |
|---|---|---|
| `v19-build-brief.md` | this brief | reads it |
| [`build/make_v19.py`](build/make_v19.py) | the make script | copies it to `forks/fork_2/analysis/v19-build/` (step 4) |
| [`checks/starved_loop.py`](checks/starved_loop.py), [`checks/review_unread.py`](checks/review_unread.py) | the two offline checks | copies them to `forks/fork_2/checks/` (step 5) |
| [`reference/agent_v19_reference.py`](reference/agent_v19_reference.py) | the bytes v19 must have | compares with it (step 4); never copies it into `forks/` |
| [`scripts/suite_compare.sh`](scripts/suite_compare.sh) | compares the suite's outputs for two agents | runs it (step 8) |
| [`scripts/key_headroom.py`](scripts/key_headroom.py) | what the key and the account can still spend | runs it (section 5.1) |
| [`scripts/run_lines.py`](scripts/run_lines.py) | the eight bars, read from run folders | runs it (section 5.4) |
| [`scripts/gate_expected.py`](scripts/gate_expected.py), [`scripts/suite_extra.sh`](scripts/suite_extra.sh) | how I took the gate's values and four suite checks on the reference from outside `forks/` | need not run them |
| [`out/`](out/) | every output this brief cites, and `tools_manifest.sha256` | compares with them; checks the manifest (step 2) |
| [`appendix-g/`](appendix-g/) | change G: its build script, its file and the runner of its judge | leaves it alone (Appendix B) |

The make script is the only way the source is made. **Do not copy the reference over `forks/fork_2/agent.py`**: the
script's checks are part of the build's record.

## Appendix B. Change G: prepared, not part of v19

**What it is.** `PLAN` illustrates "a key with two words run together" with `closuretype`, twice. That is a key the
store's catalogues carry (finding F6; [its root cause](../review-fork2-v18-wesley-2026-12-14/f6-root-cause.md)). G
replaces it in both places with `hingetype`, which is a key or a word of keys in none of the catalogues read. The
other example, `lenght`, stays.

```text
"closure type" for closuretype;                        becomes   "hinge type" for hingetype;
{"closuretype": "closure type", "lenght": "length"}    becomes   {"hingetype": "hinge type", "lenght": "length"}
```

**Why it is not in v19.**

- **It is not verified.** With the example the planner puts the catalogue's own `closuretype` key right in 87% of
  its listings, and like keys the prompt does not name in 17%. So the example works as an instruction. What an
  invented example does to the rule is not measured, and the user's rule is to verify before applying.
- **It changes a prompt that every episode uses.** v19's small paid part rests on v19 behaving as v18 outside two
  rare paths. With G that no longer holds, and the plan prompt is measured again.
- **No effect on a race is expected either way** (the analysis, section 6).

**What is ready.**

| File | What |
|---|---|
| [`appendix-g/build_g.py`](appendix-g/build_g.py) | `python3 -I -B build_g.py IN OUT`: makes the two replacements in `PLAN` and checks by syntax tree that nothing else differs |
| [`appendix-g/agent_v19_with_g.py`](appendix-g/agent_v19_with_g.py) | the v19 reference with G: 789,021 bytes, SHA-256 `d2c96884d97216cb877a079770a5c23388eeca7a370c7f6036b805021fedb436` |
| [`out/prompt_examples_with_g.out`](out/prompt_examples_with_g.out) | every quoted fragment and example token of its 22 prompts, looked up in the catalogues on hand: no match beyond one-word everyday names (v18 has two, both this example) |
| [`out/gate_expected.out`](out/gate_expected.out) | the gate's values: as v19's |
| [`appendix-g/run_typo_cell_keyfile.sh`](appendix-g/run_typo_cell_keyfile.sh) | the runner of the judge below, with the key file named by `KEY_FILE` |

**Its judge, if the user orders it** (to be registered before any run; about $9.20):

| Part | Runs | Reads | Cost |
|---|---|---|---|
| The misspelt-key condition, with and without G | 7 tasks, cell A at seeds 0 to 9 and cell B at seeds 0 to 3: 98 episodes an arm, two arms (the v19 reference and the file with G) | needs asked by the proper name and needs heard, of 112, paired on cell, seed, task and need (`typo_report.py`, `typo_plans.py` of the phase 2 folder). The arm `v17_k6`, v17 with the planner rule as v18 has it, stood at 67 and 71 | about $2.70 |
| The one-item cells with G | cells A, B, C, D at seeds 0 to 3: 480 episodes, against v18's recorded exit-judge runs | passes (v18: 370 of 480) and held-back needs heard (v18: 68 of 128) | about $6.50 |

- **Bars to register**: with G not below without G at z ≤ −2 on needs heard or on needs asked by the proper name;
  no properly spelt key respelt; one-item passes within 18 of v18's 370 and no cell below v18 at z ≤ −2.
- **A reading it also gives**: how often the catalogue's `closuretype` is put right once the prompt no longer names
  it. By the other keys of its kind, expect far less than 87%.
- **Baskets are left out on purpose**: what is heard on the basket cells is the cell's doing (finding F4).
- **As a build** it is v19's five functions and `PLAN`: a version of its own after v19, or v19 itself if the user
  decides so before step 4. In the second case every hash of this brief changes, and this brief is revised first.
