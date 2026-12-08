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

The current operator wallet is `ridge`, with single/hot1, multi/hot2 and
mixed/hot3. Older `emerald` examples in the historical CLI guide are preserved
as historical instructions rather than rewritten.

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
