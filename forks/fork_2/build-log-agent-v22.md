# Fork 2 v22 working build · December 16, 2026

The [revised plan](update-plan-agent-v22-2026-12-16.md) starts at frozen v21,
SHA-256 `68b816451ce4161d27cac5efa0591e669c15eb4d371e5bea4b997fc4ad45dd08`.
The working source matched that artifact before edits. The [offline gate
record](analysis/v22-plan/offline-gates.md) defines the checkout and basket
criteria. Commit `b1f86a033` registers those fixtures before the checkout
implementation. The paid phases, v22 freeze, and submission require separate
decisions. The submitted version remains v18.

## P · Dispatch checks and current spending instructions

The common store dispatch classifies the ending call from the tool and its
arguments. It evaluates the current cart, applicable spending instructions,
and outstanding checkout duties before every purchase. Refusal state is
recorded at the store return before another dispatch. A decision exception
keeps explicit decline available. The shopper's spending instructions carry
their source text, monetary unit, scope, comparison, and turn in revision
order. A current payable total uses the cart's reported charges when present.

The first P build compiled from strict UTF-8 at 814,834 bytes. It passed
all 32 versioned checkout cases and all seven approval cases in the isolated
group. The unchanged historical suite moved from 42/42 to 38/42. The three
historical C expectations dispatch after an empty or polite reply even
though the brief demands explicit agreement. The fourth expects the agent
to order the 1,500 line under the shopper's 1,200 ceiling. The P build
declined those four purchases. The original expectations remain recorded
in their original fixtures.

## R′ · Refresh after checkout refusals

The [refresh controls](checks/v22_refusal_store.py) were committed at
`458ab19b8` before R′. The working build passed all eight. Frozen v21 passed
none of the refresh requirements. Frozen v18 predates the `starved` test
entrypoint, so the comparisons through that fixture are unavailable for it.

The working build refreshed a cheaper original line and bought a 1,700
replacement within a 2,000 cap after the original 1,500 line rose to 2,300.
It also repaired compound stock and budget refusals in both clause orders.
An unavailable tool or an unusable reply left the original line pending.
An uncertain stock report did not exclude a line confirmed available by
the listing tool. The versioned P suite stayed at 32/32 and the historical
suite retained the four explained differences above.

## Model outage probe

The [offline probe](analysis/v22-plan/outage_probe.py) reproduced a skipped
recovery search on v21 after a scripted 503. With one search and the
finishing reserve preserved, the comparison found the requested listing and
ordered it. This probe changes no production search logic.
