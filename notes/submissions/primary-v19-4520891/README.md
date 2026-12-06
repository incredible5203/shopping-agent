# Ridge primary v19 submission record

The user supplied three successful CLI admission receipts on December 6, 2026.
This is an operational ledger, separate from Anthony's in-progress R15 release
validation. [Machine-readable evidence](ledger.json) preserves the exact UUIDs,
reported public hotkey addresses, receipt byte counts and next-submit times.

| Family/slot | Wallet/hotkey | Agent | Submitted version UUID | Reported bytes | Next allowed at, UTC |
|---|---|---|---|---:|---|
| Single S0 v19 | ridge/hot1, user-reported UID99 | free | `06b15a8d-a3e6-7b9b-8000-30a38726712f` |402632|2026-12-07 12:26:36|
| Multi M0 v19 | ridge/hot2 | win | `06b15a8f-5d86-7c97-8000-1191fc298807` |418296|2026-12-07 12:27:04|
| Mixed X0 v19 | ridge/hot3 | mind | `06b15a90-6e9f-76a1-8000-a4a644aeddb0` |562631|2026-12-07 12:27:21|

Each supplied receipt says `ACCEPTED`, OpenRouter connected/default, and
`Agent submitted successfully`. Admission does not establish qualification,
race selection or score. Actual submission timestamps were not supplied;
they are not inferred from UUIDs or cooldown times. Hot2/hot3 UIDs remain unknown.

## Exact local provenance

At the recorded observation time, all three primary artifacts equal their
implementation source and immutable Git artifact at
`452089163f19fa14ab5908fdff54bccdbc550e28`.
The primary build was committed at
`499c50b4d08fa46cc459d61640a5528ee170cf08`; the six-file manifest at
`4520891` binds that source input. Local byte lengths equal the receipt lengths.

| Slot | Artifact | SHA-256 of locally verified candidate |
|---|---|---|
| S0 | [single agent.py](../../../miners/01_single_precision/agent.py) |`05d0da80be7d67033d30c30a3202892c755c4b1fdcd7cf53f0aa818a7bcea3b5`|
| M0 | [multi agent.py](../../../miners/02_multi_optimizer/agent.py) |`b84e1d7dc3e2613e4ce1ea392cf147c0aa4d0478d93f539e2178e80989419abc`|
| X0 | [mixed agent.py](../../../miners/03_mixed_adaptive/agent.py) |`d8087fdaff96f9fc23d2fde31adf13d05ca0db416edbb9fad4020d7383f3ccf7`|

These live filesystem links may later point at newer builds; the Git commit
and hashes identify this recorded candidate permanently. The UUID-to-file
association is user-reported. Matching length is not cryptographic proof of
the uploaded server bytes; no actual server source/hash or submission-time
payload witness was retrieved. No API key or wallet secret is recorded.

## Status and follow-up

The [initial read-only lookup](initial-status-lookup.json) could not retrieve
the three public statuses: the web tool could not access the endpoints and
local HTTPS failed at DNS resolution. This is a lookup infrastructure limit,
not evidence that any miner failed. No live evaluation result, pin or race
selection has been independently verified by this record.

Future raw results should be saved as new observations under their exact UUID,
phase/run and observed UTC time. Keep this initial ledger and the operator's
receipts unchanged. Follow the
[user-owned review/build/results workflow](../../submission-review-workflow.md)
to combine each submitted-version finding with the then-latest reviews and
plan before Anthony's next implementation.

Only the three primary `agent.py` files were reported submitted. The three
independent v17 `agent_v1.py` alternatives remain separate review/development
candidates; no live score is attributed to them here.
