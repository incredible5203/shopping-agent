# Fork 2 v37 development build

December 18, 2026 in Berlin · [Approved plan](update-plan-agent-v37-Codex-2026-12-18.md) · [Verification](analysis/v37-build/README.md) · [Official build report](analysis/v37-build/build-Codex.json)

**Installed for further evaluation. Submission remains blocked by unauthorized payments and cart operations.** [Frozen v36](freeze-agent-v36-Codex-2026-12-18.md) at `2b6418f7a` remains the immutable fallback. No v37 freeze, paid evaluation, registration or submission was performed.

## Source and build

The [generator](analysis/v36-residual/final-Codex.py) from `fcebe9f06` reproduced every pin in its [manifest](analysis/v36-residual/final-Codex.json). The selected `absc` source, [working agent](agent.py) and [repository distribution](dist/agent.py) are identical at 898,940 bytes, SHA-256 `5712d5125cf766a238f999954f699a75b87fe45d6af5124be80db79d11ce7922`. The strict limit permits 1,059 additional bytes.

The reversible layout pass removed 4,320 spaces on 1,073 lines, preserving token values, the syntax tree and 2,095 executable blocks. The four behavioral changes add 3,344 bytes, for a net reduction of 976 bytes. All 1,282 signatures are unchanged. The syntax tree outside the four named method bodies matches the original. The official `python3 -IB forks/fork_1/build_fork.py --line fork_2` build passed 38 comparisons. Its report matches the isolated build except for the artifact path.

## Installed changes

* **A and B together.** [Request.read_budget](agent.py#L2498) separates recognized vetoes and adjacent preferences from conditional price clauses. [Request.read_request](agent.py#L3192) carries forward the resulting hold without replacing a stronger scope. [Interview.note_reply](agent.py#L8740) distinguishes a permission to pay, a ceiling withdrawal, a replacement condition and an unrelated answer when there is a live term outside a stock or price event. The existing price units, fee calculation, buyer budget and final review stay in force.
* **S.** On a [linked event](agent.py#L8693), the single-unit partial grant permits the requested preparation while retaining a payment hold. The change excludes cancelled orders. It introduces no extra store read or automatic adoption of a changed product.
* **C.** [Interview.offer_choices](agent.py#L8020) restores the prior authority and term for additional displayed physical materials and explicit property names with a single fresh owner. The [compound reply reader](agent.py#L8734) accepts up to five preference words before the existing personal-payment restriction. Historic or optional answer assignment remains outside this change.

Model selection, prompts, spend guards, store dispatch and merchant interfaces are unchanged. The [rejected cart diagnostic](analysis/v36-residual/amount-results-Codex.md) is absent from both installed copies.

## Results and limitations

All 24 repeated reports including the source manifest match the approved records byte for byte. The 4,156-path comparison improved from 3,177 to 3,519 correct. The 842 focused cases improved from 586 to 806. Across the shops first used to verify v36 the result is 614/639, with nine unauthorized payments and five affected edit paths. These sets overlap.

[Additional build controls](analysis/v37-build/README.md) improved from 342 to 564 correct paths out of 598 while preserving 255 approved orders. Thirty payment violations and nine edit paths remain, including five paths with both. Corrected paths can consume more inference work. No changed successful public trace or new violation was observed on the measured comparisons. The test corpus cannot establish a live score, actual billing or safety on untested language.
