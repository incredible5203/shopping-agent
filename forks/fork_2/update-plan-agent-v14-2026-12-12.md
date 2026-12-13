# fork_2 update plan: agent v14 (approved, December 12, 2026)

Kevin's session.

**Status: approved; built and frozen** as `agent_v14.py` (`b20147dc…`, December 13). Every gate passed, including
the race-52 check. The three reviews come next ([build log](build-log-agent-v14.md)).
- **The draft.** The user's instruction (translated): "Put the silent_on fix into the v14 plan draft and commit."
  The draft is `af3917430`.
- **The approval** (translated): "I approve the v14 plan draft. Start the build."
- **No reviews before the build.** The build follows the approval directly, and the three reviews come after the
  freeze (section 1, gate 6).

**The evidence.** All of it is in [the v14 candidate preparation](analysis/v14-candidates/README.md). It is offline
and free, and it ran while race 52 was open.

**The starting point.**
- **v13** (`agent_v13.py`, `e40decee…`) is frozen, and `agent.py` equals it.
- **Submitted.** v13 is `train` v3 on emerald/hot2 (version `06b1d546-b2a6-7e6d-8000-5092ead76fef`): accepted, and
  eligible at 0.9334. It is racing in race 52.
- **Next submission.** The next hot2 submission is allowed from 2026-12-13 08:04:30 UTC.

**The principle** (unchanged).
- **What a change may do.** It removes a defect seen in two or more races (worlds) at its cause, or returns a
  fork-only departure that has a measured cost.
- **Learned from race records, judged out of sample.** Anything learned from race records is fitted on earlier races
  and claimed only on a later race.
- **One change at a time,** against v13. Source-ward changes are preferred.

## 1. v14: v13 with F1, the `silent_on` fix, and nothing else

### What `silent_hold` does

`silent_hold` is D3, a fork-only checkout action since v4; the source has none of it.
- **When it acts.** A cart line is silent on a requirement, stated in the request or heard. (Corrected December 13,
  after the v14 reviews: this first said "a heard requirement". 13 of 14 smoke events were on request requirements.
  The race replay sees only heard ones.)
- **What it does.** It searches for the value once. Then it either swaps the line for the cheapest listing that
  proves every requirement of the item, or holds the checkout with a note.

**How `silent_on` decides "silent".** All three of these must hold:
- no key of the record is named for the property (`prop_pairs`);
- no key is bound to it (`bound_key`, which needs the property's core words in the key name);
- the value is not in the record's text.

The text is built from the record's **string fields only**. The facts block is a dict, so its values are never read.

### The defect

**A record that states the value under a differently named key reads as silent.** `silent_hold` then holds a
correct line or swaps it away. It is seen in two worlds:
- **Race 50, `t-bea985d140`.** "light effects: flashing" against `light_features=flashing`. 16 passing runs would be
  moved off accepted listings.
- **Race 51, `t-b6ef554be8`.** "water resistance: no waterproof" against `Water resistant: no waterproof`. One
  passing run.

Nothing in the defect is specific to a race: the shopper's property name and the record's key name differ in both
worlds.

### The change

```diff
         record = self.full.get(line) or self.rows.get(line) or {}
         text = ' '.join((str(v) for k, v in record.items() if isinstance(v, str)))
-        return not _near_holds(value, text)
+        if _near_holds(value, text):
+            return False
+        return not any((_near_holds(value, str(v)) for v in (_fact_block(record) or {}).values()))
```

- **Value by value.** Each fact value is tested on its own. `_near_holds` reads a negated form anywhere in its text
  as a clash, so one joined text failed on "slip-on" when the title said "non-slip" (prototype A). A separate test
  per value also stops a match being assembled from words of different facts.
- **Scope.** `silent_on` is called only from `silent_hold`.
- **It can only fire less, per (line, requirement) pair.** The new `silent_on` returns False wherever v13's does.
  The change is source-ward.
  - **Corrected December 13,** after the v14 reviews. This first said "every behaviour change is therefore a v13
    hold or swap that no longer happens".
  - **Why that is too strong for an episode.** `silent_hold` acts on the first silent pair. When F1 clears an earlier
    pair, v14 acts on a later pair in the same call, which v13 reaches one checkout later at the earliest. Where
    `silent_hold` returns nothing, the model's cart review runs in the same call.

### The evidence (prototype B, `b20147dc…`)

| | v13 | v14 (B) |
|---|---|---|
| Race replay, races 49 / 50 / 51, 20 steps left: passing orders moved off accepted listings | 0 / 16 / 1 | **0 / 0 / 0** |
| Race replay: failing orders moved onto accepted listings | 1 / 1 / 0 | 1 / 1 / 0 |
| Race replay, steps the runs had: fires on passing orders | 0 / 0 / 0 | 0 / 0 / 0 |
| Replica (`d123_replay`): searches on ordered lines labelled correct | 19 | **6** |
| Replica: searches on ordered lines labelled wrong | 10 | **10, the same cases** |
| Replica: the recorded `silent_hold` rescues (`t-a9bf915ffc`) | silent | still silent, so kept |
| The 40 one- or two-argument offline checks | | 39 identical; the 40th is `d123_replay` above |

**What remains.** The 6 searches left on correct lines come from request conditions, not listing facts: "arrival:
before the 15th" and "on the shelf only". They cost steps only. They are a possible later refinement and are not in
v14.

### Gates and order

1. **The build.** Start from v13's bytes and apply F1. Then check the build rules:
   - no comments or docstrings;
   - under 900,000 bytes;
   - the $0.0377 per-episode ceiling;
   - the team identity check;
   - no code from other lines.
2. **The offline gates.**
   - **Standard gates:** the build gate, team originality and the originality check (`source_similarity.py`).
   - **Every offline check against v13, line by line.** This means all 48: the 40 of `run_checks.sh` plus the eight
     that need run directories or plan-call files. A changed output must be a `silent_hold` decision.
   - **The race replay** (`field_silent.py`, races 49-51) must reproduce prototype B's figures above.
   - **The cross-replay.** Run v13's smoke recordings (run66, run67) on the v14 bytes, with Codex's strict
     `trace_cross.py`. Each episode must match v13 up to the first `silent_hold` decision that differs, and each
     divergence is listed.
3. **The out-of-sample check on race 52** (pre-registered here). After race 52 is harvested, run `field_silent.py` on
   it, v13 against v14, at the steps the runs had and with 20 steps left.
   - **The prediction.** v14 adds no move off accepted listings (by construction). It loses no move onto accepted
     listings that v13 makes.
   - **If a gain is lost,** it is traced before freezing.
   - **Reported:** the holds removed on passing and on failing orders.
4. **The paid smoke on the exact bytes.** The replica (30) and the six four-goal baskets, as in run66 and run67. It
   runs after race 52 completes.
   - **The stop condition.** Any goal that v13 bought right in run66 or run67 and v14 loses is traced to its cause
     before freezing.
   - **A loss caused by F1 stops the freeze.**
5. **Freeze** as `agent_v14.py`, with its record, a README row and a build log.
6. **The three reviews,** if time allows before a submission window.
7. **Submission.**
   - **The decision** is the user's, after the smoke and the reviews.
   - **Where.** Only emerald/hot2. v14 is a near copy of v13, and v13's code becomes public on 2026-12-17 at 14:04
     UTC. v8's code becomes public on 2026-12-16 at 15:38 UTC.
   - **The operational checks** of section 4 come first.

## 2. Candidates assessed and not in v14

| Candidate | Decision | Why |
|---|---|---|
| Keep a negative cart review in force while the cart is unchanged (Codex, Kevin-Claude) | **Not pursued** | In 72 recorded runs, the orders of carts a review had judged negative were correct 36 times and wrong 13 times. 9 of 12 tasks favour overriding the review |
| `pick_swap` (D1) | **Kept as is** | Replica empirical labels: 6 rescues, 0 harms. In 3 traced wrong parts the swap was right and the model reverted it |
| The capture-path re-ask | **Deferred** | Judged on M1 once race 52 validates it (`analysis/m1/preregistration-race52.md`); the source has the same `settle` code, so this would be a new departure needing a measured gain |
| The unfilled item's detail read (basket 6, Codex) | **Design only** | A read-policy experiment against first, cheapest and no read, on tasks not used to design it |
| `ruled_out`'s remaining recovery uses (Codex 1.2) | **Queued** | Not started |
| `silent_hold` on request conditions (arrival, stock) | **Possible refinement** | Step cost only; no recorded loss |

## 3. Race 52

**The pre-registered measures** (M1-1 to M1-6, E3-1 to E3-5, E2-2) run after race 52 completes, about 2026-12-13
01:30 UTC.
- **They do not gate v14.** F1 does not touch the dialogue.
- **What they decide.** Their outcome decides whether the capture-path re-ask can be judged for the next version.
- **One part gates v14.** The race-52 check of F1 (section 1, gate 3) does.

## 4. Operations and spend

**Before any paid run or submission:**
- **No paid run during the race.** There is no local paid run on the inference account while race 52 runs.
  Qualifying closes about 19:00 UTC, and the race completes about 01:30 UTC on December 13.
- **The balance.** The inference account's balance is checked against a race cycle.

**Spend.**
- **D-F2-1** is at $13.3270 of $13.50, so $0.1730 is left.
- **The smoke** costs about $0.49: v13's was $0.3967 (replica) and $0.0889 (baskets).
- **The raise.** D-F2-1 must be raised by $0.50, to $14.00. This is under the standing approval for update checks
  (translated: "Paid judgements needed for updates are approved. You may run them without asking. Keep an exact
  record."). The raise is recorded with the run.

## 5. Decisions

| Item | Decision |
|---|---|
| F1 in the v14 draft | The user, December 12 |
| Approval of this plan | Approved (the user, December 12); the build has started |
| Reviews of the draft before the build | None; the build follows the approval, and the reviews come after the freeze |
| D-F2-1 raise of $0.50 for the smoke | Approved with the plan |
| Submission of v14 | The user's, after the smoke and the reviews |
