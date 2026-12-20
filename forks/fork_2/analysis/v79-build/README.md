# Independent checks for fork_2 v79

20 December 2026 in Berlin · [Build record](../../build-log-agent-v79-Codex.md) · [Protocol](protocol-Codex.md) · [Validation](validation-Codex.json) · [Per-visit evidence](holdouts-Codex.json.xz)

## What was implemented

The approved [source generator](../v79-plan/trials-Codex.py) starts with frozen v78. The selected `nrac` combination uses 899,945 bytes and leaves 54 usable bytes. Its SHA-256 is `efa71a6e4a74f024d9eed983ea480ab9bba27464f82102ea9ae2f5d6236cc825`. The [implementation check](implement-Codex.py) pins 38 input files at the decision commit. It verifies all generated candidates and the mechanical proof covering the tokens, syntax tree and executable properties of 2,124 code objects. It reverses only the permission wording, two history predicates, saved term and renewal branch in the selected AST. The resulting tree must equal the layout control.

## New transfer checks

| Test | Correct v78 → v79 | Prohibited charges | Unauthorized edits | Valid paid orders in both |
|---|---:|---:|---:|---:|
| [Music shop](music-Codex.py), 512 visits | 200 → 320 | 272 → 160 | 24 → 16 | 112 |
| [Receipt and fee changes](receipts-Codex.py), 96 visits | 56 → 80 | 40 → 16 | 0 → 0 | 40 |

The shop crosses 32 distinct histories with a whistle or a three-item set, empty or prefilled basket, two ending routes and zero or two spare contacts. It repeats 96 visits per source in alternating order after the isolated runs. The accepted changes prevent 112 payments and eight edits. Sixteen valid purchases still fail after a quoted cancellation. Messages remain at 1,632 and steps fall from 3,152 to 3,136. The rejected persistent veto loses 80 legitimate purchases while improving its aggregate count. Unconditionally restoring the old ceiling loses 32 valid withdrawals or replacements.

The second study reads actual basket observations with two different names for totals, quantity, line and price fields. It varies the charge by one cent, changes the basket without changing its total, changes the recipient, requires renewed consent and tests real waivers. A strict comparison is injected as an internal term before the dialogue to isolate its lifetime. This intervention does not measure recognition of strict language. All 24 recovered cases involve a visible increase or equality with a strict boundary. Eight charges after a price change following the last observation and eight after a recipient amendment with a new approval request remain. The two versions use 304 contacts and 696 steps each. The persistent veto loses all 40 valid orders. Blanket restoration loses eight waived limits.

These checks run deterministic supplier actions and enforce the external buyer requirements. They use no model calls. The [verifier](verify-Codex.py) requires a declined checkout with the same prior store calls, items and resources for each prevented payment. For prevented writes it permits only deletion of the prohibited write calls and checks the final cart and step count. It rejects any new error, lost success, added step, contact, model call or cost.

## Retained controls

The [reproduction](regression-Codex.sh) repeats the 1,528 visits and the six earlier panels of 2,720. The first group retains all 456 legitimate purchases and prevents 404 charges and 20 edits. The second retains 688 legitimate purchases and prevents 144 charges. All 24 unauthorized edits in the second group remain. The 19 inherited groups, 11 earlier controls, coupled question cases, 64 timing histories and both adverse programs are checked against the prior records. The mixed and stressed outcomes remain 20/138 and 16/74. The simulator passes 19 tests including local HTTP and its reference solution completes 23/23 tasks.

The full checks compare the 26 store families, 739 alternating visits, earlier dialogues, 470 remapped trace positions, the 4,156-case historical matrix and recorded requests. The [gate results](gates-Codex.json) retain 49 current passes and partial historical results of 38/42, 1/4, 3/4, 15/25 and 5/7. The [build report](development-Codex.json) covers 127 peers. The [public comparison](team-Codex.txt) covers 354 references. These checks cover source provenance and similarity. No paid inference, qualification measurement or submission occurred.

From `private/oro` run `python3 -IB forks/fork_2/analysis/v79-build/verify-Codex.py --frozen` to validate the artifact and stored outcomes. Run `bash forks/fork_2/analysis/v79-build/reproduce-Codex.sh` under Python 3.12 with the same peer inventory and local archives to reproduce the full run. The optional argument `panels` omits the large historical run.
