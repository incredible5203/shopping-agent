# Reproduce the v124 review and v125 decision

22 December 2026 in Berlin · [Analysis](review-Codex.md) · [Plan](../../update-plan-agent-v125-Codex-2026-12-22.md) · [Pinned inputs](decision-Codex.json) · [Experiment totals](experiments-Codex.tsv) · [Case effects](effects-Codex.tsv)

The stored evidence is for a plan. The executable reference is generated in disposable storage. The working, distribution and numbered files remain v124. Use Python 3.12 from the private repository with assertions enabled and the archived local test fixtures present.

## Check the archived evidence

```bash
f=forks/fork_2
a=$f/analysis
p=$a/v125-plan
python3 -IB "$a/v124-build/verify-Codex.py" --source
python3 -IB "$a/v124-build/index-Codex.py" "$f/agent_v124.py" --check
python3 -IB "$p/evidence-Codex.py" --source
```

The [verifier](evidence-Codex.py) checks the source at the freeze commit, regenerates every trial manifest, checks the content-addressed rows, joins observations by case, compares the historical controls and validates the [field paths](dependencies-Codex.tsv) and [binding map](bindings-Codex.tsv.xz). The 110 report cards in [the archive](observations-Codex.zip) include 49 for the final comparison and seven historical series. The other groups preserve rejected alternatives and diagnostic measurements. The peer comparison is stored separately under `final/peer.txt`.

For example, read the first divergent state and the actual seller result in both programs.

```bash
python3 -IB - "$p" <<'PY'
from pathlib import Path
import runpy,sys,zipfile
e=runpy.run_path(str(Path(sys.argv[1])/'evidence-Codex.py'))
with zipfile.ZipFile(e['archive']) as z:
    records=e['rows'](z,'final/replacement')
    for role in ('base','combined'):
        row=records[role+'/separate/before/0']
        print(role,row['answers'],row['observed']['result'])
        for r in row['steps']:
            if {'delivery_turn','pay_term','swap_at'} & r[4].keys():
                print(r)
PY
```

## Recompute the trials

Use a disposable checkout including the comparison sources. Some historical runs and source indexing are CPU intensive. This sequence requires no network connection, wallet, live shop or model key. The peer list reflects the checkout and may grow over time.

```bash
root=$(mktemp -d)
q=$root/reviewed
python3 -IB "$p/experiments-Codex.py" "$root" build
cmp "$f/agent_v124.py" "$q/decision/arms/base.py"
python3 -IB "$p/experiments-Codex.py" "$root" alternatives
python3 -IB "$p/independent-Codex.py" "$root"
python3 -IB "$p/replay-Codex.py" "$q"
python3 -IB "$p/relations-Codex.py" "$q/decision" "$q/checked" hold terms reply exact
python3 -IB "$p/revisions-Codex.py" "$q/decision" "$q/checked"
python3 -IB "$p/evidence-Codex.py" "$root" --capture
python3 -IB "$p/evidence-Codex.py" --source
```

`--capture` writes the plan evidence in that checkout. Compare it with the original commit before using it. The replay uses the same scripts and independent scoring contracts as the frozen series. The installed v124 file is never a destination of any trial.

## Locate a comparison

| Group | Question and construction |
|---|---|
| `first`, `scope` | Is a blanket hold, narrow list of grants, retained cap or polarity rule sufficient? [First components](trials-Codex.py), [scope and precision](scoped-Codex.py). |
| `grammar`, `response` | Does an exact list transfer to paraphrases and different sellers? [Grammar](selection-Codex.py), [second comparison](refine-Codex.py). |
| `sentence`, `quote`, `intermediate` | Test the final clause, closing punctuation and adverse openings. [Sentence](approved-Codex.py), [quotation](confirm-Codex.py). The intermediate manifest is the earlier missing-alternative test reproduced by `interim` in the verifier. These three sources are discarded. |
| `separate` | [Independent probes](independent-Codex.py) for cart direction, cache clearing, restarting and literal proof. They use the same frozen control and reversible extraction as the selected trial. |
| `final` | [Selected source](decision-source-Codex.py), [seller and conversation replay](replay-Codex.py), [new reply inputs](replies-Codex.py), [money checks](money-Codex.py), [entry and replacement traces](watch-Codex.py), [all six maps](relations-Codex.py), [mixed and isolated reconciliation](isolated-Codex.py) and [unabridged revision comparison](revisions-Codex.py). |
| `history` | The same seven scorer roles as the archived v124 run, with only the selected source replaced. Check the original [frozen report hashes](../v124-build/history-Codex.json). Product differences are expanded against the verified v110 reference. Revision summaries are matched to all 3,080 visits replayed from both programs. |

Each card has a SHA-256 reference to `rows/<digest>.xz` containing JSON. Sparse trial rows inherit the matched base observation. Each experiment table records the scorer's own denominators. A blank or dash means the scorer does not supply that metric. The case table records error or resource changes in paired behavioral panels. Monetary boundaries, earlier mixed-reference snapshot changes, individual scope and field mappings, cancellation states, expiry controls and historical deltas remain in their named archive records. The historical role `base` can denote an older control. Compare the `selected` program with its counterpart in the previous archive. A count of changed historical rows relative to a much older reference is distinct from the number of v124 regressions.
