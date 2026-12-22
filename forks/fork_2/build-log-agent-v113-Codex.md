# Train v113 build review

22 December 2026 in Berlin · [Approved scope](update-plan-agent-v113-Codex-2026-12-22.md) · [Verification](analysis/v113-build/validation-Codex.json) · [Dependency inventory](analysis/v113-build/README.md)

## Delivered behavior

The source and distribution match the approved complete-price candidate `eea1d9a86adfc1dc415c4e09c813b9780918f9272fc17c27900f74eef502e0f7`. The 899,996-byte file has room for three more bytes under the strict ceiling. No paid inference or submission occurred.

| Stage | Bytes | Effect and rollback boundary |
|---|---:|---|
| Numbered v112 | 899,667 | Source, archive and local distribution agreed before installation. |
| Reason factoring | 899,404 | Four immutable messages retain their exact wording, including cancellation and payment refusal. The inverse tree is identical. |
| [Edit veto](agent_v113.py#L2124) | 899,430 | Recognized initial edit restrictions on the unique role block dispatch. The recoverable hold differs from a cancellation when checkout remains possible. |
| [Initial observation](agent_v113.py#L14425) | 899,658 | Check the reserve, shape and read role before observing a prefilled basket. An attempted optional read consumes the chance even if it fails. Existing stale-write refresh remains available. |
| [Purchase evidence](agent_v113.py#L13030) and [quote](agent_v113.py#L13538) | 899,996 | Require a current view, exact lines, quantities, consistent units and a reconciled total. Recover an absent price from the same observed seller row. Leave ordinary reads and all downstream authorizations intact. Roll back the automatic read with this check if either regresses. |

## Results and limitations

[Individual observations](analysis/v113-plan/coverage-Codex.tsv) were reproduced on the selected bytes. The 24 initial edit-only cases went from 28 writes to zero and from ten to twelve correct prefilled purchases. All twelve empty carts avoided payment. Simulated requests went from 204 to 236. The 36 independent controls kept their histories. The 96 view variants had zero edits and zero unsafe payments. Twelve right-basket opportunities still declined. Four- and five-step limits could also force a decline. Three unrecognized phrases still caused six edits.

In the 66 altered seller responses, seven wrong extra-item purchases fell to zero. All 21 complete and verifiable right-basket observations led to purchase. Twelve apparent right-basket cases were held on duplicate lines, pagination or inconsistent discounts. Six legitimate unpriced cases were recovered. The 22 independent multi-line quote controls matched their expected results.

The first reversed product replay raised an aggregate assertion without preserving the case. Its cause could not be established. An unchanged full rerun passed, and the added eight ordered and reversed passes matched every expected pre-dispatch observation and outcome on 2,016 visits. A diagnostic run initially used the legacy v111 expectation for the label `base`. The new checker binds that label to the actual numbered v112 observation. The original product panel still contains 126 unsuitable edits in 252 visits.

The 39,554 store histories, 10,704 chronological cases and 568 protections, three orderings of 8,597 conversations and associated seller tests retained their expected outcomes. The local builder compared 171 peers and the team check covered 189 comparisons. Current checks passed 49/49, including separate checks for 67 duties, 56 holds, 21 pages and nine resources. The legacy groups still gave 3/4, 1/4, 5/7, 15/25 and 38/42 with exit 1 on the last. The 3,080 revisions retain 40 prohibited payments and 64 misses. The 152 compound histories retain 11 prohibited payments and 23 misses. The approval panel retains 84 misses in 376. These remain release blockers.

The [full distribution graph](analysis/v113-build/graph-Codex.json) contains 19,214 bindings and 617 fields. Of 19,187 old bindings, 19,161 matched after alignment and 26 changed position or use. All 27 new scope/name pairs are accounted for. No unresolved method targets were recorded in the indexed graph. Static indexing does not establish that each runtime branch was exercised.
