# Reproducing the v100 review and v101 decision

21 December 2026 in Berlin · [Diagnosis](review-Codex.md) · [Decision](../../update-plan-agent-v101-Codex-2026-12-21.md) · [v100 archive](../../agent_v100.json)

Use isolated Python 3.12 with assertions enabled in private/oro. [The runner](replay-Codex.sh) checks the v100 source, recorded results, graphs, transitions, choices and local gates. No paid request is needed.

```bash
bash forks/fork_2/analysis/v101-plan/replay-Codex.sh --check
```

For a fresh experiment run the same command without the switch on a clean checkout of this decision with the matching peer corpus and recorded v24 archive. It regenerates research outputs and uses a new scratch directory for the candidate programs. It does not install a candidate. The original source commit and archived dependencies must be available. The [supplement](supplement-Codex.py) reruns a trail store and reconstructs the schedule table. The [control profile](profile-Codex.py) reconstructs archived observations using the actual v100 panel hashes, including the paper retry count. Two independent copies were used before the numbering step. All instrumented failure histories, matched cases and static indexes were then produced from the numbered file.

| Question | Entry points |
|---|---|
| What happens on a specific visit? | [Visit index](ledger-Codex.tsv), [expectation and uninstrumented result](cases-Codex.json.xz), [instrumented history](ledger-Codex.json.xz), [decision timings](transition-Codex.tsv) |
| What differs on a nearby success? | [Pairs](first-Codex.json), [full input and trace](first-Codex.json.xz), [call summary](routes-Codex.json), [ordered calls](routes-Codex.json.xz) |
| Which code owns a value? | [State readers and writers](state-Codex.tsv), [function index](functions-Codex.tsv), [scoped variables](variables-Codex.tsv.xz), [checked locals](conditional-Codex.tsv), [graph](graph-Codex.json), [data flow](flow-Codex.json) |
| Was it executed? | [Runtime sample](trace-Codex.json), [repeat](repeat-Codex.json), [component accesses](components-Codex.json). Observed sites and static possibilities have different denominators. |
| Which intervention works on identical inputs? | [Initial questions](design-Codex.md), [14 variants](trials-Codex.py), [per-case deltas](contrast-Codex.json.xz), [outcomes](contrast-Codex.json), [108 histories on nine programs](path-Codex.json), [repeated corrections](continuity-Codex.json) |
| What might regress? | [All shop panels](screen-combined-Codex.json), [chronology](full-combined-Codex.json), [schedules](schedules-Codex.md), [resource counts](effort-Codex.md), [retained studies](preserved-Codex.json), [local gates](gates-Codex.json) |
| Which results were selected? | [Recount](verify-Codex.py) and [decision data](verified-Codex.json). The reports keep lost passes and new failure types separate. |

For a specific field, the following command shows the static references. In the archived JSON use the visit key exactly as shown in the index. The case file is nested by panel, while the call ledger joins panel and key with a slash. JSON archives use XZ compression.

```bash
python3 -IB forks/fork_2/analysis/v101-plan/index-Codex.py Loom.pay_term
```

The [retention check](preserve-Codex.py) recreates the original study files in a temporary directory, substitutes the proposed bytes only in the candidate slot and checks all original assertions. It compares compressed observations and normalized program metadata. The retained wording, spare contact, follow-up and shipping groups respectively score 140/196, 224/448, 416/528 and 256/768. Separate controls cover 2,304 timings, 304 inventory states and 216 literal intervals. Unchanged failures remain failures. No score here represents natural prevalence.
