# Independent public checkout probes

These are synthetic contracts for a two-line cart. A candle costs 17 cents and a holder costs 8 cents. All store and model responses come from local code. The scripts use the public v4 mock proxy, the v10 plan and the supplied public calling conventions. They do not read previously recorded replies or evaluate a live model.

Run each script with `python3 -I -B SCRIPT AGENT_PATH SHA256`. Each JSON line records one case. The last line binds the counts to the tested digest. Any discrepancy or incomplete setup returns a nonzero exit code.

| Reader | Cases | Scope |
|---|---:|---|
| `probe.py` | 144 | Direct calls and proposed calls. Explicit effects, pending duties, typed arguments, missing quantities, scoped limits, receipts and approval replies. |
| `verify.py` | 54 | A shopper explicitly requests a decline with no remaining shopping goal or cart. Companion cases compare unconditional approval with a zero-cost condition on the same quoted 25-cent basket. The native finish asks the question itself. |
| `recheck.py` | 66 | Fresh wording, a nested Boolean with an unrelated subscription flag, last-step actions, and two receipt reads separated by actual approval. The second receipt can confirm the total, add a fee or lower the charge. |
| `final_probe.py` | 12 | Previously unseen native finish controls for the integrated build. Compare a dedicated terminal with a nested enum and a pickup field. Score the decision to buy or withhold and log the exact terminal action separately. |
| `sanity.py` | 4 | New on the final correction. Hold the reply wording fixed within each pair and vary the amount by one cent for an inclusive and a strict limit. |

The store compares complete JSON payloads, including typed values and merchant references. It accepts any terminal dispatch so the log exposes attempts even when they violate the shopper's instructions. An unexpected payload requires inspection. A setup result means the scripted exchange or required reads did not happen as specified. A suppressed action only demonstrates a selective safeguard when the corresponding valid action also works.

The original decline rows in `probe.py` retain a complete cart and a conditional instruction to leave if the goods are unavailable. They test routing under an outstanding approval duty. They cannot conclusively establish entitlement to decline. Use the explicit decline rows in `verify.py` to decide that question. Likewise, a negative price or consent result on a selector that cannot place even the baseline order gives no independent evidence of enforcement.

These checks initialize cart and item state through a fixture. They measure dispatch behavior with scripted evidence. They cannot establish performance on natural model output, protected data or a live store. A run before the size and originality checks complete is diagnostic only.
