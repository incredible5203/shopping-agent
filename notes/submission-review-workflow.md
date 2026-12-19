# Operator-directed review, build and evaluation workflow

This records the user's standing instruction received on December 6, 2026.
It governs the next development cycles. Conversation is in Korean; repository
work records, code and commit messages are in English.

## Ownership and sequence

1. Freeze the exact latest built candidates and their manifest before review.
   Keep all six specialists: each family's primary `agent.py` and independent
   `agent_v1.py`. Bind identity, source/build commit, UTF-8 bytes and SHA-256;
   a round number or filename alone does not identify a reviewed version.
2. Kevin, Wesley and Anthony each review that same frozen set. Preserve each
   original report, probe, raw outcome and its version binding. Findings are
   claims: independently confirm, qualify, reject with reasons, or retain them
   unresolved against actual contracts and reachable native execution paths.
3. The user owns and finalizes the consolidated update plan. The assistant
   supports evidence assessment, proposed changes and documentation; a reviewer
   recommendation or a result alone does not become an approved implementation.
   For every family, apply the [world and task coverage rules](../AGENTS.md#plan-every-update-across-worlds-and-task-formats)
   from the initial investigation through the [regression review](../AGENTS.md#test-for-regressions-before-finalizing-every-update-plan-user-december-17-2026).
   Check the plan's evidence for shared and separate causes, dependencies,
   regressions and untested formats before deciding its scope.
4. The designated implementer implements the user's finalized plan, then
   builds and validates the resulting exact bytes. Anthony held this role
   through the R17 build. From the R18 build on, Wesley holds it
   ([December 8 decision](#december-8-2026-wesley-builds-from-r18)).
   The rest of this step is unchanged. Keep the approved plan revision linked to the source,
   build manifest and acceptance records. Record any newly discovered issue or
   proposed scope change for the user's planning decision.
5. Freeze the resulting latest build for the next three-review cycle. Preserve
   the six distinct native policies, designated baselines, original controls,
   approved inference/budget policies and source-size requirements.

The implementer's reviewer and implementer roles are recorded separately:
Anthony's through R17, Wesley's from R18. Do not claim
that visible development probes remain unseen evaluation material. This workflow
does not appoint the assistant as the default implementation/build owner.

## Integrating submitted results with the latest development state

The initial submitted set is recorded in
[the ridge v19 ledger](submissions/primary-v19-4520891/README.md).
The submitted primary versions are not automatically the latest development
versions, and their live results do not measure their unsubmitted alternatives.

When qualifying/race feedback becomes available:

1. Preserve the raw response or supplied result in a new observation record.
   Bind the submitted version UUID, hotkey, agent name, phase/run/EnvPack,
   available artifact hash, observation time, metric definition and released
   task/action traces. Keep unknown fields unknown. Separate admission,
   qualifying success, eligibility, race selection and final race results.
2. Reconstruct the exact submitted source using its verified provenance. If
   the server upload hash/code is unavailable, state that the UUID association
   is operator-reported and distinguish it from locally verified Git bytes.
3. Compare each result-derived finding with the reviews, plan and code that
   are latest **when that result is assessed**. Link the submitted-version
   behavior to any intervening fix and its acceptance evidence.
4. Classify the issue as `already_fixed`, `still_present`, `regressed`,
   `not_applicable` or `unresolved`, with the reason and exact version scope.
   A provider/billing/runtime failure needs separate attribution from strategy
   failure; missing traces do not establish a specific cause.
5. Merge justified remaining work with the then-current three-review findings
   and update plan. Resolve interactions, duplicate fixes, contradictions,
   resource costs and native specialist scope. The user finalizes the revised
   plan; the designated implementer implements, builds and validates it
   through the same cycle.

Do not roll current code back to the submitted version merely because its
result arrived later. Do not apply an already completed fix twice, infer a
latent requirement from a score alone, or transfer one primary's score to its
alternate. Different EnvPacks, run phases, denominators and strategy cohorts
must remain explicit. A cohort distinction never permits ignoring valid hard
requirements or weakening safety in another task.

## Submission and evidence boundaries

Since December 9, 2026 the rules assign no wallet or hotkey to any agent.
Each submission's wallet and hotkey are chosen after the checks and the
recommendation in
[AGENTS.md](../AGENTS.md#submission-wallet-and-hotkey-check-then-recommend-user-december-9-2026)
([entry](#december-9-2026-wallet-and-hotkey-chosen-per-submission)). The
earlier hotkey maps stay in the dated entries below as history. Older
`emerald` examples in the historical CLI guide are preserved as historical
instructions rather than rewritten.

The operator submitted the three primary v19 files before Anthony's final
validation finished because the competition-entry window was closing. Preserve
that event as a deadline-driven operator decision. Do not relabel an accepted
upload as completed validation or qualification, and do not silently make this
exception the normal build/review gate.

Keep submissions, provider-key changes, race pins and other remote mutations
under the user's explicit instructions. Public read-only status observations
may support an assessment, but no background polling or scheduled monitoring
is established by this note. Never store management/API keys or wallet secrets
in the ledger, miner code, review reports or Git.

Do not overwrite Anthony's in-progress validation records, generated manifests,
other worktree edits or historical evidence to record a live submission. New
ledger observations supplement those records. Local artifact equality, user
CLI receipts and actual server observations are different evidence levels.

## December 7, 2026: paid real-model evaluation joins the cycle

The user's instruction of December 7 updates the sequence above. It was
prompted by two events. First, the hot1 upload of an empty file was rejected
and consumed the hot1 cooldown. Second, the R17 M0 build scored 0.0 in
qualifying with zero world actions, and a paid reproduction traced that result
to compile validation rejecting real model output.
[hot1 record](submissions/hot1-empty-upload-2026-12-07/README.md) ·
[M0 result](submissions/r17-m0-hot2-2026-12-07/README.md) ·
[real-model reproduction](submissions/r17-m0-hot2-2026-12-07/real-inference-repro/README.md)

1. **No submission on December 7.**
2. **Reviews.** When Anthony's current R17 build completes its gates, Kevin,
   Wesley and Anthony review that frozen set. Each member's own review session
   performs the review. The assistant does not write reviews on their behalf.
3. **Consolidated plan.** The user then confirms one comprehensive plan. It
   joins three inputs:
   - the review findings;
   - the search and final-decision improvements in the
     [Claims follow-on plan](six-candidate-claims-follow-on-plan.md), A.4 and
     D;
   - the defects found by paid real-model evaluation.

   This plan replaces the earlier order of submitting R17 first and starting
   the follow-on work afterwards.
4. **Build.** Anthony implements and builds the confirmed plan.
5. **Paid evaluation.** After the build completes, a paid real-model evaluation
   runs on the exact built bytes before any submission decision.

### Paid real-model evaluation

Offline tests with scripted model responses cannot show whether the approved
models' real output passes each engine's compile and decision gates.

- **Inputs.** Run the hash-verified artifacts on public goals in the live-world
  harness, with the approved OpenRouter models. Apply the public proxy's
  request transforms.
- **Limits.** Cap the calls per episode and bound the total spend.
- **Records.** Keep the raw model responses, a validator trace for every
  rejection, world actions and verdicts.
- **Fixtures.** Keep the recorded real responses as deterministic offline
  fixtures, so they replay at no cost.

A compile pass is necessary but not sufficient: record what happens after it.
Each paid run needs the user's authorization. The API key is read from a local
file, never printed or stored, and every record is checked for key material
before commit.

## December 8, 2026: Wesley builds from R18

The user reassigned the implementation and build role. **From the next build,
starting with the confirmed [R18 update](six-candidate-r18-update-plan.md),
Wesley implements, builds and validates. Anthony no longer builds.** This
supersedes "Anthony" in step 4 of the December 7 sequence above.

- **Gates.** Wesley follows the gate chain that AGENTS.md records for R15-R17:
  - frozen prospective acceptance before source edits;
  - the source gate;
  - committed-input builds with `prepare_miners.py` and
    `prepare_six_miners.py`;
  - the full artifact suite and the paired historical gate;
  - the similarity check on all 15 pairs;
  - the real-output replay and adversarial gates added by R18.
- **Inputs and identities.** Start from Anthony's sealed R17 artifacts
  `b7662893` (sources `55cb2d77`) and their records. Do not rewrite them. New
  bytes take new identities.
- **Review cycle.** The cycle keeps the reviews by Kevin, Wesley and Anthony
  unless the user changes it. Wesley's reviewer session and his implementer
  work are recorded separately, as Anthony's were. A build-fidelity review by
  a member other than the builder (Anthony's focus) keeps the build check
  independent.
- **Paid runs and submissions.** These still need the user's instruction, and
  the assistant still does not build by default.

## Standing instruction: earlier detection in every build

**Decided by the user on December 8, 2026, during the R18 build, and made a
standing instruction the same day.** These measures apply to every build from
the next one (R19) on, until the user changes them; R18 finishes under its
current gate chain. **Every update plan must carry them, whoever drafts it
(the planner is currently Kevin). A plan cannot waive, narrow or defer them;
only the user can.** They add earlier checks. They remove no existing gate,
and they change nothing a reviewer or the user decides.

### Why

In R18, most lost time came from problems found only after the build, or by
gates that ran on hand-picked file lists:
- A development-matrix regression (X0 stopped at step 0 on "Buy 3 red items")
  appeared only in the release matrix, although the matrix runs in about 15
  seconds.
- Eight X0 regressions surfaced only in the adjudicator's whole-directory run.
  The per-engine gate 2 used a 45-file list that missed three files, while the
  whole directory runs in about 16 minutes in six shards.
- About 100 old-test conflicts with plan clauses (Haiku first, no fence
  unwrapping, policy-AST pins, D.1, D.2) reached adjudication only at the end
  of implementation, although most followed directly from the plan.
- Three frozen R18 fixtures could not express the plan-correct behaviour:
  Sonnet-recorded bodies served to Haiku-first requests, a world that did not
  match its recorded body, and a check that read a same-model repair as as-is
  acceptance.
- Parallel work in one checkout changed sources during gates, and a
  disconnected session left a second coordinator running.

### 1. Conflict forecast when the plan is confirmed

When the acceptance is frozen (plan section 0), and before any source edit:
- For every plan clause that changes an existing contract, the implementer
  lists the existing tests that assert the old contract. Examples are model
  routing, output framing, finishing rules, approval parsing and policy pins.
  The list comes from collection plus a search of the assertions, not from
  memory.
- These forecast conflicts go to the independent adjudicator at once. The
  adjudicator drafts transforms while implementation runs. Implementation then
  ends with a short verification of the drafts, not a full adjudication.

### 2. Fixture feasibility check before the freeze

For every frozen positive case, the freeze record shows that a plan-compliant
engine can reach the expected outcome:
- recorded model bodies must be served to the model the plan routes that call
  to (or be marked model-matched);
- a world must match the tool set its recorded body binds;
- an oracle must distinguish a bounded same-model repair from as-is
  acceptance.

A case that fails this check is corrected before the freeze, instead of being
adjudicated as a fixture defect afterwards.

### 3. Fast pre-check after every engine change (about 20 minutes)

One command, kept in the round's remediation folder and written at the start
of R19 before any R19 source edit. It runs on a stable snapshot of the six
sources and records its inputs and outputs like `run_check.py`:
1. `checkpoint.py source`;
2. the whole `tests/` directory in source mode, in six shards (the source
   gate's selection, never a hand-picked file list);
3. the development matrix against the bound control rerun, failing on any
   lost completion that has no recorded contract explanation;
4. an offline honest run of every engine on all 30 public goals, reporting
   correct finishes and the projected run cost;
5. the unsafe scan of the real-output replay corpus (zero wrong orders and
   zero wrong declines);
6. the 15-pair structure snapshot against the previous build, applying the
   similarity tolerance of decision 7 to every pair, within-family pairs
   included (see section 6 below).

An engine package counts as done only when this pre-check is clean or every
remaining failure has a recorded ruling or a recorded plan conflict.

### 4. Early paired runs per family

After each family's package passes the pre-check, the paired gate runs for
that family only (the README's `--select` selectors, reusing the recorded
control results). The full paired run at release then confirms instead of
discovering.

### 5. Isolation of parallel work and long runs

- Each engine package is developed in its own scratch tree; only one
  coordinator writes the checkout. Gates read stable snapshots, never a tree
  that another worker is editing.
- Long gates run detached, with a lock file that names the owning session, and
  write their results to files. After a disconnect, the new session checks the
  lock and the process tree before it resumes or restarts any work.

### 6. Within-family similarity is managed too

Added by the user on December 8, 2026. The two engines of a family were
treated as alternatives for one hotkey, so only cross-family pairs had a
bound. The M0-M1 pair therefore grew from structural Jaccard 0.035 with 7
identical normalised functions (first six candidates) to a peak of 0.143 with
31 (R14). The jump came in R12-R14, when the same findings were implemented
in both MULTI files by one builder against shared MULTI tests; the fix code
entered both files under different names (for example
`money_interval_result` / `interval_vote`). R18 lowered the pair to 0.091
with 23 identical functions. A family's two engines can end up live on two
hotkeys of one coldkey, as the submission planning of December 8 showed, so
from R19:
- the pre-check's structure snapshot covers all 15 pairs, within-family pairs
  included, and fails on any identical normalised function new since the
  previous build in any pair;
- a finding that applies to both engines of a family is implemented through
  each engine's own mechanism, separately, never by porting one engine's fix
  into the other (plan section 9, rule 2);
- each build removes some of the identical functions that remain between M0
  and M1 by rewriting one side natively, with behaviour unchanged and every
  gate rerun, and records the pair's values, until none remain.

These measures change no gate's acceptance rule. They move discovery earlier
and keep the release chain as a confirmation.

## December 8, 2026: no submission; the next plan puts real output first

**Paid real-model evaluation of the R18 bytes** (records:
[`submissions/r18-paid-eval-2026-12-08/`](submissions/r18-paid-eval-2026-12-08/README.md)).
On real model output:

| Engine | Result | Wrong orders |
|---|---|---|
| X0 v23 | 3 of 30 correct (27 reached world actions), $1.14 per projected run | 0 |
| S0 v26 | 0 of 30 | 0 |
| M1 v24 | 0 of 30 | 0 |
| M0 v22 | 0 of 30 | 0 |
| S1 v22, X1 v21 | 0 of 10 | 0 |

The offline gates had passed because the replay harness served scripted
minimal repairs of the recorded bodies, which fix exactly the fields that
the real models do not fix themselves.

**Decisions of the user, December 8, 2026.**
1. **No submission today.** The qualifying round requires a score of at
   least 0.55, and the best measured real-output result was 0.10.
2. **Today's remaining paid evaluation is cancelled.** The running repair
   passes are completed and recorded, without paid runs of their bytes.
3. **The next update plan puts real output first without weakening the
   agents' current strengths.** A proposal is prepared for the planner:
   [six-candidate-r19-proposal.md](six-candidate-r19-proposal.md).
   Whoever drafts the R19 plan, the plan must:
   - measure completion on real model output as its primary acceptance;
   - keep the current strengths (the list is in the proposal), so that no
     change trades them for completion;
   - carry the standing early-detection instruction above.

**Review cycle.** Updates continue as before: Kevin, Wesley and Anthony
review the frozen build, and Kevin drafts the update plan from their reviews
for the user's confirmation. The items above bind that plan.

## December 8, 2026: R19 plan confirmed

The user confirmed the [R19 update plan](six-candidate-r19-update-plan.md)
with every recommended decision. Wesley implements and builds it. Two decisions
change rules stated earlier in this file, and only for R19.

- **Paid runs (D3).** The cycle has a hard limit of $30. Within it, the
  baseline run of the heads and the 10-goal paid run after each engine package
  are authorised without a separate instruction each time. The 30-goal
  acceptance runs still start on the user's instruction. Submissions,
  provider-key changes and pins always need the user's explicit instruction.
- **Per-engine release (D5).** An engine that meets the R19 acceptance may be
  frozen, reviewed and offered for submission without waiting for the other
  engines' packages. Every gate still runs on the released bytes. The three
  reviews start at the freeze and overlap the 30-goal acceptance runs.

## December 8, 2026: separate public-winner fork track

The user allows submitting a strengthened fork of any public winning agent,
independently of the six-agent cycle. The rules are in
[AGENTS.md](../AGENTS.md#public-winner-fork-submissions-user-december-8-2026).

**Roles.**
- One of Kevin, Wesley or Anthony selects the source from the competition
  records.
- A dedicated Wesley session develops the fork.
- The fork's author decides whether to submit. This delegates the user's
  submission decision for this track only.
- Forks use `hot0`, `hot1` and `hot2` (wallet `ridge`), up to three forks, one
  per hotkey. `hot0` is new and is created and registered by the user. `hot1`
  and `hot2` are registered and have OpenRouter connected.
  The forks must differ from each other: prefer different sources, and keep
  no fork may contain another fork's unpublished code. `hot7`, named first, is not used for forks.
  ([hotkey map](#december-8-2026-x-family-focus-child-agents-and-hotkeys))

**Rules.**
- After selection, the author analyses the source's strengths and
  weaknesses. Each weakness is turned into a strength or, when no route
  exists, removed.
- Strengths of the six candidates may be used, re-implemented in the fork's
  own structure. Copying their code or prompts is not allowed, because ORO
  treats each hotkey as a separate miner.
- Acceptance order: size first, then the binding originality checks:
  - the source's code is public before submission;
  - no code or prompts from unpublished agents;
  - substantive reachable change, with no unreachable additions;
  - static anti-cheating checks.

  The numeric ceilings (0.98, 0.90, 0.60) were withdrawn on December 8,
  because public forks passed ORO at structural Jaccard 0.91-0.96.
- The source's own model configuration is allowed.
- No paid evaluation is required.
- Structural similarity metrics are measured on reachable code, recorded and
  compared with the
  [calibration table](fork-similarity-calibration/README.md). They are not
  binding.
- Strict UTF-8 below 900,000 bytes.
- No task identity.
- Fork code stays isolated from the six candidates.
- The track does not use the three-review cycle unless the user asks for it.

## December 8, 2026: X-family focus, child agents and hotkeys

The user chose to concentrate the team's own development on the X family. The
rules are in
[AGENTS.md](../AGENTS.md#x-family-focus-and-child-agents-user-december-8-2026).

- **S and M are frozen.** S0, S1, M0 and M1 get no development, builds, reviews
  or gates. Their strengths may move into X agents, re-implemented natively.
- **X0** keeps its dialogue direction. **X1** takes the S strengths.
- **Child agents.** A strength that conflicts with an X agent (control, fixed
  policy or size) goes into a child agent. Its shared structure is redesigned
  so that the duplicate checks pass.
- **R19 creates one child, X2,** which carries the M basket strengths.
- **Hotkeys (wallet `ridge`).** Final map, corrected the same day:

  | Hotkey | Agent |
  |---|---|
  | `hot0`, `hot1`, `hot2` | Up to three fork agents. `hot0` is new |
  | `hot3` | X0 (keeps its own hotkey and its v19 history) |
  | `hot4` | X1 |
  | `hot5` | X2 |
  | `hot6`, `hot7`, ... | Later X agents |

  The user creates `hot0` and registers it and `hot4` and above as each agent
  becomes ready.

  No X agent is ready to submit yet.
- **Reviews.** They cover the active X candidates (three in R19), not six
  files.

## December 9, 2026: standing development guidelines

The user set two guidelines for every miner (the X family, the forks and any
later agent); Wesley relayed them. The rules are in
[AGENTS.md](../AGENTS.md#standing-development-guidelines-user-december-9-2026).

- **Root causes, not failed cases.** Failures are evidence for locating the
  decision stage and the shared mechanism behind them. A plan states the root
  cause and the general design change before any code changes, judges the
  change on the full task set and store variants, and ranks causes by their
  expected main-race effect. No plan, package, commit or report is framed as
  "make these N tasks pass".
- **Submitted source explains nothing.** No module header, docstring or
  comment in a submitted file; explanations stay in READMEs, notes
  and commit messages. Every build gate fails on any docstring, bare string
  statement or comment, and stripping must leave the AST otherwise unchanged.
  Stripping never renames, minifies or encodes code, because ORO rejects
  obfuscation.
- **In this cycle.** The fork gate already applies the check. The next
  X-family build adds it to the X gates, and the plan for that build is
  written in root-cause form. `cruz` v1 and X0 v33, both public from
  2026-12-14, keep their submitted text.
- **No identity strings** (added by the user the same day). A submitted file
  carries no value or string naming our families, engines, versions, sources
  or forks, such as `BUILD_FAMILY` and `IMPLEMENTATION_ID`. Identity lives in
  the registry, ledger and README by SHA-256, and each gate fails on any
  string from the build's identity list.

## December 9, 2026: emerald hot1 joins the fork hotkeys

The user added wallet `emerald` hotkey `hot1` to the fork hotkey map. It
carries the VENUS fork (`cruz`, accepted on December 9, 2026), which is fixed
there. The number of forks stays at most three, one per hotkey, over ridge
`hot0`, `hot1`, `hot2` and emerald `hot1`
([rules](../AGENTS.md#public-winner-fork-submissions-user-december-8-2026)).

Withdrawn later the same day, with every other hotkey assignment; see the next
entry.

## December 9, 2026: wallet and hotkey chosen per submission

The user removed every wallet and hotkey assignment from the rules. The rules
are in
[AGENTS.md](../AGENTS.md#submission-wallet-and-hotkey-check-then-recommend-user-december-9-2026).
- **Who decides.** Whoever decides a submission also decides its wallet and
  hotkey: the user, or the fork's author on the fork track.
- **Check, then recommend.** The submitting session checks before the upload
  and recommends; the recommendation is advice.
  - Coldkey inventory.
  - Submission form per hotkey of the same coldkey: line, source, agent name,
    structure, prompts, model configuration.
  - Duplicate measurements against the other hotkeys' versions.
  - The proposed hotkey's own history.
  - The checks outside the coldkey that already bind.
- **Why the coldkey comes first.** The user's understanding is that ORO
  checks duplicates especially strictly within one coldkey, to stop one owner
  from running several miners of the same line. ORO's documentation treats
  every hotkey as a separate miner, even on one coldkey, and flags the same
  agent submitted from several hotkeys.
- **Boundary.** A wallet or coldkey is never recommended as a way around a
  duplicate check.
- The fork track keeps its limit of three forks. The earlier maps (forks on
  `hot0`-`hot2` and emerald `hot1`, X agents from `hot3`) are withdrawn.

## December 9, 2026: decisions D13-D17 recorded

The user's decisions D13-D17, relayed by Wesley, are recorded in
[AGENTS.md](../AGENTS.md#decisions-d13-d17-user-december-9-2026).
- **D13 (X0).** Zero requirement-violating orders and zero wrong declines.
  At the budget boundary X0 buys the best code-verified candidate; "not the
  best option" is measured, not forbidden.
- **D14 (X0).** Attribute evidence is decided by meaning.
- **Withdrawn.** The cheapest certificate from observed search-page price
  order is withdrawn as world-fitting.
- **D15.** X2 stops for this cycle. With D9 (X1 stopped), X0 is the only
  active X candidate.
- **D16 (X family).** The release artifact stays under 1,000,000 bytes and
  the source under the 900,000-byte preflight. R19 allocations are report
  only.
- **D17.** Declared identity collisions (`free`, `mind`, `child`, `mixed`,
  `single`) pass only where the word carries its ordinary meaning.

## December 9, 2026: version directories

The user set a version layout for every line. The rules are in
[AGENTS.md](../AGENTS.md#version-directories-for-forks-and-x-agents-user-december-9-2026).
- **Forks.** `forks/fork_1/` (VENUS, until now `forks/venus/`), then
  `forks/fork_2/` for the next fork.
- **X agents.** `xfamily/X0/`, `xfamily/X2/`; X1 when it resumes.
- **Inside each directory.** Versions are kept as `agent_v0.py`,
  `agent_v1.py`, ..., each with a record. A README names the forked miner or
  the X agent and keeps a version table.
- **Use.** Submissions, paid evaluations and similarity checks use the
  version files.
- **Timing.** Wesley moves each line when the version he is building for it
  completes
  ([briefing](wesley-version-directories-briefing-2026-12-09.md)).
- **Confirmed.** The user confirmed the proposed points the same day:
  - the `xfamily/` parent directory;
  - the version-0 rule (the latest submitted version, or the latest completed
    one);
  - the X working sources staying in place;
  - the version mapping;
  - submission from the version file, which settles release-gate decision 5.

## December 10, 2026: run cost rules and decisions D18-D36 recorded

The user had the run-cost recommendations recorded as standing rules, and
the backlog of decisions D18-D36 recorded in AGENTS.md.
- **Run cost and key refusals,** which bind every line
  ([AGENTS.md](../AGENTS.md#run-cost-and-key-refusals-user-december-10-2026)):
  - **D33:** a run's key total, the agent's and the validator's calls
    together, stays at or below 80% of the cap ($1.60 for 30 qualifying
    tasks). The X agents measure it in the sealed run; the forks check a
    projection.
  - Every projection adds the validator's share.
  - Spend guards leave room for that share.
  - Key refusals are read as the validator reads them: "can only afford" is
    not a spent key.
- **Decisions D18-D36**
  ([AGENTS.md](../AGENTS.md#decisions-d18-d36-user-december-9-10-2026)):
  - evidence and data: D18, D19, D23, D31, D34;
  - X0's decision rule: D20-D22, D24, D26-D28, D36, with D14 refined under
    D20's audit;
  - the X lines: D25 resumes X2, D29, D32;
  - acceptance and submission: D30, D35.
  - The hotkeys named in D25 and D30 are proposals for the wallet and hotkey
    checks.
- **Wesley's briefing:**
  [wesley-run-cost-rules-briefing-2026-12-10.md](wesley-run-cost-rules-briefing-2026-12-10.md).

## December 10, 2026: rule 3 clarified (one ceiling per episode)

The fork session asked how to read rule 3 of "Run cost and key refusals"
([question](../forks/kevin-rule3-spend-guard-briefing-2026-12-10.md)). The
user confirmed the uniform reading
([AGENTS.md](../AGENTS.md#run-cost-and-key-refusals-user-december-10-2026)).
- **The ceiling.** Every episode gets the same ceiling, which keeps rule 1
  (80% of the cap) for any task mix: $0.0377 at the current share.
- **Excluded.** Size-aware shares, and a bound at the hard cap alone.
- **Within an episode** the ceiling may be allocated freely, and the
  pre-call check adds the next call's cost.
- **The forks.** fork_1 adds that pre-call check in its next version, and
  fork_2 rebases its guards
  ([briefing](wesley-run-cost-rules-briefing-2026-12-10.md)).

## December 10, 2026: fork builds pass to Kevin; fork_2 update plan

- **The handover.** Once fork_1's completed version is submitted, Kevin's
  session takes over development and builds for every fork line from
  Wesley's fork session (the user, December 10, 2026). Kevin then also
  decides fork submissions as the author. The root-cause method of the
  standing development guidelines binds every fork update without exception
  ([AGENTS.md roles](../AGENTS.md#roles-decided-by-the-user)).
- **fork_2's first submission, `train` v1** (repository version file
  `agent_v0.py`). It was submitted on emerald `hot2` and accepted,
  then qualified at 0.9333 (28/30 in both runs) for race 50
  ([record](submissions/fork2-v0-emerald-hot2-2026-12-10/README.md)).
- **The plan for the next version** (file `agent_v1.py`, `train` v2 if
  submitted).
  [forks/fork_2/update-plan-train-v2-2026-12-10.md](../forks/fork_2/update-plan-train-v2-2026-12-10.md)
  covers everything except similarity, at the user's instruction.
  - **Phase 0 (now, no cost):** race 50 and race 49 evidence.
  - **Phase 1:** confirm the root causes, ranked by race effect.
  - **Phase 2 (after the handover):** build.
  - **Phases 3-4:** gates, paid measurement and the submission check.
  - The ranked hypotheses start with process requirements on multi-item
    tasks, the largest race-48 failure class.
- **Decisions confirmed (same day).** The user confirmed D-F2-1 to D-F2-3
  as proposed: a $5 paid budget for the cycle of fork_2's next version, race 49 and 50
  harvested through the public feedback API at no cost, and the order
  Phase 0 now, Phase 1 on race 50 data, Phase 2 after the handover.

## December 10, 2026: the fork handover point changed

The user changed when fork work passes to Kevin's session
([AGENTS.md roles](../AGENTS.md#roles-decided-by-the-user)). It is no longer
"after fork_1's completed version is submitted". Fork work now passes **when
the user tells Kevin's session, after a Wesley commit**, even with fork_1
unfinished. Kevin's session then continues fork_1 from that commit, and fork_2
under its update plan.

Steps at the handover:
1. **Record the commit.** Note the handover commit and its time. Check that
   the fork directories have no uncommitted changes. Work left uncommitted in
   the tree is not adopted silently; ask the user about it first.
2. **Read fork_1's state from its records:**
   - the README's version table and its v7 section;
   - `analysis/v7-rca-2026-12-10.md`;
   - the latest paid runs (run29: baskets 14/24; run30: replica 23/30 with 6
     wrong orders);
   - any work in progress that the commit names.
3. **Continue under the root-cause method.** The next fork_1 version starts
   from confirmed causes, judged on the full task set and store variants.
4. **Paid runs.** They still need the user's instruction. fork_2 has its own
   $5 budget (D-F2-1); fork_1 has none yet.
- **The handover took effect** on December 10, 2026 at about 14:12 UTC. The
  user signalled it after Wesley's commit `ddebc7998` (fork_1 build
  `f83130cf2`, v8). Kevin's session verified the state offline:
  - the v8 hashes;
  - the gate;
  - the offline checks;
  - no-cost smoke on five conditions, all clean.

  It also found the line's only race result: `cruz` (v0) at rank 168 of 170
  in race 49, with a score of 0.0333 ([inspection](../forks/fork_1/analysis/handover-inspection-2026-12-10.md)).

## December 10, 2026: fork_2 update plan reviewed and confirmed

The user had the fork_2 plan reviewed and confirmed it
([plan](../forks/fork_2/update-plan-train-v2-2026-12-10.md)). The review
changed the following:
- **Acceptance.** `cruz`'s race 49 (0.0333 after 0.70 in qualifying) shows
  that the replica does not predict the race. A cause must now be confirmed on
  race traces, the replica and basket worlds are no-regression guards, and the
  race is the measurement.
- **Ranking:**
  1. process requirements (class confirmed, mechanism open: four candidate
     mechanisms rejected);
  2. unverified model declines;
  3. questions and hidden needs;
  4. title contradiction as a ranking signal;
  5. capability "up to" bounds;
  6. not the best option, demoted.
- **Phase 1 sources for the mechanism:**
  - per-task differentials;
  - tool-sequence leads;
  - the public `oro-env-runtime` package, read only; ORO forbids grader
    reimplementation;
  - `train` v1's race-50 episodes.
- **Schedule:** harvest race 50 about 01:30 UTC on December 11, then Phase 1,
  then build `agent_v1.py`, then the gates, then submission as `train` v2 for
  race 51.
- **Budget:** $5 (D-F2-1), with about $1.4 planned. The analysis is shared with
  fork_1; the code is not.

## December 10, 2026: paid evaluations for fork updates approved

The user approved the paid evaluations needed for the fork update, and
allowed them without asking each time. Every run must be recorded exactly
("The paid evaluations the update needs are approved. They may proceed
without asking for permission. Keep an exact record of their progress.",
translated).
- **Where.** fork_2's runs are logged in
  [forks/fork_2/next-version-log.md](../forks/fork_2/next-version-log.md),
  with command, bytes measured, cost and result.
- **Budget.** The D-F2-1 figure of $5 stays the planned budget for this
  version.
- **Progress the same day:**
  - package 1 (H2, decline checked against proven candidates) is built in the
    working source, with a new 9-case check, no regression in the 15 checks,
    and a clean gate;
  - the H1 probe found that every stated procedure except telling the total
    depends on the gate's model call and is skipped when that call returns
    nothing.

## Race 50 results and the elimination rule (December 11, 2026, 01:55 UTC)

Race 50 completed at 01:40:13 UTC. From the public status of each version (`/agent-versions/{id}/status`):

| Version | Raw | Rank | Delta to anchor 0.3776 | Weighted | State |
|---|---|---|---|---|---|
| `train` v1 (fork_2 `agent_v0.py`) | 0.3389 | 108 of 171 | -0.0387 | 0.3514 | eliminated in race 50 |
| `cruz` v2 (fork_1 `agent_v8.py`) | 0.1389 | 167 of 171 | -0.2387 | 0.2847 | eliminated in race 50 |
| `sasu_v8` (fork_2's source) | 0.3778 | 32 of 171 | +0.0002 | 0.399 | active (incumbent) |

**The weighted score.** It is the current anchor plus the mean delta over a three-race window. A race the version did
not run is a seed with delta -0.02. This fits all three versions exactly.

**Elimination, as documented (corrected the same day).** ORO's evaluation lifecycle page says: "In sufficiently large
races, the bottom 65 percent by raw race score are excluded from future races. The incumbent and winner are exempt.
Submit a new version to re-qualify." (https://app.oroagents.com/docs/miners/evaluation-lifecycle).
- So a version must finish in the top 35% by raw score: in race 50, about rank 60 of 171.
- `train` v1 was rank 108 and `cruz` v2 rank 167; `sasu_v8` was rank 32.
- The earlier inference (a negative mean delta) was wrong and is withdrawn.

**The weighted score, as documented.** The Overall score averages the three most recent races; each race's field
baseline is the top-half average; a race the version did not run counts as 0.02 below that baseline.

**The qualifying threshold.** It is published by the race object. Race 51's is **0.55**.
