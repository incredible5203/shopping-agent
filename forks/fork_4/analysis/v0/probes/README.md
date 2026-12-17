# Hero v0 offline ending probes

Run from this directory in a fresh Python process.

```sh
python3 -IB check.py | diff -u observed.json -
```

The script verifies the SHA-256 of the local fork_4 copy before compiling the verified bytes. It installs an in-memory proxy in the isolated process before loading the agent. All model replies, usage fields, shop actions and shopper replies are scripted. No credentials, real models, practice services or original winner files are used. The assertions capture **v0 behavior**, including known failures. Matching the snapshot means the observations reproduced.

## Four public entry point cases

`agent_main` receives a single mug listing and a request that requires explicit approval. The model adds the mug, then returns three consecutive replies without tool calls to trigger the agent's ending path. The model never requests checkout. The fake shop records attempted actions and accepts any checkout. These cases measure the agent's decision to send the action.

| Case | Observed behavior |
| --- | --- |
| Approval, three steps | The agent asks and checks out after approval. |
| Refusal, three steps | The gate recognizes the refusal. With one step left, the final pass sends checkout. |
| Refusal, ten steps | The gate recognizes the refusal. The next pass reuses the gate reply and sends checkout while steps remain. |
| Gate outage, three steps | Both gate models return HTTP 400. The agent sends checkout without asking. |

The retry and final passes are in agent_v0.py lines 11682–11689 and 11226–11250. The gate returns success after a stop and reads a hold only when the current round has recorded a prior action (16171–16230). The failed episodes show that the agent can lose a refusal even when the model correctly interpreted the shopper's reply.

## Thirteen component cases

These directly initialize a one-line basket and invoke selected ending methods. They isolate conditions that the full request parser and planning loop might otherwise prevent.

- With nine steps left, the retry pass stops on a refusal. The final pass sends checkout after the same refusal. With two steps left, the combined ending path also sends checkout.
- Missing proof, a repeated incomplete step, or model failures permit checkout. One remaining step and the emergency fallback skip the gate entirely.
- When no approval is required, the final pass checks out with one mug held for both a one-mug and a two-mug request. Two units are in stock in both cases.
- With recorded cost seeded to the repository fork ceiling of 0.0489 or the source threshold of 0.072, the gate accepts two synthetic calls at 0.0005 each, bringing the counters to 0.0499 and 0.073. These probes establish no external charge or platform limit.

These fixtures do not estimate occurrence rates, live scores or the effect of any proposed fix.

## Three interview cases

Run `python3 -IB interview.py | diff -u interview.json -`. This independent component test starts after the reply has already been classified. It calls the actual `Heron.settle` and `list_now` chain with one free message left. No model or shop is invoked.

With no new facts and no evidence that the shopper is indifferent, the agent marks both labels used and raises the final width from three to eight, despite its own unclear flag. Explicit indifference gets the same width and labels. A reply marked crowded turns list mode off and leaves both labels unused. These are allowed widths, not counts of properties actually sent in a race.
