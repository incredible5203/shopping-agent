# Private ORO miner development

All miner development for this workspace belongs in `private/oro`. Keep
`public/oro` as the upstream reference checkout. Winner records, unmodified
downloaded source, metadata, checksums and competition analyses belong in
`private/oro/winners`.

The miner must initially inspect a few relevant products and infer the nature
of the simulated store from those observations. Use that provisional profile
to steer search, product inspection, question selection and comparison. Keep
per-category evidence, a mixed/unknown outcome, confidence and a way to revise
the profile. Product IDs, seller names, world IDs and common metadata are not
domain evidence. A profile prioritizes actions; it never creates shopper
requirements or proves product eligibility.

Profiling must respect each world's supplied tool schemas, explicit shopper
requirements, question budget, step limit, procedural duties and finishing
reserve. Do not spend required approval messages or ending steps on optional
probes. Search behavior must come from compatible observed queries/results,
with pagination and uncertainty retained.

Use the December 3 REIGN audit in `winners/notes/2026-12-03-REIGN.md` and the
implementation rationale in `notes/store-strategy.md` as development inputs.
Do not execute the archived agents to inspect them. Preserve their original
bytes so recorded SHA-256 checksums remain meaningful.

Validate miner changes with the private offline tests and archive changes with
`python3 winners/verify_archive.py`. A passing offline test is not a measured
race score; record live/practice evaluation evidence separately.

## Current submission families

Build the three self-contained submission candidates with
`python3 prepare_miners.py`; their exact source provenance, hashes and byte
counts are in `miners/registry.json`. Their functional basis and conflict
analysis are in `notes/strategy-families-ko.md`. Shared code lives in
`profile_support.py`, `strategy_engine.py` and `mining_runtime.py`.
`agent.py` is the earlier regression baseline, not the current submission file.
Its fixed domain routes must not enter the new candidates.

Never install a fixed lookup mapping product kinds to properties, units,
questions or answers. Infer provisional labels from observed products and
retain the evidence fields and unknown/mixed states. Derive field names,
constraints, priorities, conversions and procedures from the current input
and actual observations. Do not select strategies using race IDs, validator
identity, competition phases or calendar time. Each artifact has one fixed
functional policy; branches use current shopper and store evidence.

Hard requirements, optimization objectives and procedural duties must remain
separate. No warning count, deadline fallback or sampled store profile may
relax a hard constraint. Every terminal path must use the common cart and
procedure gates. Quantity, requirement or relevant evidence changes invalidate
repeatable approval; older observations must not clear stale state.

Enforce a strict UTF-8 source size below 900,000 bytes before packaging. Do not
use compression, encoding, exec/eval or dead padding to fit. Rebuild after any
shared-source change, then run `python3 verify_strategy_delivery.py`. Its
local checks do not certify server acceptance or race performance.
