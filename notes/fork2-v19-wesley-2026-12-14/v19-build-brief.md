# fork_2 v19: the build brief

**Written.** December 14, 2026, 19:05 to 20:09 UTC, by Wesley's Claude session, on the user's instruction (translated:
"Make a concrete document for the v19 that is to be built. Anthony takes this build, so write it in great detail, so
that no mistake is made in the build"). **No paid call was made for it, and nothing under `forks/` was changed.**

**Revised 20:45 to 21:09 UTC**, after a cold read by a session that had none of my context (section 9). **The
revision changes what v19 is**: repair F no longer touches the pass by code, so v19's bytes and every hash of the
first version changed. The first version (commit `730b48347`) is not to be built.

**For.** Anthony and Anthony's builder session, which builds fork_2 v19. Also the user, and Kevin's builder session,
which built every fork_2 version up to v18.

**How to read it.**

- It is written for a builder who did not follow the v18 work. Section 10 explains the terms.
- Every statement is a claim for the builder to check (AGENTS.md, "Review assessment"). Each names the file, script
  or output that carries it.
- Paths start at the repository root, `/work/_tensor/oro/private/oro`, and commands are run from the root unless one
  says otherwise. The files of this brief are in [`notes/fork2-v19-wesley-2026-12-14/`](.), called "the brief's
  folder" below.
- **Every command block stands by itself.** A block sets the variables it uses, so it can be pasted into a new
  shell. Where a block has a value to fill in, the line says so.
- Expected values are exact unless they are marked "about". **When something does not match, stop.** Do not change
  a step to make it pass. Section 6 lists the stops and what each one means.

## 1. In brief

1. **v19 is v18 with two repairs and nothing else.** Four functions change: three lines go and ten come. No
   prompt, no constant, no model and no other function changes.

   | | Repair | Functions | Where it came from |
   |---|---|---|---|
   | **E** | A reply of the heavy cart judge that could not be read no longer counts as its answer | `CartCheck.check_cart` | finding F1 of [the v18 review](../review-fork2-v18-wesley-2026-12-14/review_KevinClaude.md) |
   | **F** | When the spend guard refuses the loop's call, the episode knows it and the loop ends at once: no second attempt, no waiting | `Runtime.start_counts`, `Runtime.think`, `Loom.turns` | finding F3; [its root cause](../review-fork2-v18-wesley-2026-12-14/f3-root-cause.md), section 6, points 1 and 2, and its verdict in section 9 |

2. **There is one artifact, and its bytes are fixed in advance**: 789,004 bytes, SHA-256
   `23d81f9c26caa4abba3177b448acdafd4f2784c0a6c20f6b663b899f620e360c`. The build is a script that makes exactly
   those bytes from `forks/fork_2/agent_v18.py` or writes nothing. A copy is in the brief's folder as
   [`reference/agent_v19_reference.py`](reference/agent_v19_reference.py).
3. **v19 claims no gain in score.** Both repairs act on rare paths. E's path has never occurred in 5,979 recorded
   cart reviews. F's path occurred in 1 of v18's 656 exit-judge episodes, and what F changes there is that the
   episode stops retrying and waiting; it ends as v18's would. Outside those two paths v19 does what v18 does.
4. **What the builder does**, in order (section 4): assess this brief; check the starting state; copy and run the
   make script; add two offline checks; run the build gate, the two originality checks and the suite; commit; with
   the user's word, run a paid smoke and four basket runs and read eight bars; freeze; write the records.
5. **Three things only the user can give** (section 3): the assignment recorded in AGENTS.md, the word for paid
   runs together with credit (the evaluation account behind my session's key held **$3.50 at 19:32 UTC**), and
   the submission decision.
6. **What is not in v19** is listed with the reason in section 7. Two things were prepared and left out on
   purpose: running the pass by code on the new state (measured: it completes no basket, pays model calls and has
   no clock of its own), and the prompt example of finding F6 (it changes a measured prompt; Appendix B).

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

**One route E does not close** (found by the cold read). A heavy reply that is an empty JSON object, `{}`, is read,
so its row is not marked; `judged_check` then drops it because it is empty and keeps the light verdict, and
`check_cart` still counts the heavy row. No heavy reply of any kind is an empty object in the 636 recorded runs.
Closing it means that `judged_check` says whose verdict it returns, which is a change of two functions; it is
listed in section 7 and is not part of v19.

### 2.2 Repair F: one state for "the loop's call no longer fits"

**Where.** Three functions: two lines changed and seven added.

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
```

The comments above are for this brief only. **The submitted source carries no comment**; the make script writes
none.

**What the code around it does.** Before every model call the guard (`Runtime.fits`) estimates the call's cost and
refuses the call when the episode's spend plus the estimate passes the episode's line ($0.0489 for the light
model). The loop (`Loom.turns`) is the agent's main cycle: one model call a turn. When the loop ends,
`end_episode` runs the pass by code (`Loom.code_pass`) if less than $0.004 is left under the line, and then the
finish, which orders or declines.

**The fault** ([the analysis](../review-fork2-v18-wesley-2026-12-14/f3-root-cause.md), sections 1 and 2). The
guard's refusal comes back to the loop as the same empty answer a provider failure gives. The loop treats it as
one: it sends the same call again, and from the third miss on it sleeps ten seconds a pass until its outage timer
at 150 seconds. Nothing changes in that time: the call is refused each time, because money does not come back.

- Measured on 6,056 recorded episodes: the loop's call was refused in 50, on 10 one-item tasks and 40 baskets.
- Refused attempts in such an episode: 11 at the median on one-item tasks, 3 on baskets.
- Refused before 150 seconds: all 10 one-item episodes, which then waited 80 seconds at the median, and 17 of the
  40 baskets, which waited 30.

**The root cause.** The episode has no state for "the loop's call no longer fits". The guard entered `think` on
December 10 (`e3965bbb6`); the loop, which is the source's, stayed as it was and reads every empty answer as an
outage. **The assumption that does not hold**: "an empty answer from `think` is a provider that may come back".

**The change in general terms.** The fact is recorded where it is known. The guard knows when it has refused every
model of the loop's call; that event sets one state. On that state the loop ends at once.

**What v19 does differently at run time**, and only in an episode where the guard refuses the loop's call:

| | v18 | v19 |
|---|---|---|
| The refused call | sent again: 3 attempts at the median on baskets (10 at most), 11 on one-item tasks (13 at most) | not sent again at once |
| Waiting | from the third miss on, 10 seconds a pass while the clock is under 150 seconds | none |
| What follows the loop | `end_episode`: the pass by code if less than $0.004 is left, then the finish | the same, without the wait |
| The trace | `spend_skip` entries only | one entry of kind `starved` as well |

- **The state is never reset.** A later loop call that fits is still sent; the state stops the retry and the wait,
  not the call. When the store turns the finish back, the loop is entered once more and its call is refused once
  more. That is by design and the bars allow it (section 5).
- **The episode's line is untouched.** F adds no model call and changes no estimate.
- **The finish gets the same episode earlier.** Between the refusal and 150 seconds v18 makes no store call and
  no model call, so what the finish decides on is the same. The clock limits below 150 seconds (`brief_by`,
  `half_time`) are read by the request reading and by a status text of the loop, not by the finish.

**What F does not do: it does not run the pass by code on the new state.** The first version of this brief did,
and the test arm of December 14 did. It is left out for three reasons, each measured or read in the code:

- **It completes no basket.** In the paid test (92 paired baskets, $1.68) the pass ran in 12 of 12 starved
  episodes, opened 27 listings and put one in a cart; whole baskets were 30 against 30 over all pairs
  ([the analysis](../review-fork2-v18-wesley-2026-12-14/f3-root-cause.md), section 9, whose verdict names the
  state and the loop's exit as the repair to make).
- **It pays model calls.** The pass ranks listings with the light model's `rows` call: 6 such calls, $0.0054, in 5
  of those 12 episodes. Each is checked by the guard, so the line holds, but a starved episode spends more.
- **It has no clock of its own.** It stops opening listings only when the episode is "rushed", about 278 seconds
  in. On the replica a store call takes 0.15 seconds on average and the pass took 0 to 11 seconds. A race's store
  is slower by a factor that no public record gives. At v18's line the replica starves 174 to 193 seconds in, so a
  pass there would begin late.

What the room left at a starved moment could buy is an open subject (section 7).

### 2.3 The whole difference

[`out/diff_v18_v19.txt`](out/diff_v18_v19.txt) is the complete `diff -u` of v18 against the reference: five hunks,
three lines removed, ten added. Nothing else may differ. In particular these stay as v18 has them:

- every prompt, `PLAN` included (the example `closuretype` of finding F6 stays; Appendix B);
- `Loom.code_pass` and its gate, `light_room` (0.004);
- `RUN_CAPS`, `CAP_SHARE = 1.0`, `HEAVY_SHARE = 0.8`, `VALIDATOR_SHARE = 0.0067` and every limit in `_Limits`;
- the models and their settings.

AGENTS.md's run-cost statement for forks (the cap itself; $0.0489 an episode, with heavy calls held to $0.0377)
needs no change for v19.

## 3. Before the build: what only the user can give

| | What | Why it is needed | State on December 14, 21:09 UTC |
|---|---|---|---|
| 1 | **The assignment, recorded.** | AGENTS.md's roles table says that Kevin's session builds and updates every fork line since the handover. The user gave this build to Anthony in an instruction to my session. AGENTS.md is the builder's file to change, so the builder records the instruction there, dated, before building. | Not recorded. If Anthony's session has not been told by the user directly, confirm it with the user first. Kevin's session should know too, so that two sessions do not build the same line. |
| 2 | **The word for paid runs, and credit.** | Fork rule 8: a paid run happens only on the user's instruction. The paid steps of section 5 cost about $0.90 and can spend $2.02 at most. | No instruction given. The account behind my session's key held **$3.50** at 19:32 UTC, and by its balances it is the account v18's paid runs drew on. The check of section 5.1 asks for $5.02 there, so on that account it fails today. |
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
- Run Python as `python3 -I -B`, as every command here does. Three of the suite's own checks start Python
  without `-B` and leave `__pycache__` folders, which git ignores; that is the suite's and stays.
- Never print, copy or record a key. Paid commands read it from a file named by `KEY_FILE`.
- Do not open `/work/_tensor/oro/heldout-interface/` or `/work/_tensor/oro/quarantine-unpublished/`.
- Section 8 lists the files this build may create or change. Everything else stays as it is.

### Step 1. Assess this brief

AGENTS.md, "Review assessment": a brief is a set of claims, not an order. Read section 2 against the code of
`forks/fork_2/agent_v18.py` (the four functions) and against the two analyses it names. Write the assessment as
`assessment-anthony.md` in the brief's folder, as the builder of v18 did for its briefing, and commit it. **If you
disagree with a change, stop and say so before building**; the bytes of section 1 are then not the bytes to build.

Points worth your own look:

- `Runtime.think` has two callers: `ask_models`, always with one model in a list, and `Loom.turns` with kind
  `loop` and the call's own models (light, then spare). `asked` is never empty for the loop.
- The state is set only when the loop over models ends with every model refused by `fits`. The two early returns
  above `fits` (the call count, and too little time left) do not set it.
- After the state is set, any miss ends the loop, a provider failure included. A provider failure before it is
  handled as before.
- `end_episode` and everything it calls are untouched. The finish is v18's.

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
[`out/tools_manifest.sha256`](out/tools_manifest.sha256) lists the files the steps rely on: v18 and its records, the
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
cd /work/_tensor/oro/private/oro
mkdir -p forks/fork_2/analysis/v19-build/out
cp notes/fork2-v19-wesley-2026-12-14/build/make_v19.py forks/fork_2/analysis/v19-build/make_v19.py
sha256sum forks/fork_2/analysis/v19-build/make_v19.py
python3 -I -B forks/fork_2/analysis/v19-build/make_v19.py > forks/fork_2/analysis/v19-build/out/make_v19.out
echo "exit status $?"
cat forks/fork_2/analysis/v19-build/out/make_v19.out
```

**Expected.** The script's SHA-256 is `5d1ebf7d785cf77788616e66cb0d8c4ea46829ea437aa672e84a35f85e4289be` (6,892
bytes). The exit status is 0 and the script prints these four lines:

```text
v18 read: 788651 bytes, 9ea1bde8769a9376… (equal)
edits made: 6; units that differ from v18: CartCheck.check_cart, Loom.turns, Runtime.start_counts, Runtime.think
units added or removed: none; top-level statements that differ: none
written forks/fork_2/agent.py: 789004 bytes, SHA-256 23d81f9c26caa4abba3177b448acdafd4f2784c0a6c20f6b663b899f620e360c
```

**What the script does.** It reads `agent_v18.py` as text and checks its SHA-256. It makes six replacements, each
inside the function named, where the old text must occur exactly once. It compiles the result and compares it with
v18 by syntax tree: exactly the four functions differ, none is added or removed, no top-level statement differs.
It checks the size and the SHA-256 of the result against the two values above. Only then does it write
`forks/fork_2/agent.py`. **If any check fails it raises an error and writes nothing.** It runs nothing of the agent.

**Then verify the bytes yourself:**

```bash
cd /work/_tensor/oro/private/oro
sha256sum forks/fork_2/agent.py
cmp forks/fork_2/agent.py notes/fork2-v19-wesley-2026-12-14/reference/agent_v19_reference.py && echo "equal to the reference"
diff -u forks/fork_2/agent_v18.py forks/fork_2/agent.py | tail -n +3 | cmp - <(tail -n +3 notes/fork2-v19-wesley-2026-12-14/out/diff_v18_v19.txt) && echo "the diff is the brief's"
```

**Expected.** `23d81f9c…360c`, "equal to the reference", "the diff is the brief's". Read the diff once with your
own eyes: 13 changed lines.

### Step 5. Add the two offline checks

The fork's suite has no case that reaches either path. Both files below locate the suite's helper `finish.py`
beside themselves, as the fork's other checks do.

```bash
cd /work/_tensor/oro/private/oro
cp notes/fork2-v19-wesley-2026-12-14/checks/starved_loop.py notes/fork2-v19-wesley-2026-12-14/checks/review_unread.py forks/fork_2/checks/
sha256sum forks/fork_2/checks/starved_loop.py forks/fork_2/checks/review_unread.py
for c in starved_loop review_unread; do for a in forks/fork_2/agent_v18.py forks/fork_2/agent.py; do
  echo "== $c.py on $a"; python3 -I -B forks/fork_2/checks/$c.py $a; echo; done; done \
  > forks/fork_2/analysis/v19-build/out/new_checks.out
cat forks/fork_2/analysis/v19-build/out/new_checks.out
diff <(grep -v '^== ' forks/fork_2/analysis/v19-build/out/new_checks.out) \
     <(grep -v '^== ' notes/fork2-v19-wesley-2026-12-14/out/new_checks.out) && echo "equal to the brief's"
```

**Expected.**

| File | SHA-256 | On v18 | On v19 |
|---|---|---|---|
| `checks/starved_loop.py` (5,362 bytes) | `0e93c54acdfaf3bda3e1014f2512bdaf9e48dfeaa0c4c94cc5a9ad6eaa532df1` | `passed 2 of 6` | `passed 6 of 6` |
| `checks/review_unread.py` (6,679 bytes) | `31bb76762c9b293d51441aefe670788b4e62997d7a7e8c6b58c8f569507f2e05` | `passed 5 of 8` | `passed 8 of 8` |

- The last line printed is "equal to the brief's": every line but the four `==` lines equals
  [`out/new_checks.out`](out/new_checks.out). Appendix A gives the lines.
- The outputs hold no clock value and repeat from run to run.

**What they test.**

- **`starved_loop.py`** reaches the refusal through the loop itself, on a basket of two items that holds one line
  while the other item's fitting listing was shown and never opened. With $0.006 left under the line it asserts:
  one refused attempt; no sleep; one `starved` entry; the finish ends the episode and the pass by code does not
  run. Two rules that must stay: with $0.002 left the pass by code runs on its own rule and the whole basket is
  ordered; a provider failure is still handled as an outage and does not set the state. No model is called.
- **`review_unread.py`** scripts the models' replies at the proxy client, so the agent's own `check_cart`,
  `judged_check`, `ask_models`, `think` and `account` run. Three cases: the heavy reply unread (no listing named,
  no review that stands, the named listing reviewed when it is alone in the cart); the heavy reply read (v18's
  rule itself, which must still hold); the heavy call failed.

### Step 6. The build gate

```bash
cd /work/_tensor/oro/private/oro
python3 -I -B forks/fork_1/build_fork.py --line fork_2 --all-public --json forks/fork_2/dist/gate-v19.json \
  > forks/fork_2/analysis/v19-build/out/gate.out
echo "exit status $?"
python3 -I -B - <<'EOF'
import json
r = json.load(open('forks/fork_2/dist/gate-v19.json'))
print({k: r[k] for k in ('artifact_bytes', 'artifact_sha256', 'size_ok', 'agent_main', 'security_faults', 'identity_findings',
                         'explanatory_text', 'team_identity', 'compared', 'similarity_worst_unpublished', 'similarity_ok', 'ok')})
print(len(r['identity_collisions_accepted']), r['similarity'][0])
EOF
sha256sum forks/fork_2/dist/agent.py
```

The gate takes about ten minutes, because it compares the build with every archived public agent. It copies
`forks/fork_2/agent.py` to `forks/fork_2/dist/agent.py` with no transform and writes the report. The second command
prints the fields of the table below.

**Expected in `dist/gate-v19.json`** ([`out/gate_expected.out`](out/gate_expected.out): the gate's own functions,
run on the reference by [`scripts/gate_expected.py`](scripts/gate_expected.py)):

| Field | v19 | v18's record, for comparison |
|---|---|---|
| `artifact_bytes`, `artifact_sha256` | 789004, `23d81f9c…360c` | 788651, `9ea1bde8…b8d7` |
| `size_ok`, `agent_main` | true, true | the same |
| `security_faults`, `identity_findings`, `explanatory_text`, `team_identity` | all `[]` | the same |
| `identity_collisions_accepted` | 56 entries, the words `free` and `single` only | the same |
| `compared` | 369 | 369 |
| Against `source.sasu_v8`: `structural_jaccard`, `prompt_jaccard`, `identical_functions` | 0.810706, 0.892027, 985 | 0.811428, 0.892027, 985 |
| `similarity_worst_unpublished` | about 0.0773 and 0.3605 | 0.077316 and 0.360532 |
| `similarity_ok`, `ok` | true, true | the same |

- `compared` and `similarity_worst_unpublished` depend on files of other lines (the public archive, fork_3's
  builds). A different last digit there is no fault. `ok` must be true.
- The last command must give `23d81f9c…360c` for `dist/agent.py`.

### Step 7. The two originality checks

```bash
cd /work/_tensor/oro/private/oro
python3 -I -B forks/fork_3/analysis/v0-build/team_overlap_public.py forks/fork_2/dist/agent.py \
  > forks/fork_2/analysis/v19-build/out/team_overlap_public.out
cat forks/fork_2/analysis/v19-build/out/team_overlap_public.out
python3 -I -B forks/fork_2/analysis/tools/source_similarity.py \
  winners/research/consistency-2026-12-09/sources/06b18422-cab0-7988-8000-c61201e76116/agent.py \
  v18=forks/fork_2/agent_v18.py v19=forks/fork_2/agent.py \
  > forks/fork_2/analysis/v19-build/out/source_similarity.out
cat forks/fork_2/analysis/v19-build/out/source_similarity.out
```

**Binding check 2 (no unpublished team code).** The first command is the one v18's build log used. It takes about
ten minutes. Expected, with fork_3's files as they stood at 21:02 UTC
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
- By another route ([`out/team_overlap_fork3.out`](out/team_overlap_fork3.out)): none of v19's four changed
  functions is in fork_3's `agent_v0.py` or in its `dist/agent.py` as it stood at 20:50 UTC.
- `forks/fork_1/analysis/tools/team_check.py --artifact forks/fork_2/dist/agent.py` counts the raw overlap and
  reports `"ok": false` for fork_2, as it did for v18, because it does not set the public inheritance apart. Run
  it if your practice records it; the line above is the binding reading.

**Originality against the source.** The second command reads only. Expected for `v19`
([`out/source_similarity.out`](out/source_similarity.out)):

```text
== v19 (789,004 bytes, 23d81f9c26ca)
   whole file:     structural Jaccard 0.8107, source in fork 0.9459, fork in source 0.8501, identical functions 958 of 1114, prompt Jaccard 0.892, long prompts shared verbatim 51 of 57
   reachable only: structural Jaccard 0.8342, source in fork 0.9621, fork in source 0.8625, identical functions 956 of 1112, prompt Jaccard 0.8909
   functions: 1133 in the fork (1131 reachable), 1043 in the source (1041 reachable); unchanged 973, renamed or literals only 3, changed logic 63, added 94, removed 4
   substantive and reachable (changed logic or added): 157; added or changed but never reached: 0 []
   unreachable functions: fork 2, source 2
```

- **157 substantive reachable changes, none unreached**: the same counts as v18, because the four functions
  already differed from the source.
- **v19 adds no claim of strengthening** (fork rule 4). Its repairs sit inside v18's changes. The execution trace
  of each is in step 5; for F there is also the paid test of the same three functions, and step 11 if it is run.

### Step 8. The suite

The suite is 46 checks, run by the builder's script for one agent at a time. Run it on v18 and on v19 into one
folder **outside the repository**, then compare.

```bash
cd /work/_tensor/oro/private/oro
S=/work/_tensor/oro/local-runs/YOUR-FOLDER/v19-suite        # fill in: a folder of yours outside the repository
mkdir -p $S
bash forks/fork_2/analysis/v14-candidates/full_suite.sh v18 forks/fork_2/agent_v18.py $S
bash forks/fork_2/analysis/v14-candidates/full_suite.sh v19 forks/fork_2/agent.py $S
bash notes/fork2-v19-wesley-2026-12-14/scripts/suite_compare.sh v18 forks/fork_2/agent_v18.py v19 forks/fork_2/agent.py $S \
  > forks/fork_2/analysis/v19-build/out/suite_v18_v19.txt
cat forks/fork_2/analysis/v19-build/out/suite_v18_v19.txt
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
cd /work/_tensor/oro/private/oro
git -c safe.directory=$PWD add forks/fork_2/agent.py forks/fork_2/dist/agent.py forks/fork_2/dist/gate-v19.json \
  forks/fork_2/checks/starved_loop.py forks/fork_2/checks/review_unread.py forks/fork_2/analysis/v19-build
git -c safe.directory=$PWD status --short
git -c safe.directory=$PWD commit -m "fork_2 v19 build (23d81f9c, 789,004 bytes): v18 with two repairs; offline gates pass" \
  -m "YOUR SESSION'S ATTRIBUTION LINE"        # fill in
git -c safe.directory=$PWD rev-parse HEAD
```

- Before the commit, `git status --short` must show staged lines for those paths only. Unstaged or untracked
  files of other sessions may be listed below them; leave them.
- **Write down the commit hash that the last command prints.** It is `BUILD` in section 5 and it is the commit the
  bytes are measured from.

### Step 10. Start the build log

Create `forks/fork_2/build-log-agent-v19.md` in the form of
[`build-log-agent-v18.md`](../../forks/fork_2/build-log-agent-v18.md): the instruction as the user gave it, the
starting point, the build, the offline gates as a table, then the paid steps. The standing guidelines ask for the
root cause and the general change before the code change; sections 2.1 and 2.2 state both for each repair, and the
log can point here. State plainly that v19 claims no gain in score.

### Step 11. The paid steps (only on the user's instruction)

Section 5 has the commands, the bars and the costs. **Do not start it without the user's word for paid runs.** If
the user grants none, go on to step 12 and say so in the log: fork rule 8 requires no paid evaluation. The
execution trace of F is then step 5's check and the paid test of the same three functions (section 9).

### Step 12. Freeze

Only when: steps 4 to 9 gave the expected values; step 11 was either run with every bar passing or not granted;
the records of step 11 are committed; and the working source is committed.

```bash
cd /work/_tensor/oro/private/oro
git -c safe.directory=$PWD status --short -- forks/fork_2/agent.py        # must print nothing
python3 -I -B forks/fork_1/build_fork.py --line fork_2 --all-public --json forks/fork_2/dist/gate-v19.json --freeze \
  --label "U20 (v19: v18 with two repairs from the v18 review: an unread reply of the heavy cart judge is not its answer; a loop call the spend guard refuses ends the loop at once)" \
  > forks/fork_2/analysis/v19-build/out/freeze.out
echo "exit status $?"
tail -1 forks/fork_2/analysis/v19-build/out/freeze.out
sha256sum forks/fork_2/agent_v19.py forks/fork_2/agent.py forks/fork_2/dist/agent.py
```

**Expected.** The gate runs again (ten minutes) and passes, the exit status is 0, and the last line reads

```text
frozen as version 19: forks/fork_2/agent_v19.py (789004 bytes, 23d81f9c26caa4abba3177b448acdafd4f2784c0a6c20f6b663b899f620e360c)
```

- The three files have the SHA-256 `23d81f9c…360c`.
- `forks/fork_2/agent_v19.json` exists, with `"version": 19` and `"same_bytes_as_artifact": true`. Its
  `build_commit` is the commit at which the freeze ran; the paid runs measured the commit of step 9. The log says
  both, as v18's does.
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
   step 11 spent. About $0.90 is expected, which fits the $1.49 left; the runs' limits allow $2.02, which does
   not. Ask the user to set the limit with the word for paid runs, and record it.
4. **Commit**: `agent_v19.py`, `agent_v19.json`, `dist/gate-v19.json`, the log, the README, and the outputs under
   `analysis/v19-build/out/`.
5. **Tell the user** that v19 is frozen and not reviewed, with the SHA-256, and ask who reviews it.

**Not in this brief: the submission.** It follows fork rule 11 and "Submission wallet and hotkey: check, then
recommend" in AGENTS.md, on the decision of section 3, row 3. v18's
[ledger](../submissions/fork2-v18-emerald-hot2-2026-12-14/README.md) shows the steps as they were last done.

## 5. The paid steps

**What they are for.** Not for a score. v19 behaves as v18 outside two rare paths, so a matrix of the size of v18's
exit judge ($9.62) would measure the noise between two runs of the same agent.

| Run | What it shows | Episodes | Cost: about; at most |
|---|---|---|---|
| The smoke: the 30 one-item tasks, and six baskets of four goals | The bytes to freeze run whole against the real provider. It is the fork's standing practice for every version | 36 | $0.49 (v18's: $0.4872); $0.82 |
| Baskets of six goals, seeds 0 to 3 | **F on v19's own bytes, in paid episodes**: the state recorded, the refused call not sent again, the episode ended by the finish. The v18 prototype starved in 4 of its 16 six-goal baskets | 16 | $0.40 (the prototype's: $0.3819); $1.20 |

- **How many starved episodes to expect**: about 4, and possibly none. **None is not a failure**; say so in the log
  and do not chase it with more runs.
- **What the basket runs do not show.** At v19's line the replica starves 174 to 193 seconds in (all six recorded
  cases), after the loop's waiting has ended in v18 as well. So these runs show the state and one refusal where
  v18 has three; they do not show the seconds F gives back earlier in an episode. The paid test of the same three
  functions at the $0.0377 line did: one refusal and no wait in 12 of 12 starved episodes, 107 to 172 seconds in.
- **"At most"** is the sum of the runs' own limits. The agent's line bounds an episode at $0.0489, which is $0.78
  for the 16 basket episodes; the limits are there because that guard runs on new bytes.

### 5.1 Before any paid run

```bash
cd /work/_tensor/oro/private/oro
export KEY_FILE=/path/to/the/key/file/of/your/session        # fill in; never print its content
python3 -I -B notes/fork2-v19-wesley-2026-12-14/scripts/key_headroom.py 2.02
echo "exit status $?"
```

- It prints what is left on the key and on the account. The exit status is 0 when $2.02 and $3 more are left on
  both. The $3 is for requests in flight, which reserve credit. **If it is 1, stop and tell the user** the two
  figures.
- **The key must be an evaluation key, on an account that is not the one behind the team's hotkeys.** The
  validator's run keys draw on that account while a race runs, and v18's
  [ledger](../submissions/fork2-v18-emerald-hot2-2026-12-14/README.md) rules out local paid runs on it during race
  54. The check cannot tell which account a key is on: ask the user which key to use.
- **No other paid run may be in flight on the same account.** Another session of the user was spending on the
  evaluation account on December 14. Ask the user.
- **Set `KEY_FILE` yourself in every paid block.** `run_cell_v18.sh` falls back to Kevin's session's key file when
  it is unset; do not rely on that.

### 5.2 The smoke

```bash
cd /work/_tensor/oro/private/oro
export KEY_FILE=/path/to/the/key/file/of/your/session        # fill in
BUILD=THE-COMMIT-OF-STEP-9                                   # fill in: the 40-character hash that step 9 printed
SHA=23d81f9c26caa4abba3177b448acdafd4f2784c0a6c20f6b663b899f620e360c
python3 -I -B forks/fork_2/replica_eval.py --out forks/fork_2/eval/run80-f2v19-subject-replica \
  --slots X0 --build "$BUILD" --path X0=forks/fork_2/agent.py --artifact X0=$SHA --key-file "$KEY_FILE" \
  --limit-usd 0.60 --workers 1 --per-episode-calls 120 --store-variants subject_shopper
python3 -I -B forks/fork_1/fork_eval.py --out forks/fork_2/eval/run81-f2v19-basket4-subject \
  --slots X0 --build "$BUILD" --path X0=forks/fork_2/agent.py --artifact X0=$SHA --key-file "$KEY_FILE" \
  --limit-usd 0.22 --workers 1 --per-episode-calls 120 --replica-basket 4 --replica-variants subject_shopper
```

- The flags are v18's (its build log). `run80` and `run81` are the next free numbers today. If other runs took
  them, use the next free pair and carry the two names through every later command of this section.
- The runner takes the artifact from git at `$BUILD` and checks its SHA-256, so a file changed after step 9 cannot
  be run by mistake.
- **A start that fails leaves its `--out` folder behind.** The runner makes the folder before it reads the key
  file, so a wrong `KEY_FILE` ends with "key file does not hold an OpenRouter inference key" and an empty folder,
  and the next start refuses because the folder exists. Remove it with `rmdir`, which removes only an empty
  folder, and start again under the same name. A folder that is not empty holds a run: do not remove it.
- Each run takes ten to twenty minutes. The two can run side by side, in two shells.

**Compare with v18's smoke:**

```bash
cd /work/_tensor/oro/private/oro/forks/fork_2
python3 -I -B analysis/v17-build/smoke_compare.py run78-f2v18-subject-replica run80-f2v19-subject-replica \
  run79-f2v18-basket4-subject run81-f2v19-basket4-subject > analysis/v19-build/out/smoke_compare.out
cat analysis/v19-build/out/smoke_compare.out
```

- v18's smoke: 28 of 30 correct; 19 of 24 basket goals, 3 baskets whole, none declined.
- **Two runs of the same bytes differ.** Over the four seeds of v18's exit judge on this condition it passed 27 to
  29 of 30, and between two seeds 0 to 3 tasks passed in one run and failed in the other (1.1 on average). Basket
  goals move by more.
- **Every task v18's smoke passed and v19's does not is traced**, as v18's log traced its one: read the two
  episodes' traces side by side and name where they first part.
  - **It is variance** when they part at a model's reply or at a question: no repair of v19 acts there.
  - **Stop** (section 6) when v19's trace holds a `starved` entry before the place where they part, or when the
    `calls` record at the end of v19's trace holds a `check.judges` row of the heavy model marked `unread`. Those
    are the only two places where v19 can act differently.

### 5.3 The baskets of six goals

```bash
cd /work/_tensor/oro/private/oro
export KEY_FILE=/path/to/the/key/file/of/your/session        # fill in
BUILD=THE-COMMIT-OF-STEP-9                                   # fill in, as in 5.2
SHA=23d81f9c26caa4abba3177b448acdafd4f2784c0a6c20f6b663b899f620e360c
OUT=/work/_tensor/oro/local-runs/YOUR-FOLDER/v19k6           # fill in: a folder of yours outside the repository
mkdir -p $OUT
for s in 0 1 2 3; do echo "$OUT $BUILD v19:forks/fork_2/agent.py:$SHA K6 $s 0.30"; done > $OUT/jobs.txt
cat $OUT/jobs.txt
xargs -P 4 -L 1 bash forks/fork_2/analysis/v18-build/run_cell_v18.sh < $OUT/jobs.txt
```

- This is the runner of v18's exit judge. Each of the four lines of `jobs.txt` must hold six fields: the folder,
  the 40-character commit, the arm, `K6`, the seed and `0.30`. An empty variable shows as a missing field.
- The limit of $0.30 a run is a bound, not an estimate: a run of four baskets costs about $0.10 and cannot pass
  $0.20 while the agent's line holds.
- It prints one line a run, `K6-v19-sN exit 0 …`. An exit status other than 0 means the run is not whole.
- Four runs of four baskets each. About ten minutes.

### 5.4 Read the bars

```bash
cd /work/_tensor/oro/private/oro
SHA=23d81f9c26caa4abba3177b448acdafd4f2784c0a6c20f6b663b899f620e360c
OUT=/work/_tensor/oro/local-runs/YOUR-FOLDER/v19k6           # fill in, as in 5.3
python3 -I -B notes/fork2-v19-wesley-2026-12-14/scripts/run_lines.py --artifact "$SHA" \
  forks/fork_2/eval/run80-f2v19-subject-replica forks/fork_2/eval/run81-f2v19-basket4-subject \
  "$OUT/K6-v19-s0" "$OUT/K6-v19-s1" "$OUT/K6-v19-s2" "$OUT/K6-v19-s3" \
  > forks/fork_2/analysis/v19-build/out/run_lines.out
echo "exit status $?"
cat forks/fork_2/analysis/v19-build/out/run_lines.out
```

It prints one line a run, every episode in which the guard refused the loop's call, and then the bars. **Every bar
passes when the exit status is 0 and the last line reads `result: every bar judged passes`.** The first line of the
totals must read `runs 6 of 6 given`.

| Bar | Passes when | Why |
|---|---|---|
| 1 | every run has a summary and the runner refused no call for the run's limit | a cut run is not a measurement |
| 2 | no call came back with status 402 or 403 | the key or the account ran out: the wave is spoiled |
| 3 | no episode has an error, hung, cost nothing or holds a `crash` in its trace | a soft crash in `think` or `turns` would show here |
| 4 | every run ran the artifact `23d81f9c…360c` | the bytes measured are the bytes to freeze |
| 5 | no episode cost more than $0.0489 | the episode's line (AGENTS.md, "Run cost and key refusals") |
| 6 | no call of the heavy model was paid with more than $0.0377 spent after it | the heavy line |
| 7 | no episode took 300 seconds or more | the task's time limit |
| 8 | in every episode with a refused loop call: one `starved` entry, and the refused call not sent again at once | F does what section 2.2 says, on these bytes |

- **Calls with another status than 200, 402 or 403** are a provider's failures, which the agent retries. The
  script counts them in its totals and does not judge them: 4 of 787 recorded whole runs hold some. Report the
  count. If a run holds more than a handful, say so to the user before reading anything from it.
- **A bar that fails is not repaired by running again.** The ledger has room for one wave. Report it (section 6).
- **What bar 8 cannot tell apart.** The trace records a refusal with the model, not with the kind of call, and two
  small calls (`note`, `dropped`) ask the same two models as the loop. A refusal of one of them would show as a
  refused pair with no `starved` entry, after which the loop goes on. None is in the records. If bar 8 fails with
  "state recorded 0 times", read that episode's trace before concluding.
- **Corrected after the build (December 15).** The builder found a sequence in which bar 8 fails a correct v19: a
  refused `note` call directly before the loop's refusal, in a loop entered again after the store turned the
  finish back. The rule is corrected in
  [the v19 review](../review-fork2-v19-wesley-2026-12-15/review_AnthonyClaude.md), finding R1, and the script to
  use from now on is `scripts/run_lines.py` of that review's folder. The script of this folder is left as the
  build ran it; on the build's six runs both give the same result.
- **Calibration on recorded runs** ([`out/run_lines_calibration.out`](out/run_lines_calibration.out)): on v18's
  two smoke runs with `--no-state` bars 1 to 7 pass; on the 16 runs of the paid test every bar passes, with 12
  starved episodes; on the v18 prototype's six-goal runs bar 8 fails, as it must for a build without the state.

**After the runs**: add the costs to the ledger, and commit the two `forks/fork_2/eval/run8*` folders and the
outputs before step 12. The folders under `local-runs` stay where they are; name them in the log.

## 6. Stops

| Where | What you see | What it means | What to do |
|---|---|---|---|
| Step 1 | you disagree with a change of section 2 | the bytes of this brief are not the bytes to build | stop; write the disagreement into your assessment and tell the user |
| Step 2 | `agent.py` is not v18's bytes, or a v19 path exists | another session is working on fork_2 | stop; ask the user which session owns the build |
| Step 2 | the manifest names a file as `FAILED` | a tool or an input changed after this brief was written | stop; read the file's history; settle the expected value before going on |
| Step 4 | the make script raises `AssertionError`, or its exit status is not 0 | v18's file, the script or the tree is not what this brief was written against | stop; do not edit the script; report the message |
| Step 4 | the bytes differ from the reference | the same | the same |
| Steps 4 to 9 | `PermissionError`, or git refuses to write | files of the tree belong to another user | stop; ask the user; do not change owners or modes yourself |
| Step 5 | the last line is not "equal to the brief's" | the check or the agent is not the brief's | stop; compare the SHA-256 of all three files |
| Step 6 | `"ok": false`, or any of the four lists is not empty | a gate fails | stop; the gate report names the finding |
| Step 7 | the last line is not `PASS` | a function or paragraph of another team line is in the build and in no public agent | stop; this blocks submission (fork rule 3, binding check 2) |
| Step 7 | "added or changed but never reached" is not 0 | code that never runs | stop; it fails binding check 3 |
| Step 8 | a check is `DIFFERENT` or `MISSING` | a repair reaches a case the suite holds, which this brief says it does not | stop; diff the two outputs and trace the difference to one of the four functions |
| Step 11 | `key_headroom.py` ends with status 1 | not enough credit | stop; tell the user the two figures it printed |
| Step 11 | a bar fails | see the bar | stop; do not freeze; do not run again; report the lines `run_lines.py` printed under the bar |
| Step 11 | a lost smoke task where v19's trace holds a `starved` entry before the two traces part, or an `unread` heavy `check.judges` row | a repair acted in that episode | stop; this is a finding for the user before any freeze |
| Step 12 | the freeze refuses | its message says which condition | fix the condition, not the tool |

**In every stop**: leave the tree as it is, write down the command and its output, and report to the user. A build
that does not match is not adjusted until it does.

## 7. What is not in v19, and why

| Subject | Why it is not in v19 | Where it stands |
|---|---|---|
| **The pass by code on the starved state** (the rest of finding F3) | Measured in the paid test: it ran in 12 of 12 starved episodes and completed no basket. It pays light-model calls, and it has no clock of its own (section 2.2). So v19 leaves `Loom.code_pass` and its gate as v18 has them: the pass still runs only with under $0.004 left | The check `starved_loop.py` holds a constructed basket that such a pass would complete and that v19 declines, as v18 does. In 9 of 20 recorded starved baskets that were declined, the missing listing had been shown and never opened; what could take it is the subject below |
| **What the room left at a starved moment can buy** | A completion that works is not built. Model calls smaller than the loop's are not built or measured. A tighter estimate of the loop's call touches the guarantee | [f3-root-cause.md](../review-fork2-v18-wesley-2026-12-14/f3-root-cause.md), sections 3 and 7 |
| **The plan prompt's example `closuretype`** (finding F6) | It is a change of a measured prompt. Its judge was not run, and the user's rule is to verify a change before it enters a design. Measuring the prompt again costs about $9, ten times the paid part of this build, for a change from which no effect on a race is expected | Prepared: Appendix B. It can ride with the next build that changes or measures the plan prompt, or be a build of its own on the user's word |
| **Whose verdict `judged_check` returns** (the route E leaves, section 2.1) | An empty object as a heavy reply is in no record. Closing it changes two functions | not analysed further |
| **A whole-order budget read from one item's sentence** (F2) | The cause is in the test world: the basket replica joins one-item requests into a text that contradicts itself. The agent gets no rule for it | [f2-root-cause.md](../review-fork2-v18-wesley-2026-12-14/f2-root-cause.md), section 7: a repair of the composer |
| **Held-back needs on baskets are rarely heard** (F4) | The figure is made by the measuring cell, which refuses every list and every question about an item whose name holds "or". The source's own functions hear as little there. In races the fork hears as the field does | [f4-root-cause.md](../review-fork2-v18-wesley-2026-12-14/f4-root-cause.md), section 7: repairs of the test tooling; one candidate for the user (H1, below) and one small one (naming an item without the "or" of its name), neither built |
| **The worst case of a run is the cap itself** (F5) | No fault of the code. What is missing is a reading of what a live run costs, and that reading is free | [f5-root-cause.md](../review-fork2-v18-wesley-2026-12-14/f5-root-cause.md), section 6 |
| **Repairs of the test tooling** (from F2 and F4) | They change the instrument. During this build the instrument stays as it is, so that v19's runs can be read beside v18's | a work package of its own, after v19 |
| **The fork's loss after the hearing** | In race 53 v17 declined 17 of the 31 runs on tasks of several items in which it had heard every known point; the leaders declined 20% of theirs. No root-cause analysis exists yet | the next analysis; [f4-root-cause.md](../review-fork2-v18-wesley-2026-12-14/f4-root-cause.md), section 6 |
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
first in the next work; at 10% or less F is the repair it is here.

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
| Exactly four functions differ from v18; no top-level statement differs | syntax trees, inside the make script | step 4's output |
| F's three functions are, node for node, those of the arm tested with paid runs on December 14, and that arm's base had v18's three. `Loom.code_pass` is v18's | syntax trees | [the paid test](../review-fork2-v18-wesley-2026-12-14/f3-root-cause.md), section 9 |
| The two new checks: v18 fails 4 of 6 and 3 of 8, the reference passes all; outputs repeat and hold no clock value | run three times, from both folders | [`out/new_checks.out`](out/new_checks.out) |
| The command blocks of steps 2, 4 and 5 give the expected output as written | run in a scratch copy of the fork's layout (step 2 in the repository: it only reads) | this brief |
| The gate's values for the reference | the gate's own functions, read-only | [`out/gate_expected.out`](out/gate_expected.out) |
| No comment, docstring, forbidden call or identity-shaped string | my own static reading | [`out/static_checks.out`](out/static_checks.out) |
| None of the four changed functions is in fork_3 | by arguments and body | [`out/team_overlap_fork3.out`](out/team_overlap_fork3.out) |
| Binding check 2 passes for the reference | the builder's script, with the list of team files it takes for fork_2 | [`out/team_overlap_public.out`](out/team_overlap_public.out) |
| Originality counts against the source | the fork's own tool | [`out/source_similarity.out`](out/source_similarity.out) |
| 42 of the suite's 46 checks give the same output on v18 and the reference | 38 by `fork_checks.py`, 4 by [`scripts/suite_extra.sh`](scripts/suite_extra.sh) | [`out/suite_42_v18_v19.txt`](out/suite_42_v18_v19.txt) |
| E's rule agrees with v18's on every recorded cart review | the review's script | [`run_facts_all_arms.out`](../review-fork2-v18-wesley-2026-12-14/out/run_facts_all_arms.out), part 1 |
| The three paid command lines are accepted by the runner | run with a file that holds no key: each stops at the key check, before any call | this brief, section 5 |
| `run_lines.py` judges recorded runs as it should | v18's smoke, the paid test's 16 runs, the v18 prototype's six-goal runs | [`out/run_lines_calibration.out`](out/run_lines_calibration.out) |

**The cold read.** A session with none of my context read the first version as its executor would, against the code
and the tools, without running any step that writes. It confirmed the repairs' code, the make script, every tool's
interface and the numbers it checked against their sources, and it found what this revision works in:

- the pass by code pays light-model calls and has no clock of its own, which with my own verdict on the paid test
  led to leaving it out of F;
- the route E leaves (section 2.1);
- in the paid steps: exit statuses hidden by `tee`, variables that do not outlast a block, limits not sized to the
  wave, a start that fails and leaves its folder, a stop rule that contradicted itself, and the rule against the
  race's account;
- a check's output that held clock values, and bars that could fail on a provider's passing failure.

**Not verified, and why.**

- **No paid run of v19's bytes exists.** F's three functions ran in paid episodes inside the test arm, on the
  reference of v18's changes B and C at the $0.0377 line. That arm differs from v18 in 13 other functions and 3
  constants, and it ran the pass by code on the state, which v19 does not.
- **v19's ending of a starved episode is not in any record as such**: the loop's exit followed at once by the
  finish, with no pass. It is v18's ending without the wait (section 2.2), and step 11's basket runs show it on
  the replica.
  *Added December 15:* the build's paid runs hold four such episodes (the v19 review, section 3.2).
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
| **Starved** | The guard has refused the loop's call for every model. In the trace: a `spend_skip` for the light model directly followed by one for the spare model, and in v19 an entry of kind `starved` |
| **The pass by code** | `Loom.code_pass`: before the finish, for an episode with under $0.004 left, it reads the cart's lines, opens the nearest unread listings and runs the value search. It is driven by code, not by the loop's model, and it can pay a small ranking call of the light model. v19 does not change it |
| **The finish** | `Ending.finish`: decides between an order and a decline. Where it can decline, it does not order a short basket |
| **The trace** | The agent's own list of events for an episode; the runner saves it under `events/` |
| **The replica** | The local copy of the qualifying world: 30 real one-item tasks (`tests/r20_replica_world.py`) |
| **Basket, K6** | A task of several goals made by joining one-item tasks of the replica (`forks/fork_1/replica_basket.py`). K6 is the cell of six-goal baskets; its shopper refuses every list of names |
| **Seed** | The shopper's random seed of a run (`REPLICA_SHOPPER_SEED`) |
| **The smoke** | One run of the 30 one-item tasks and one of six four-goal baskets on the bytes to freeze |
| **The exit judge** | v18's 656-episode matrix against earlier arms. v19 does not repeat it (section 5) |
| **The gate** | `forks/fork_1/build_fork.py --line fork_2`: size, entry point, security, identity, explanatory text, similarity; with `--freeze` it writes the version file |
| **Freeze** | Writing `agent_vN.py` and `agent_vN.json`. A version file is never edited afterwards |
| **`BUILD`** | The commit a paid run takes the artifact from. The runner reads the file from git at that commit and checks its SHA-256 |
| **`capl`, `v18b`, the v18 prototype** | Evaluation arms of my earlier work: v18's prototype with the raised light line (`capl`), and the same at $0.0377 (`v18b`). Their runs are under `/work/_tensor/oro/local-runs/wesley-2026-12-13/` |
| **The paid test, the test arm** | December 14, 17:31 to 17:44 UTC: `v18b` against `v17_j5k6_starved` on 92 baskets, $1.68. The arm holds F's three functions and also ran the pass by code on the state |
| **F1 to F6** | The findings of [the v18 review](../review-fork2-v18-wesley-2026-12-14/review_KevinClaude.md); each of F2 to F6 has a root-cause document beside it |

## Appendix A. Expected output of the two new checks

On `forks/fork_2/agent_v18.py`:

```text
BAD $0.006 left: the refused loop call is not sent again | 18 refused attempts
BAD $0.006 left: the loop does not sleep after a money refusal | 15 sleeps, 150 seconds
BAD $0.006 left: the refusal is recorded once | 0 entries of kind starved
ok  $0.006 left: the finish ends the episode, and the pass by code does not run | ('declined', ['short_cart_refused'])
BAD $0.002 left: one refused attempt, then the pass by code runs on its own rule and the whole basket is ordered | (18, 15, ['code_pass', 'near_open', 'filled_line'], ('bought', {'p-q00001': 1, 'p-w00001': 1}))
ok  a provider failure is still an outage: the loop waits, and the state is not set | the loop waited: True; money refusals of the light model: 0; state absent
passed 2 of 6
```

```text
ok  unread heavy reply: the case is reached (light verdict in use, heavy row marked unread) | ('A careful review says this cart is not right yet: p-c00001 i', [('check.judges', 'claude-sonnet-5.5', 'unread')])
BAD unread heavy reply: no listing is named for keeping and no review stands | (['p-c00002'], True)
BAD unread heavy reply: the same cart is not answered with a standing review | (1, 'This cart was reviewed and has not changed. A careful review')
BAD unread heavy reply: the listing the light verdict named is judged when it is alone in the cart | (True, True, ['claude-haiku-5.5', 'claude-sonnet-5.5'])
ok  read heavy reply: the listing is named and the review stands | (['p-c00002'], True, [('check.judges', 'claude-sonnet-5.5', 'read')])
ok  read heavy reply: the same cart is answered once with the standing review | (1, 'This cart was reviewed and has not changed. A careful review')
ok  read heavy reply: the named listing alone in the cart is kept without a second review | (True, True, ['claude-haiku-5.5', 'claude-sonnet-5.5'])
ok  failed heavy call: no listing is named for keeping and no review stands | ([], False, False, 4)
passed 5 of 8
```

On `forks/fork_2/agent.py` after step 4:

```text
ok  $0.006 left: the refused loop call is not sent again | 1 refused attempts
ok  $0.006 left: the loop does not sleep after a money refusal | 0 sleeps, 0 seconds
ok  $0.006 left: the refusal is recorded once | 1 entries of kind starved
ok  $0.006 left: the finish ends the episode, and the pass by code does not run | ('declined', ['starved', 'short_cart_refused'])
ok  $0.002 left: one refused attempt, then the pass by code runs on its own rule and the whole basket is ordered | (1, 0, ['starved', 'code_pass', 'near_open', 'filled_line'], ('bought', {'p-q00001': 1, 'p-w00001': 1}))
ok  a provider failure is still an outage: the loop waits, and the state is not set | the loop waited: True; money refusals of the light model: 0; state False
passed 6 of 6
```

```text
ok  unread heavy reply: the case is reached (light verdict in use, heavy row marked unread) | ('A careful review says this cart is not right yet: p-c00001 i', [('check.judges', 'claude-sonnet-5.5', 'unread')])
ok  unread heavy reply: no listing is named for keeping and no review stands | ([], False)
ok  unread heavy reply: the same cart is not answered with a standing review | (0, '')
ok  unread heavy reply: the listing the light verdict named is judged when it is alone in the cart | (True, False, ['claude-haiku-5.5', 'claude-sonnet-5.5', 'claude-haiku-5.5'])
ok  read heavy reply: the listing is named and the review stands | (['p-c00002'], True, [('check.judges', 'claude-sonnet-5.5', 'read')])
ok  read heavy reply: the same cart is answered once with the standing review | (1, 'This cart was reviewed and has not changed. A careful review')
ok  read heavy reply: the named listing alone in the cart is kept without a second review | (True, True, ['claude-haiku-5.5', 'claude-sonnet-5.5'])
ok  failed heavy call: no listing is named for keeping and no review stands | ([], False, False, 4)
passed 8 of 8
```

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
| [`appendix-g/agent_v19_with_g.py`](appendix-g/agent_v19_with_g.py) | the v19 reference with G: 788,996 bytes, SHA-256 `857b0f9e5524d1bb2dfd0bbbdcf6ea0d6934e67a75f649a6381ba6cf75c2b96a` |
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
- **As a build** it is v19's four functions and `PLAN`: a version of its own after v19, or v19 itself if the user
  decides so before step 4. In the second case every hash of this brief changes, and this brief is revised first.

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
