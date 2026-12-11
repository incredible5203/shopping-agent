# Public validator update 6b63d70 (v3.0.12): the cost cutoff is on by default

Analysis of December 11, 2026 (16:37 UTC), from Kevin's session, at the user's request.

## What changed

**Pulled.** The upstream checkout `public/oro` was pulled at 16:35 UTC. It moved from `77916de` (v3.0.11, pulled
December 10) to `6b63d70` (v3.0.12, December 11, 08:28 -08:00, #431).

**The change.** One commit changes two lines of `subnet/validator/config.py`: `--cost-cutoff-mode` now defaults to
`on` instead of `shadow`. A validator that sets `COST_CUTOFF_MODE` in its environment keeps its own setting.

**Everything else is unchanged.** No file under `src/agent/` changed. The agent interface, tools, scoring, model
allowlist, sandbox and runtime contract are as in `77916de`.

## What `on` does

The mechanism came with `77916de`, analysed in
[public-validator-77916de-impact-2026-12-10.md](public-validator-77916de-impact-2026-12-10.md).
- **The budget.** It is the run key's `limit_remaining` at the start. The official caps are $2 for qualifying and $5
  for the race.
- **What counts.** The proxy reports every model call's cost, the agent's and the validator's simulated shopper's
  alike. The validator also re-reads the key every 10 s and counts settled spend that no report carried.
- **The stop.** When the counted spend reaches the budget, or any call is refused as a spent key (403 "key limit
  exceeded"; 402 "insufficient credits" or "requires more credits" without "can only afford"):
  - the sandbox stops;
  - new environment calls are refused;
  - only episodes finished before that point are scored.
- **"Can only afford".** That 402 refuses only one call's `max_tokens` and ends nothing.
- **Before this update** the default was `shadow`: it only logged when the cutoff would have fired. Now the stop is
  real on every validator that has not set the mode itself.

## Impact

**The rules.** AGENTS.md's run-cost rules 1-4 (December 10) were written for the cutoff in force, so they need no
change. This update makes their premise the default.

**fork_2 v8** (`train` version 2, in race 51):
- **Rule 3.** The $0.0377 per-episode ceiling with a pre-call check: met.
- **Rule 4.** Key refusals read as the validator reads them (`key_spent`, lines 2165-2196): met.
- **Projection with the validator's share ($0.0067 per task).**
  - Qualifying: 30 × ($0.0137 + $0.0067) = about $0.61 of $1.60 (80% of $2).
  - Race, at the basket cost of run51: 90 × ($0.0177 + $0.0067) = about $2.20 of $4.00 (80% of $5).
  - The worst case, every episode at the ceiling: 90 × ($0.0377 + $0.0067) = $4.00, exactly rule 1's bound.
- **Timing.** v8 qualified at 15:38-15:40 UTC, before the commit (16:28 UTC). Its race-51 runs may meet validators
  with the cutoff on; the projection leaves the margin above.

**Other lines.** Each is bound by the same rules. A line still below rules 3 and 4 now risks a real stop rather than a
log line.
