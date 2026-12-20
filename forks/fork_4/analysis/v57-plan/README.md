# fork_4 v57 study after the v56 freeze

December 20, 2026 · [Decision and dependency analysis](../../update-plan-agent-v57-2026-12-20.md) · [Frozen control](../../agent_v56.py) · [Reproduction](replay.md) · [Verified manifest](out/verified.json)

The working line stays at v56. The selected disposable candidate N uses a narrowly verified payment prohibition only to suppress later requests. The [capacity record](out/capacity.json) pins the archive, build and 13 alternatives. N is 899,892 bytes with SHA-256 `e909ab4ddad64d07815e36b8f8a77dd3ced845a6ac191feaa4428d9ce34f191e`. No plan candidate was copied into the working agent or frozen.

## Reading the evidence

- Start with [world coverage](out/coverage.json), [paired histories](out/history-N.json), [edit chronology](out/timeline.json) and the [cross-check by task](out/join.json). The latter separates original requests from alternate grouped submissions of the same history. It measures the successes exposed by early, late and removal-based interventions.
- [Payment](out/payment-N.json), [warnings](out/warnings-N.json), [seller](out/seller-N.json) and [boundary](out/limits-N.json) store actual simulated calls. Their four sets overlap. Compare with [v56 payment](out/payment-base.json), [warning](out/warnings-base.json), [seller](../v56-build/out/seller-source.json) and [boundary](out/limits-base.json) controls. Stopping a prohibited repeat leaves an unresolved episode. [Missing step failure](out/payment-U-fault.json) is the adverse U result.
- [Ordinal baseline](out/ordinal-control.json), [N](out/ordinal-N.json), [narrow clock and fee combination](out/ordinal-pair.json) and [keyword failure](out/ordinal-word.json) use a refusing transport. Only the baseline and N are unmodified program runs. The other returns are intercepted for diagnosis. Wrong ordinals are recorded before the mock rejects them and are excluded from accepted repeats.
- [Paired receipt evidence](out/twins-N.json), [unseen baskets](out/baskets-N.json), [preflight](out/preflight.json) and [interruption sequences](out/sequence.json) explain why a new recovery write is deferred. [Commit-specific controls](out/controls-N.json), [retained observations](out/jobs-N.json), [three resource runs](out/timing.json) and [public comparison](out/scan-N.json) constrain the selected candidate.

For an offline check, run the first two shell blocks together from the private repository root. They verify the recorded files without consulting the network or creating a version. The other blocks rebuild the study in order using the local historic data. These are development results. No paid run, sealed qualifying, wallet access, registration or submission.
