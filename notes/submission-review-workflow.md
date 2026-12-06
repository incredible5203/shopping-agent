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
4. Anthony implements the user's finalized plan, then builds and validates the
   resulting exact bytes. Keep the approved plan revision linked to the source,
   build manifest and acceptance records. Record any newly discovered issue or
   proposed scope change for the user's planning decision.
5. Freeze the resulting latest build for the next three-review cycle. Preserve
   the six distinct native policies, designated baselines, original controls,
   approved inference/budget policies and source-size requirements.

Anthony's reviewer and implementer roles are recorded separately. Do not claim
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
   plan; Anthony implements/builds/validates it through the same cycle.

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
