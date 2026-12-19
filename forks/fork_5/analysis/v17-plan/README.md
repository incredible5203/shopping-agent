# Evidence for the fork_5 v17 decision · 19 December 2026

[Decision](../../update-plan-agent-v17-Codex-2026-12-19.md) · [Frozen control](../../agent_v16.json) · [Test design](protocol.md) · [Source measurements and results](summary.json) · [Paired endings](effects.csv) · [Static inventory](dependencies.json.xz)

The v16 source is the control. The changes in [trial17.py](trial17.py) exist in memory only. Neither this directory nor its scripts supply a submission file. [core17.py](core17.py) checks the build, freeze, all three copies, previous analysis files and the historical paid evidence. All archived agents remain source data. The [function and state inventory](dependencies.json.xz) covers 1,128 definitions and 519 fields. Static edges are possible connections. The [execution evidence](JKDXNF-proof.json.xz) identifies actual calls.

## How to read the records

An experiment file is named `<arm>-<group>.json.xz`. Decompress with LZMA and read as UTF-8 JSON. The summary records a digest for each compressed file. Study labels such as YVPT and DTBI inside a reused harness are slots. The arm in the filename and its source hash identify the tested program.

| Group | Driver and target |
|---|---|
| `new` | [cases17.py](cases17.py) varies a dropped word, one-word transport, exclusion and positive choice, price, category, stock, approval and readback. Its 193 cases have independently specified eligible rows. |
| `bounds` | [bounds17.py](bounds17.py) tests 44 word-order, mixed-value, numeric and correction cases. These tests use literal finish values. “Like amber” is treated as insufficient evidence for an exact match in this sensitivity check. |
| `isolate` | [isolate17.py](isolate17.py) varies normal and empty candidate lists in 42 histories. The script injects a positive reading even on tool errors or an unrelated question. Only a bare string or a named direct reply is authorized in the envelope cases. |
| `contract` | [contract17.py](contract17.py) supplies eight positive controls. In this alternative contract the nested value is a real reply. A comma or conjunction may describe one product. The contradictory nested targets show why the store's actual contract matters. |
| `proof` | [proof17.py](proof17.py) traces ten paths through 12 method bodies per source and compares each complete result against uninstrumented execution. Line numbers belong to that arm. |
| `contexts`, `panel`, `hard`, `shapes`, `extra` | [The retained drivers](../v16/exercise16.py) provide 359 purchase and approval pairs. `fresh` reruns the 14 new purchase scenarios and three edit controls from the v16 build. |
| `edges`, `more`, `paths` | Additional reading, seller, edit, query, repeated page, approval and contact controls. The verifier checks the precise set of changes. |
| `history`, `stress`, `stores`, `holdout`, `controls` | The 32 groups include three documented historical differences, with source-sensitive hashes and line numbers checked separately. Compare the 2,612 stress histories, store entrypoints, 18 older interfaces and 27 stock and price controls. |
| `compare` | Structural reachability and new normalized collisions against 472 pinned peer hashes. The release builder and a fresh live audit are still required at implementation. |

[measure17.py](measure17.py) compares 660 paired purchase and consent histories, with the three seller edits kept separate. The CSV includes targets, actual payments, changed action and request sequences, and deltas for steps, messages and simulated debit in microdollars. A correct ending can be a necessary refusal. A wrong order has at least one purchased line and fails the specified target. An avoidable refusal buys nothing when the target is nonempty. An approval or readback failure can require refusal even when an eligible product exists. The schedules overlap. Do not treat 660 as independent tasks.

The purchase driver supplies an initialized store and a scripted reading. It uses the actual interview, selection, cart, procedure and terminal methods. The number of mocked model requests excludes the injected interpretation. The setup does not measure live discovery, model fidelity, latency or real charges. [Proof for v16](v16-proof.json.xz) and [proof for the chosen proposal](JKDXNF-proof.json.xz) include both changed and unchanged outcomes.

## Interventions

| Arm | Scope |
|---|---|
| U, H, J | Accept all singleton strings, restrict to short named answers with a matching observed field, then avoid expanding recovery for compound questions. |
| A, K, X | Restore any two-word phrase, limit restoration to a scoped positive answer, then require a complete ordered value where the active expression and original reply agree. |
| B, C, D | Accept any unequal scalar after a ban, require an explicit alternative, then validate the correction and carry it into the empty candidate path. |
| N | Require the literal numbered phrase on the named fact when the interpretation kept only its alphabetic component. |
| F, R | Block an explicitly failed or status-only answer in the one-answer path, or block every unrecognized and possibly compound response. |
| HKCX, JKDXN, JKDXNF | The three combinations subjected to previous histories, stores, stress, controls and full pinned source checks. **JKDXNF** is selected. |

## Reproduction

Run at the private repository root. The default verification reconstructs source measurements, dependency inventory, evidence digests, paired outcomes, traces, resource and regression checks. The optional full mode reruns every stored trial, including the three expensive history and comparison sets. The last line illustrates a targeted replay. These commands do not call a live store.

```sh
python3 -IB forks/fork_5/analysis/v16/verify.py
python3 -IBu forks/fork_5/analysis/v17-plan/verify17.py
python3 -IBu forks/fork_5/analysis/v17-plan/verify17.py --full
python3 -IBu forks/fork_5/analysis/v17-plan/verify17.py --only v16-new JKDXNF-new JKDXNF-hard JKDXNF-isolate JKDXNF-contract
```

The v16 and selected proposal's four new groups and the selected fresh, crossed and extra histories were also replayed after measurement. Each replay matched its recorded result. Further version development needs new interfaces because the cases here are now open.

After v16 froze, a peer added `forks/fork_4/agent_v31.py`. Its SHA-256 `11b77db9175d2662b6b2b4f0fd3797d1759094cd284ad70fea11de6a36d672d5` already appears under the peer distribution path in the [v16 comparison](../v16/gate-inputs.json). The additional path changes the live inventory. Keep the v16 record intact and refresh all paths at the next build.
