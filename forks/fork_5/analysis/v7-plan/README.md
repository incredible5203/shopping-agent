# Offline evidence for the fork_5 v6 review

[Decision and rollback](../../update-plan-agent-v7-Codex-2026-12-18.md) · [Initial protocol and additions](protocol.md) · [Prior freeze](../v6/README.md)

The review uses the frozen v6 build. No agent, distribution or version record is written. The provider and store interfaces run locally with generated replies. A decision test and an entrypoint test have different units of observation.

## Reproduction

From `private/oro` with the reviewed v6 checkout, run the following.

```sh
python3 -IB forks/fork_5/analysis/v6/verify.py --full
python3 -IB forks/fork_5/analysis/v7-plan/verify7.py
python3 -IB forks/fork_5/analysis/v7-plan/verify7.py --full
```

The second command checks the artifact pins and the source of the historical actions, evaluates the proposals again from recorded carts, checks every outcome and aggregate, reconstructs historical exposure, reruns the 50 residual cases and reruns the 276 state tests and 20 return-to-product controls. The last command also regenerates the dependencies, peer comparison, archived controls, entrypoints and each proposal arm. It can take several minutes. Use the review commit after a later build changes the working copies. The inventory is the frozen v6 comparison set. An empty local cache needs those peer files available.

[observe7.py](observe7.py) checks hashes and Git objects. [dependencies.json](dependencies.json) maps 1,119 source functions and 512 state names. The static graph includes possible calls. It cannot settle dynamic method dispatch. [trial7.py](trial7.py) derives disposable strings by unique anchors. [comparison.json](comparison.json) and [preserved.json](preserved.json) refer to the same selected string. The implementation phase must use the normal build procedure and audit the then-current peer set.

## Reading the evidence

- [exposure.csv](exposure.csv) and [group counts](exposure.json) use the old v5 actions. `unverified` means the final acknowledged edit came after the last full read. `conflict` is the first positive write whose product failed the requested category's matching predicate. `read_conflict` and `read_alternative` test visibility before that write. `evidence` also requires a prior disclosure for any hidden field. This is a conservative retrospective indicator. A zero event index means absent. The historical action stream is never continued as a changed policy.
- [return.json](return.json) covers the earlier successful edit pattern with one historical and one fresh proposal pair, two reactive drivers and five source variants. [return7.py](return7.py) generates the reads, edits and disclosure afresh. A repeated edit is a new buyer decision. A skipped addition causes its removal to be skipped too.
- [summary.json](summary.json) provides source digests, sample sizes, verdicts, counts and resource totals. [effects.csv](effects.csv) pairs each task and initial proposal across the selected and intermediate paths. Positive deltas in its last four columns mean more contacts, steps, scripted calls or synthetic microdollars than the v6 decision control. `amount` is the cart subtotal, including on declines. [remaining.csv](remaining.csv) gives the observed return location in the trial, tied option count and evidence for every remaining feasible decline. `alias` means the two recorded owners match and `matched` means the candidate has the named property.
- [panel.csv.xz](panel.csv.xz) stores all 30,210 decision runs. Decompress with `xz -dc`. [panel7.py](panel7.py) drives the store through reads, actual cart calls, decision gates and dispatch. It supplies the visible brief, role mapping and field keys. The menu driver follows the returned cursor until exhaustion, then compares every returned identifier in groups of up to four. It uses a fresh required-field question and a fresh approval script. The external generator supplies the initial proposal. The cooperative driver extracts only the identifier in a returned suggestion and submits another edit. The negative drivers either inspect the proposed products alone or repeat the original choice. A blocked order receives a scripted decline. No hidden demand, matching label or judgement is passed to the trial. Menu discovery, planning, discretionary thinking, scheduling and retries are outside this result. Only the scripted gate requests incur a simulated model cost here. The choice driver itself is free.
- [stores.csv](stores.csv) covers all 2,054 real `agent_main` calls in 79 scripted variants per arm. [stores.json.xz](stores.json.xz) retains action arguments, observations, terminal attempts, inputs, contacts and request digests. The first changed request and first changed action are one-based relative to v6. Blank means no change. The two independent opening requests are sorted. Each later model reply is generated from the current input and live store state. No historical response is spliced across a changed input. The world in [stores7.py](stores7.py) uses a separate GBP notebook contract with a single contact and up to eight store steps. The driver accepts, ignores or lacks a suggestion. The first mutation uses its own schema. `open` denotes an unconfirmed terminal attempt and is never counted as a completed order.
- [boundaries.json](boundaries.json) covers 46 cases on six arms. [boundaries7.py](boundaries7.py) invokes the decision gate twice, tests explicit reads both at the root and on lines, and checks prior authority, step and time exclusions. Some cases intentionally end after the gate without asking for a terminal operation. [preserve7.py](preserve7.py) retains the earlier v6 and v5 assertions, including the older supplied-cart test. [verify7.py](verify7.py) has the per-case assertions and aggregate reconciliation.
- For development, `panel7.py` accepts one or more arm names and writes intermediate `part-ARM.csv` files. `stores7.py` writes JSON to standard output. [pack7.py](pack7.py) takes its saved JSON path and combines the complete set of intermediate panel files into the ledgers. Reproduction through the verifier reads the published ledgers without rewriting them.

## Arm key

| Arm | Controlled difference |
| --- | --- |
| v6 | Frozen source, identical input generator and decision driver |
| G | Reject explicit unreliable status on a grouped basket or its lines when exact terms are active |
| W | Verify a matching changed-line acknowledgement with one compatible cart read before the order gate |
| H | Offer a reconsideration when an observed named field contradicts a resolved term |
| J | Separately offer reconsideration when detailed facts exist and a required field is missing |
| R | Retain verified product properties during a strictly matching final price and stock projection |
| U, UR | Trust an acknowledgement without a cart read, alone and with R |
| B | Bypass field replacement for every offer read |
| WV, WL | Reject the edit without naming the candidate or select by price without checking the required value |
| WHRZ | Earlier combination with no timing guard after recovery |

The 16 combinations of W, H, J and R include v6. G is tested independently, with W, with R and with the complete combination. Six additional adverse arms give 26 arms. `GWHJR` is the selected development scope. `WHJR` and `GWHJR` each have two additional groups of 539 conflicting proposals. Every synthetic model call costs 1,000 microdollars. These charges, the clock and the driver behavior cannot estimate provider spend or future race scores.
