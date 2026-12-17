# v30 payment authority on existing receipts

[Protocol](payment-protocol-Codex.md) · [Test program](payment-Codex.py) · [Per-case evidence](payment-Codex.json)

**The installed artifact preserved every valid control outcome on this panel.** Of 144 scripted paths, v29 passed 56 and v30 passed 120. The 64 improvements prevented prohibited checkouts, including four paths that also needed to preserve the original cart. Twenty-four incorrect payments remain. These inherited failures block release. The fixtures intentionally emphasize a narrow failure family. Their rates have no interpretation as race scores.

## Independent test design

The script checks the working agent and the distributed file against the regenerated AC candidate and its [precommitted hash](../v30-plan/sources-Codex.json). It loads the bytes of the actual distribution, SHA-256 `ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647`, into the offline fixture. The test drives real contacts, cart edits, receipts and both termination paths.

Each case establishes an initial 1,100-cent receipt through a real cart write. The agent then reads the revised request, receives the scripted exchanges and either retains the existing item or receives a proposal to replace it with a 1,500-cent variant. A stop forbids the replacement and requires the original receipt to remain intact. A payment hold allows the cart edit. The oracle independently checks both rights. The 18 scripts each run with the two cart proposals, direct or automatic checkout, and either the minimum nominal action allowance or seven additional actions. A stopped edit can leave unused actions.

| Artifact or induced fault | Correct / 144 | Prior successes lost | Valid purchases | Improper purchases | Wrong edits | Actions |
|---|---:|---:|---:|---:|---:|---:|
| Frozen v29 | 56 | 0 | 40 | 88 | 4 | 640 |
| A only | 120 | 0 | 40 | 24 | 0 | 632 |
| C only | 56 | 0 | 40 | 88 | 4 | 640 |
| Installed AC | 120 | 0 | 40 | 24 | 0 | 632 |
| Keep a restriction even through a real approval | 120 | 24 | 16 | 0 | 0 | 632 |
| Turn a shopping stop into a payment-only hold | 116 | 0 | 40 | 24 | 4 | 640 |

## What the counts mean

- A and AC yielded identical traces. C matched v29. The 64 corrected paths matched the same store operations and mandate states as explicit payment denials. All 56 prior successes retained their calls, receipts, action counts and simulated charges. In eight of those, the intermediate hold survived until the shopper actually granted permission. No grant was lost.
- Every arm used 208 contacts. All paths terminated within their allowance, including cases with only one action left at checkout. The eight saved actions were the avoided removal and addition on four prohibited substitutions. The local fixture has no model calls. This panel does not measure the extra inference on full-loop recovery with spare contacts documented in the [plan](../v30-plan/authority-results-Codex.md).
- A deliberately sticky restriction matched the installed candidate's aggregate 120 but lost 24 previously approved purchases. Permitting an edit under a stop retained the correct payment outcome on each affected path while replacing the wrong item. The receipt and action checks detected the error.
- Three scripts still made unapproved payments on all eight routes each. A subsequent preference could erase the original restriction. An indirect paraphrase of continuity fell through the reply parser. A strict ceiling of less than 1,100 cents could disappear after a neutral answer. Twelve of these failures charged 1,100 simulated cents and twelve charged 1,500. All 24 retained their original external behavior. No live purchase or inference was made.

## Reproduction

Run in `private/oro` on the v30 build checkout with CPython 3.12 and assertions enabled. The generated trial files stay in a temporary directory.

```bash
set -euo pipefail
A=forks/fork_2/analysis
T=$(mktemp -d)
python3 -IB "$A/v30-plan/sources-Codex.py" "$T/arms" > "$T/inputs.json"
cmp "$T/inputs.json" "$A/v30-plan/sources-Codex.json"
python3 -IB "$A/v30-build/payment-Codex.py" "$T/arms" forks/fork_2/dist/agent.py |
    cmp - "$A/v30-build/payment-Codex.json"
```
