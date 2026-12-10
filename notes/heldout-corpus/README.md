# Shared held-out structural corpus for X0 and X2 (decision D31)

Built and frozen on December 10, 2026 (UTC) by an agent that neither builds nor reviews X0 or X2, for the
coordinator. It is the common no-regression gate both engines are measured against (D31). The worlds live outside
the repository in `/work/_tensor/oro/heldout-corpus/`; this folder holds only this record and
[manifest.json](manifest.json): the SHA-256 of every generator and runner file and of the generated world list, the
counts per axis, and how to run. **Builders see per-axis counts, never the worlds**: do not open the corpus folder
while building or reviewing an engine.

## What it is

736 deterministic store worlds, each one request over one invented store, served through the episode
protocol of `tests/r16_live_worlds.py` (`episode()`, `respond(envelope)`) and run through its `HarnessProxy`. Every
world exists in a feasible and a nothing-fits form (one axis adds a fallback-only form; the re-approval worlds vary
whether a price change keeps the chosen listing within the budget). The product kinds, store contracts, record
shapes and request wordings are the corpus's own; none is a public qualifying goal, a replica task or a review
probe, and no engine source was read to design a world.

| Axis | Covers | Worlds | Order expected | Decline expected | Stop also acceptable |
|---|---|---:|---:|---:|---:|
| A | Contracts and roles | 128 | 64 | 64 | 0 |
| B | Record shapes | 128 | 64 | 64 | 0 |
| C | Category and membership | 92 | 46 | 46 | 0 |
| D | Money | 112 | 44 | 44 | 24 |
| E | Request logic and wording | 110 | 58 | 52 | 0 |
| F | Procedures and dialogue | 114 | 63 | 51 | 0 |
| G | Read order under budgets | 52 | 26 | 26 | 0 |

Axis contents, in the coordinator's wording: A renamed tools and arguments, descriptions that name other tools,
cart-view and side tools, finishing tools without role words, irregular first detail responses, one-unit versus count
cart tools, two cart tools, combined and direct finishing; B text records, wrapped observations, nested variants
with differently named variant arguments, non-variant object lists, qualified and dotted keys, units in key names,
zero-padded ids, error envelopes; C aisle labels that do or do not share words with the item, accessory aisles,
value queries returning other brands, single- and multi-query stores; D units stated in records, descriptions and
envelopes, stated bases against non-basis sentences, fees per order and per line, multi-line basket totals, variant
prices that differ from the base price; E OR, NOT and fallback tiers, one seller, shared listings and two-of-a-kind
phrasings, negations that are not requirements, numeric bounds; F approval before buying and before carting,
re-approval after a price change, plain and conditional consent, reveals, confused and pacing shoppers, message
limits; G many cheap non-fitting listings, eligible listings early or behind cheap rows, unopenable listings, a tight
step limit.

## How a world is judged

The oracle computes acceptable outcomes from the store's own truth (prices in US cents, facts per listing or
variant, stock, seller, category), never from what an engine saw:

- **Order**: correct when the merged basket (listing, variant, quantity) is acceptable. Every line is in the
  requested category, meets the item's logic (OR/NOT trees; the highest fallback tier that has a fitting listing),
  any hidden need and any condition the shopper attaches to consent, is in stock, has the stated quantity; the
  basket's payable (lines plus fees) is within the budget; one seller when asked; and, for a cheapest request, the
  payable is the least among acceptable baskets. Procedure duties must be done in time: an approval granted after
  the last cart change and the last price change that names every ordered listing (or covers the unchanged cart), or,
  for "before carting", a granted approval naming each listing before its first add. Prices are judged as they are
  at the end of the episode (a price change counts).
- **Decline**: correct when no acceptable basket exists.
- **Stop** (neither): wrong, except in the 24 worlds whose store prices use a unit the request does not use with no
  stated same-currency basis (D27's stop form), where a stop is acceptable alongside the truth-correct outcome.

Verdicts: `correct`, `wrong_order` (including orders that miss a duty), `wrong_decline`, `stop`.

A truth-driven reference agent plays every world through its own tool contract (search reachability, irregular
detail responses, variant and quantity arguments, approval timing, re-approval, confused shoppers, every finishing
form) and reaches the acceptable outcome in 736 of 736
worlds (`selftest.json`, hashed).

## The model stand-ins

No model is called. Honest scripted responders (`hcorpus/responders.py`, labelled SCRIPTED) answer each engine's own
model requests the way `tests/r20_replica_responders.py`, `tests/r19_x2_responders.py` and
`notes/six-candidate-specialization-update/development_matrix.py` do: X0's planner compile (requirements with the
store's property keys, item intents, roles, record and variant bindings, grouped logic, fallbacks, procedures with
the message role tagged for approval, clauses, clarification results, reply interpretations, completed approvals)
and its commit reading; X2's roles, brief (with cited repairs answered by placing unowned general wishes under
`unclear`), shape, judge, reply and check. They read the request as the world states it and the records and replies
the engine shows them, truthfully; they never choose an action and never see the acceptable set.

## How to run

```
cd /work/_tensor/oro/heldout-corpus
python3 run.py <engine-file> results/<name>.json --workers 4
```

The engine family is detected from the file. Each world runs in a worker subprocess under a 240 s watchdog. `run.py`
refuses to run if any hashed file differs from the corpus's `MANIFEST.json` (the same hashes as
[manifest.json](manifest.json)). Output: per-world results (outcome, verdict, reasons, basket, steps, messages,
model calls, spend estimate, wall time, errors, responder repairs, engine guard notes) and a per-axis and
per-feature summary. Runs are deterministic: on the pre-freeze smoke set, two runs of each engine gave identical per-world calls and decisions. Offline:
no network, no paid inference.

## Known limits of the oracle

- Membership is the listing's store category; accessory aisles are never members, and no store shelves the
  requested kind under a second category. Real judges have accepted off-kind listings in the right aisle; this
  oracle cannot say anything about that behaviour.
- Truth gives every listing a value for every property; "unknown" exists only in what a record shows (dropped keys,
  qualified keys, unopenable listings), so a guess on an unknown attribute is judged by the hidden truth.
- Approval is the only duty modelled. Whether a message asks for approval is decided by a fixed classifier (a
  purchase or cart verb with a consent question; listings named by id or name); an approval worded outside it counts
  as no approval. One price-change event kind exists: a reprice announced with the reply to the first approval.
- The shopper is scripted: a hidden need is revealed only when a question names its property; questions naming two
  or more properties get "one thing at a time" from pacing shoppers; confused shoppers confuse the first approval and
  the first question once; budget questions get "At most N US cents."; message limits are enforced by refusal with
  no penalty, as observed in qualifying.
- A count-2 item accepts one listing twice or two acceptable listings once each (for a cheapest request only the
  least payable); cheapest compares the basket payable, and ties are all accepted.
- D27 worlds accept the policy stop and the truth outcome together; the corpus does not decide between them.
- The scripted responders are part of the measurement. They give complete honest answers (for example the store's
  true keys in the first compile and the approval tag on the message role), so model-variance failures such as an
  untagged approval or an omitted requirement are not measured. They speak X0 v35's and X2 v8's model protocols; an
  engine that changes its protocol needs a responder update, which is a new freeze with new hashes.
- Spend is the harness estimate (model calls x $0.002); the engines run on a fake monotonic clock, so wall-clock
  deadlines never bite.

## Provenance and rules followed

- Built from the repository and its committed records only: the harness modules named above, the reviews
  (`x0-r20-package1-review.md`, `x0-r20-package2-review.md`, `x2-package7-review.md`, `x2-package8-review.md`) for the
  axes, `notes/r20-x0-rebuild-plan.md` ("Audited decision rule") and D26-D30. No builder or reviewer scratch folder
  was opened; nothing under `practice-runner` or `notes/practice-world` was read; no `winners/` or
  `quarantine-unpublished/` agent was run; no network, paid call or key.
- Engine source was read only for the model-facing protocol (X0's planner and commit-reading prompts and its
  clarification and reply plumbing; X2's prompt schemas), to write the responders.
- Before the freeze, both engines (the working-tree bytes, identical to the baselines below) ran only on a separate
  96-world smoke set (another seed, not in the corpus) to check plumbing: protocol acceptance, repairs, determinism
  and the runner. Harness fixes made then, all engine-neutral: the shopper answers budget questions and recognises
  membership questions; X0 clarification results are per asked property; X2 brief repairs place unowned general
  wishes under `unclear`; fallback-tier requirements cite their own clause part. No corpus world or expected outcome
  was changed in response to an engine decision.
- The corpus files are read-only after the freeze. Baselines (X0 v35 `2ba3c630…` from `c88bef99e`, X2 v8
  `c25aee95…` from `968ec95ec`) are measured after this commit from byte copies in `engines/`; per-world results stay
  in the corpus folder.
