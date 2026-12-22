# Reproducing the v111 build and dependency review

Run from the private repository with Python 3.12. The archived check uses the numbered file, its build commit and the frozen report. It neither installs the miner nor contacts a seller.

```bash
j=forks/fork_2/analysis/v111-build
python3 -IB "$j/verify-Codex.py"
python3 -IB "$j/index-Codex.py" forks/fork_2/agent_v111.py --check
python3 -IB "$j/profile-Codex.py" forks/fork_2/agent_v111.py --check
```

[Implementation](implement-Codex.py) applies the reversible local substitutions, five interview edits, capacity check and request fallback to numbered v110. It checks each intermediate digest, exact preimages, the inverse syntax tree and all unchanged function bodies. The [validation record](validation-Codex.json) pins inputs and evidence. [Freeze](freeze-Codex.py) is a one-time writer for a committed, verified working build. Never rerun it on a completed number.

For a fresh comparison use a separate checkout at the planning commit `4ed615d02` to make scratch arms using [the original protocol](../v111-plan/race61/README-Codex.md). Its old verifier intentionally requires v110 installed. With the new checkout compare the implementation against the same scratch joint file using `implement-Codex.py "$q"`. Run `panels-Codex.py "$q"` once each with `full`, `contracts` and `products` as the last argument. Repeat the original entry, measurement, adaptation, transfer, ranking and four replay commands. `verify-Codex.py "$q"` also checks the scratch outputs, including 15 files under `$q/measure`. The original workbook and prior private retained evidence are required for regeneration. [Local builder](development-Codex.json), [team](team-Codex.txt) and [independent](independent-Codex.json) reports preserve the peer set and failure details from build time.

## How to follow a value

* Start with [functions](functions-Codex.tsv), [owner-qualified state](state-Codex.tsv) and [guarded reads](conditional-Codex.tsv). [Compiled variables](variables-Codex.tsv.xz) include argument, local, captured, outer and global loads and stores by exact location. [Graph](graph-Codex.json.xz) includes MRO, aliases, unresolved calls and attributes. [Flow](flow-Codex.json.xz) covers writers, dependencies and capabilities.
* [Reconciliation](reconciliation-Codex.json.xz) contains one row per compiled binding, with status, old scope/name/storage/sites and new scope/name/storage/sites. Scope keys include line numbers and repeat markers. A site lists line, byte column and operation. `indirect_before` and `indirect_after` record indexed expressions, computed keys, defaults, dotted mutations and dynamic attribute operations by location. Before expressions use the reviewed new spelling. [Counts and additions](reconciliation-Codex.json) separate newly introduced bindings from renamed references. The 52 local spellings include references captured in nested code. Entries also edited are counted as edited.
* [Trace](trace-Codex.json) covers 1,222 sampled histories, 3,432,044 instance events and 310 of 320 Loom fields. Its ten unseen fields remain unverified in this sample. [Component evidence](components-Codex.json) checks indirect readers and writers. [Physical classification](residual-Codex.json) reconstructs prior outcomes from checked archives and the matching fresh screen. Its 34,640 classified cases form a subset. Its 16 edit-only errors are separate from the new entry fixtures.

The [build log](../../build-log-agent-v111-Codex.md) maps affected branches to evidence and limits.
