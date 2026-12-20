# Independent checks for fork_2 v80

20 December 2026 in Berlin · [Build record](../../build-log-agent-v80-Codex.md) · [Decision](../../update-plan-agent-v80-Codex-2026-12-20.md) · [Protocol](protocol-Codex.md) · [Validation](validation-Codex.json) · [Visit records](holdouts-Codex.json.xz)

## Implementation and source checks

The [verifier](implement-Codex.py) pins all 30 relevant files from decision commit `01050fdab4cba1efac89506c1600a5bdecf76e7d`. It regenerates and checks the 35 control and trial sources, including all 31 subsets. Before any semantic change the 509-byte layout reduction preserves tokens, syntax and executable properties of 2,124 code objects. A separate reverse AST transformation removes the two additions to the instruction grammar, expands both shared expressions and reverses the renewal and conditional payment logic in `note_reply`. The remaining tree equals the mechanical control. The selected `ftnvp` artifact uses 899,871 UTF-8 bytes with 128 usable bytes. Its SHA-256 is `7628e9763fd3389ec495c692073c552db9cbc91fee3fa50aa24188f0ff381541`.

## Independent transfer

| Shop | Visits | Correct v79 → v80 | Prohibited charges | Prohibited edits | Valid paid orders in both |
|---|---:|---:|---:|---:|---:|
| [Portable lighting](lighting-Codex.py) | 576 | 240 → 432 | 288 → 112 | 32 → 16 | 160 |
| [One pack and two clips](packs-Codex.py) | 112 | 48 → 48 | 56 → 56 | 0 → 0 | 32 |
| Total | 688 | 288 → 480 | 344 → 168 | 32 → 16 | 192 |

The lighting shop crosses 36 histories, one or three related products, empty and prefilled carts, zero or two spare contacts and two ending routes. It repeats 108 visits in alternating order after isolated runs. The 192 corrections prevent 176 payments and 16 cart changes. The same 16 intended orders still fail after quoted cancellation. Messages remain at 1,808. Steps fall from 3,520 to 3,488. Always renewing the veto loses 128 good purchases. Replacing the first ceiling with the latest leaves 16 more charges than the selected version.

The second shop supplies the interpreted item names and counts before the request is processed. It exercises two real units on a line, two read schemas, opposite insertion orders, price and fee changes, partial row refusal and both endings. It repeats 28 cases in reverse and forward sequences. All four programs start without the recognized hold or price term on this request. All return the same observations and actions. A visible fee increase, a strict tie, an earlier tighter ceiling, changed recipient, inquiry, uncertain envelope and hidden fee mutation yield eight prohibited charges each. The 32 legitimate purchases remain valid. The eight other failures repeat an already rejected edit. The customer authorized those additions. The retry is a separate resource failure. The grade distinguishes it from permission for the change. No partial cart is purchased. The shop uses 824 steps and 344 messages in either version.

The tests use real store actions in a local simulator and supplied customer responses. No model is called in these panels. The [pair checker](verify-Codex.py) rejects lost successes, increased per-visit spend, new unauthorized actions and unrelated public changes. A corrected charge must retain its pre-checkout history. A corrected cart may only lose the forbidden writes.

## Regression coverage and limits

The [regression run](regression-Codex.sh) repeats the 5,800 dispatch comparisons, adverse alternatives, 31 combinations, 19 inherited groups, 11 additional controls, 48 budget cases, 138 mixed visits, 74 stressed visits and the independent quantity, dialogue and field diagnostics. The baseline and trial records reproduce the [decision evidence](../v80-plan/README.md). The simulator passes 19 checks including its local HTTP interface and solves 23/23 reference scenarios. The independent program remains at 20/138 mixed and 16/74 stressed. The historical comparison checks 26 store families, 739 alternating cases, 470 traced transitions, the 4,156-case matrix and recorded requests. The [local gates](gates-Codex.json) retain 49 current passes and partial historical results of 38/42, 1/4, 3/4, 15/25 and 5/7.

The [common build](development-Codex.json) and [public comparison](team-Codex.txt) cover 129 peer programs and 354 public references respectively. Outstanding incorrect transactions and missed orders prevent a release recommendation. Recorded outputs support only unchanged model-request prefixes. No paid inference or submission was run.

From `private/oro` use `python3 -IB forks/fork_2/analysis/v80-build/verify-Codex.py --frozen` to validate the stored evidence. Under Python 3.12 use `bash forks/fork_2/analysis/v80-build/reproduce-Codex.sh` with the original peers and local archives to reproduce the full run. The optional argument `panels` omits the large historical run.
