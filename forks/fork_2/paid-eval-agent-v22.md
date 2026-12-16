# Fork 2 v22 paid evaluation · December 16, 2026

This evaluation follows the [December 16 revised plan](update-plan-agent-v22-2026-12-16.md).
The user's instruction to run the paid tests follows the report that both P1
and P2 were outstanding. P1 decides whether Q enters the P2 candidate. Freeze
and submission are separate decisions.

## P1 registration

- 16 runs pair frozen v21 and isolated Q on KP6 and KL6 at seeds 0–3.
  Each run has four baskets and a $0.32 limit.
- One frozen v21 AE run uses seed 0, 30 tasks and a $1.05 limit.
  The planned phase exposure totals $6.17 across 94 episodes.
- Frozen v21 is staged at `8a9f2a9b84e980394b1c07aaea7b01c66a7b7cf0`
  with SHA-256 `68b816451ce4161d27cac5efa0591e669c15eb4d371e5bea4b997fc4ad45dd08`.
  Q is staged on the local isolated ref `fork-2-v22-q-trial` at
  `3bdae908049b042aef442229afa37ccc49c516f4` with SHA-256
  `dfe73fd0ec8ffce3de2fc5e6e96f992d38a85f5929045771cd51ccce08b7a031`.
- The [wave runner](analysis/v22-plan/run_paid_wave.py) starts at most four
  runs concurrently, with one worker in each run. Each case uses the
  established logged replica runner. The wave started at 08:09 UTC.
- The cumulative ledger opened at $40.0311 against $55. The read-only
  preflight reported $99.46 account credit and a $237.37 remaining key
  allowance. No competing local paid runner was observed. Historical
  reservation checks reached $0.267599 for KP6 and $0.244813 for KL6.
  The truncated F AE run observed $0.650862 before its cap refusals, a
  lower bound. Q has no historical paid costs.

The run plan, logs, episode records and world traces are in
`../../../../local-runs/anthony-2026-12-16/v22-paid-P1`. The rule and
small-sample limits in the revised plan govern the paired comparison.
