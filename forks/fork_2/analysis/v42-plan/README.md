# Reproducing the v42 planning evidence

December 18, 2026 in Berlin · [Protocol](protocol-Codex.md) · [Cause and interaction review](review-agent-v41-Codex.md) · [Selected scope](../../update-plan-agent-v42-Codex-2026-12-18.md) · [Audit output](audit-Codex.json)

Use Bash and CPython 3.12 from `private/oro`. Keep assertions enabled. The quick audit reads committed reports and reconstructs source variants when requested. It needs the local Git history, frozen source and simulation evidence. It does not rerun the model or the store suites.

```bash
set -euo pipefail
Y=forks/fork_2/analysis/v42-plan
python3 -IB "$Y/audit-Codex.py" --rebuild | cmp - "$Y/audit-Codex.json"
```

Add `--working` only while `agent.py` and `dist/agent.py` still match frozen v41. The `--release` option must exit with a failure indicating residual unsafe paths.

The full procedure runs the original offline tests and verifies all 26 evidence files plus the summary. It requires the private v24–27 and v29 local recordings, under `../../local-runs` by default. Set `ARCHIVES` to the equivalent archive directory if necessary. The builder uses a temporary folder within the earlier analysis directory. Other generated sources and reports go to the printed scratch directory. The processor pool and comparison inventory must be available. If another fork adds a snapshot or changes its distribution, inspect the new builder result separately. Do not copy an old builder result to pass a new check.

```bash
bash forks/fork_2/analysis/v42-plan/reproduce-Codex.sh
```

## Evidence map

| Generator | Evidence and interpretation |
| --- | --- |
| [Source generator](sources-Codex.py) and [static index](links-Codex.py) | [Source hashes](sources-Codex.json), [method locations and state accesses](links-Codex.json). `base` is the older v35 runner reference. `u41` is frozen v41, `room` is reversible layout only, `s` checks speakers, `v` preserves restrictions through a preference, `p` respects a personal payer. `f` attempts optional field recovery. `m` checks only the structured permission and `b` restores every prior mandate. The last three are comparison arms. |
| [Store suites](stores-Codex.py) | [Earlier stores and public entry](historic-Codex.json), [newer owner and additional paths](owners-Codex.json), [pressure, cross and adjacent](older-Codex.json), [consent and follow-up](turns-Codex.json). Baselines must agree with the archived v41 digests or records. A changed path has a pair of record references in `refs`, old then new. Identical paths use the baseline. Each record includes observable calls. Count a prohibited checkout and edit once per path, including overlaps. |
| [Independent challenge](challenge-Codex.py) | [544 cases](challenge-Codex.json) cover one or two lines, direct or automatic completion, tight or longer budgets, actor tags, buyer renewal, thresholds and restrictions. Structured duties add another dimension. Each new record overrides its control by case identifier. `edges` compares every one-component addition among the three selected changes. |
| [Retry](retry-Codex.py) and [public trace](trace-Codex.py) | [Contact and step records](retry-Codex.json) use the actual deterministic gate with a known basket. [Entry records](trace-Codex.json) use scripted model responses. Each instrumented run must have the same public outcome as an uninstrumented run. The seller-only preparation expectation remains visible. |
| [Field intervention](field-Codex.py) and [counterexamples](literal-Codex.py) | [Checkout recognition versus exactness](field-Codex.json), [independent language tests](literal-Codex.json). `plain` is the selected candidate, `a` adds approval recognition, `e` checks recognized literal needs at checkout and `ae` combines the latter two. None of the additions is selected. |
| [Transfer study](transfer-Codex.py) | [Recorded field and choice comparison](transfer-Codex.json) and a byte comparison to the full [incremental cart record](../v41-build/increment-Codex.json). Reuses public inputs and isolated functions. It does not predict a new paid score. |
| [Controls](controls-Codex.sh) and [common seeds](union-Codex.py) | [Builder](build-Codex.json), [matrix](matrix-Codex.json), [reserve](reserve-Codex.json), [endpoints](endpoints-Codex.json), [intake and recovery](preserve-Codex.json), [permissions](grants-Codex.json), [new owners](unseen-Codex.json), [interaction](interaction-Codex.json), [public entry](public-entry-Codex.json), [extra cases](extra-Codex.json), [v29 replay](grid-Codex.json), [v24–27 replay](past-Codex.json), [paired cases](paired-Codex.json) and [union](union-Codex.json). The older runners have distinct reference versions. Compare against v41 and its saved group signatures before attributing an improvement. |
| [Audit](audit-Codex.py) | Verifies the pinned source, original controls, deltas and exceptional cases. `totals` lists store calls, mock requests and recorded cost in that order. Several fixtures report request lists without a cost. A zero placeholder in a total for those fixtures does not establish zero inference cost. |

Generated variants are disposable. All source edits in the proposed miner are confined to the layout change and one method body. These studies share fixtures, repeated horizons and exits. No combined score or live spending estimate is justified.
