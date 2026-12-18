# Verifying the v43 installation

December 18, 2026 in Berlin · [Decision](../../update-plan-agent-v43-Codex-2026-12-18.md) · [Build record](../../build-log-agent-v43-Codex.md) · [Audit output](audit-Codex.json)

## Scope and preconditions

The [source generator](../v43-plan/sources-Codex.py) checks the source, distribution and version file at the v42 freeze. It reconstructs all partial variants. The [installation audit](audit-Codex.py) reconstructs each selected prefix and compares all named signatures and the syntax tree outside `Interview.note_reply`. The [development builder](development-Codex.json) and separate scratch builder must accept exactly the selected bytes. The [inventory check](corpus-Codex.py) locates every original comparison input and four supporting files by Git blob. If another line has moved its distribution, a frozen copy of those bytes in the same line must cover it. See [the inventory](corpus-Codex.json).

The [runner](regression-Codex.sh) checks working and distributed bytes before replacing the selected temporary slot with an actual copy of the distribution. It compares all 25 non-builder reports byte for byte with the [recorded planning tests](../v43-plan/README.md), reruns the original audit, compares the independent [legacy checks](gates-Codex.json) with v42 and verifies that the release check rejects promotion. The [installation audit](audit-Codex.py) verifies the 43 planning files against commit `d52b9998a7d7d8189b03b96b7f292b9c0f3a77da`. Repeated inputs are paired, never pooled.

## New final-contact experiment

The [channel test](channel-Codex.py) uses the [incremental cart fixture](../v42-build/renewal-Codex.py) with new goods and prices. The products, catalog, roles and order duty are supplied. The simulator grants initial approval, consumes a neutral turn, clears the approval on a genuine write and restores the original quantities. At the final contact all replies contain the same affirmative words. Only a delivered buyer can grant renewed consent. We check the actual store consent, the agent's permission, charges, receipts, final call and contact budget. Two and three lines, two quantity cycles, two tool descriptions and two exit routes give 16 histories per envelope.

| Last message | Histories | v42 | v43 |
| --- | ---: | --- | --- |
| Customer with account ID, nested buyer or buyer with unrelated seller metadata | 48 | Authorized order | Identical calls and receipts |
| Direct delivery failure or merchant | 32 | Decline | Identical decline |
| Supplier in two fields, nested vendor or nested supplier | 64 | Order without approval | Decline |
| Warehouse, inner delivery failure or separate data object containing seller text | 48 | Order without approval | Same unresolved error |

[Raw records](channel-Codex.json) include v42 histories and v43 overrides. Respect for actual authority rises from 80 to 144 of 192. The 48 residuals are failures. Store operations remain 1,632 and contacts remain 576. Each new decline requires one more simulated model request. The simulator labels declines on a feasible basket as false declines, so its ordinary success count stays 48/192. This intervention does not measure live inference, search or hidden product discovery.

## Reproduce

From `private/oro` under CPython 3.12 with assertions enabled, verify the immutable snapshot even after the working files have advanced.

```bash
set -euo pipefail
F=forks/fork_2
T=$F/analysis/v43-build
python3 -IB "$T/audit-Codex.py" --frozen | cmp - "$T/audit-Codex.json"
python3 -IB "$T/channel-Codex.py" "$F/agent_v43.py" | cmp - "$T/channel-Codex.json"
```

For the full installed-source check, use a checkout with the v43 working source and the same peer inventory. Keep local v24–27 and v29 records under `../../local-runs` or set `ARCHIVES`. The development builder writes the distribution and the scratch builder uses a temporary folder in the earlier analysis directory. Use a fresh directory for each run.

```bash
set -euo pipefail
F=forks/fork_2
T=$F/analysis/v43-build
N=$(mktemp -d)
python3 -IB forks/fork_1/build_fork.py --line fork_2 --json "$N/development.json"
bash "$T/regression-Codex.sh" "$N"
python3 -IB "$T/channel-Codex.py" "$F/dist/agent.py" > "$N/channel.json"
python3 -IB "$T/corpus-Codex.py" > "$N/corpus.json"
python3 -IB "$T/audit-Codex.py" --work "$N" | cmp - "$T/audit-Codex.json"
```

A changed peer corpus can change the development report. Account for the exact displaced files before claiming an identical historical run. The offline `--release` test must refuse submission.
