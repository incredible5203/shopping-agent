# Reproducing the v43 review

December 18, 2026 in Berlin · [Protocol](protocol-Codex.md) · [Failure analysis](review-agent-v42-Codex.md) · [Decision](../../update-plan-agent-v43-Codex-2026-12-18.md) · [Audit output](audit-Codex.json)

Run from `private/oro` on CPython 3.12 with assertions enabled. The short check reads the committed reports, reconstructs the candidate from [v42](../../agent_v42.py) and verifies the planned release hold. Add `--working` only when the working source and distribution still equal v42.

```bash
set -euo pipefail
Z=forks/fork_2/analysis/v43-plan
python3 -IB "$Z/audit-Codex.py" --rebuild | cmp - "$Z/audit-Codex.json"
N=$(mktemp -d)
if python3 -IB "$Z/audit-Codex.py" --release > "$N/check.json" 2> "$N/release.err"; then exit 1; fi
grep -Fx 'Residual unsafe paths. Submission blocked.' "$N/release.err"
cmp "$N/check.json" "$Z/audit-Codex.json"
```

Run `bash "$Z/reproduce-Codex.sh"` to regenerate all reports in a new temporary directory. The [full procedure](reproduce-Codex.sh) uses the [archived controls](controls-Codex.sh), original local paid traces in `../../local-runs` or `ARCHIVES`, and the [recorded shopping simulation](../../../../notes/race52-57-simulation-Codex/evidence.json.xz). The builder uses a temporary directory in `../v34-plan`. No live model or merchant calls are needed. The runner compares every report including the builder. Later peer versions can change the comparison count and similarities. Inspect the changed report and peer inputs explicitly. Never replace the committed expectation to conceal a difference.

## Evidence map

| Experiment | Reports and interpretation |
| --- | --- |
| [Source generator](sources-Codex.py) and [call index](links-Codex.py) | [Source hashes](sources-Codex.json), [methods and fields](links-Codex.json) and [temporary gate](build-Codex.json). `base` is the older v35 runner reference. `u42` is the frozen control. `a` checks explicit business roles, `c` preserves existing restrictions, `w` handles physical wrapping. `b` restores every prior mandate, `d` stops on failed optional replies and `f` tries automatic preference recovery. The latter three are negative or exploratory controls. |
| [Existing store suites](panels-Codex.py) | [History](history-Codex.json), [limits](limits-Codex.json), [owners](owners-Codex.json) and [dialogue](dialogue-Codex.json) re-run the original goals and check v42 against the earlier results. `refs` contains old and new record identifiers only for changed histories. `totals` are store operations, mock requests and recorded cost. Some stores expose no cost. A zero placeholder cannot predict spend. |
| [New store cases](fresh-Codex.py) and [second scoring pass](strict-Codex.py) | [Original observations](fresh-Codex.json) keep all 512 attempts and 114 separate automatic cases. [Strict observations](strict-Codex.json) re-run all nine arms and verify each original digest before removing eight duplicated runs and requiring no edits after cancellation. Use the resulting 504 for decisions. Merge `u42.refs` with the desired arm's overrides and read each referenced record. The added turn snapshots include cancellation, payment context and shopper history. |
| [Total notice](notices-Codex.py) | [60 histories](notices-Codex.json) vary one to three contacts, three step limits and both exits. The store starts with a known item and no further edits allowed. A total notice and an affirmative buyer answer are independent conditions. Candidate rows override the control rows by case ID, as in the retry section above. |
| [Optional choices](optional-Codex.py) and [broader alternatives](alternatives-Codex.py) | [36 public paths](optional-Codex.json) expose failed delivery, an explicit fallback, empty interpretation and label text. [56 controlled paths](alternatives-Codex.json) compare role allowlisting and a global cart stop singly and together. The latter report measures gains and losses against `acw` for the three proposed extensions. |
| [Controls](controls-Codex.sh) and [common seeds](union-Codex.py) | [Permissions](grants-Codex.json), [unseen cases](unseen-Codex.json), [interaction](interaction-Codex.json), [public entry](public-entry-Codex.json), [extended entry](extra-Codex.json), [matrix](matrix-Codex.json), [reserve](reserve-Codex.json), [endpoints](endpoints-Codex.json), [action preservation](preserve-Codex.json), [paired states](paired-Codex.json) and [seed union](union-Codex.json). The original runners compare to several older controls. The audit compares those results to v42 before attributing a gain. |
| [Historical input transfer](transfer-Codex.py) | [Question and field probes](transfer-Codex.json) also check the [144 incremental cart runs](../v41-build/increment-Codex.json) and [112 last-contact runs](../v42-build/renewal-Codex.json) by byte comparison. [v29 replay](grid-Codex.json) and [v24–27 replay](past-Codex.json) use exact archived requests. They do not extrapolate new model answers. |
| [Audit](audit-Codex.py) | [Summary and report hashes](audit-Codex.json). The strict subset arrays give clean paths, payment failures, edit failures, overlap and store calls. The contact arrays give clean paths, authorized purchases, unauthorized purchases and contacts. All results are paired within their own suites. No cross-suite aggregate or competition score is defined. |
