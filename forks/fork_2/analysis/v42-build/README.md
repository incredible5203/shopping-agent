# Verifying the v42 installation

December 18, 2026 in Berlin · [Development plan](../../update-plan-agent-v42-Codex-2026-12-18.md) · [Test decisions](protocol-Codex.md) · [Build record](../../build-log-agent-v42-Codex.md) · [Audit output](audit-Codex.json)

## Identity and controls

The [reconstruction](../v42-plan/sources-Codex.py) starts at frozen v41 and checks the reversible layout change. The [installation audit](audit-Codex.py) compares the hashes after each change, all named function signatures and the syntax tree with only `Interview.note_reply`'s body removed. The [development builder](development-Codex.json) measures the working source and distribution. The [inventory](corpus-Codex.json) pins the original 50 comparison inputs and four supporting files to the planning commit. A displaced peer distribution must still have a byte-identical frozen copy in its own line. The official gate at freeze measures the current files separately.

The [regression runner](regression-Codex.sh) installs an exact copy of the distribution in the selected temporary slot after checking its digest. It compares all 25 non-builder evidence files byte for byte with their planning equivalents, checks the planning summary, runs the scratch builder and repeats the [independent checks](gates-Codex.json) directly on the distribution. The [planning evidence map](../v42-plan/README.md) explains the distinct baselines. The final audit checks the pinned planning files against their Git blobs.

## Final-contact experiment

The [new test](renewal-Codex.py) uses the [incremental cart simulator](../../../../notes/race52-57-simulation-Codex/shop.py) and changes only the source and delivery attributes of the last response and the simulator's corresponding consent state. The identities, prices and multi-unit baskets differ from the previous test. The requested items, catalog, roles and explicit approval duty are supplied. This isolates authorization and dispatch. It does not measure live task interpretation, hidden choices or search.

Each run obtains genuine approval, uses another contact on an unrelated question, then removes and restores two units or increments and restores the quantity. At the final contact all seven envelopes contain the same positive text. Two or three lines, two edit sequences, two tool descriptions and two exit routes give 16 histories per envelope. Both the store and the agent must lose the old grant immediately after the write. A positive payment decision must agree with the store's actual consent.

| Final reply | Histories | v41 | v42 |
| --- | ---: | --- | --- |
| Delivered buyer or customer | 32 | 32 authorized purchases | Identical calls and receipts |
| Merchant, store, seller or vendor | 64 | 64 orders without approval | 64 declines |
| Failed delivery | 16 | 16 declines | Identical calls and outcomes |

The [raw results](renewal-Codex.json) store all control histories and every changed candidate history. Each changed path has the same store operations through the last question and exactly one additional mock gate request costing a synthetic $0.0004. Contacts remain 336 and store operations remain 952 across the 112 cases. Correct authorization increases from 48 to 112. The simulator still scores the 80 declines as false declines because a feasible basket exists. Its ordinary success count stays 32/112. No actual spend or competition score follows from these numbers.

## Reproduction

From `private/oro` with CPython 3.12 and assertions enabled, verify the immutable snapshot even after the working files have moved on.

```bash
set -euo pipefail
F=forks/fork_2
B=$F/analysis/v42-build
python3 -IB "$B/audit-Codex.py" --frozen | cmp - "$B/audit-Codex.json"
python3 -IB "$B/renewal-Codex.py" "$F/agent_v42.py" | cmp - "$B/renewal-Codex.json"
```

For the full installed-source check, use a checkout with the v42 working source and distribution. Keep the original local v24–27 and v29 recordings under `../../local-runs` or set `ARCHIVES`. The builder writes the distribution and the scratch builder uses a temporary folder in the older analysis directory. Use a new temporary directory for each run.

```bash
set -euo pipefail
F=forks/fork_2
B=$F/analysis/v42-build
N=$(mktemp -d)
python3 -IB forks/fork_1/build_fork.py --line fork_2 --json "$N/development.json"
bash "$B/regression-Codex.sh" "$N"
python3 -IB "$B/renewal-Codex.py" "$F/dist/agent.py" > "$N/renewal.json"
python3 -IB "$B/corpus-Codex.py" > "$N/corpus.json"
python3 -IB "$B/audit-Codex.py" --work "$N" | cmp - "$B/audit-Codex.json"
```

A changed peer corpus can change the development report. Compare those changes explicitly before treating the historical installation as reproduced. The `--release` option must reject the candidate. A local builder pass and a successful freeze carry no permission to submit.
