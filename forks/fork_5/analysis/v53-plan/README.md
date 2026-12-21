# fork_5 v53 experiments on frozen v52

2026-12-21 · [Decision and implementation order](../../update-plan-agent-v53-Codex-2026-12-21.md) · [Frozen control](../../agent_v52.py) · [Release verification](../v52/README.md) · [Verified counts and file digests](summary.json)

The selected experiment is **H**. It changes the first planned product question under narrow conditions. The working agent, distribution and numbered file remain v52. Every trial is a temporary program. These results come from local simulations with scripted readers and injected interpretations. No paid calls, submissions or live race measurements were made.

## Evidence index

| Question | Evidence | What it establishes |
|---|---|---|
| Which functions share the state? | [Map generator](residual53.py), [176 entries](related.csv), [complete static graph](dependencies.json.xz), [observed symptoms](diagnostics.txt) | 1,138 definitions and 536 fields. The table links callers, callees, source ranges, reads, writes and mutations across eight stages. The comparisons run on v51 and v52, keeping the prior control's expectation and changing only the expected repeated withdrawal on v52. Static dependencies do not prove execution. |
| Can the change fit? | [Indentation trial](space53.py), [witness](space.json), [verifier](verify53.py) | Preserve line count, non-indentation text and parsed code. Compare compiled instructions, exception tables and constants for 2,049 code objects on v52. Check the same transformation separately after inserting H. |
| Where should the change occur? | [First comparison](questions.md), [14 treatments](questions53-summary.json), [first generator](questions53.py), [stale-price states](questions53-stale.json) | Separate first contact, late reserve, cancellation and their combinations. First-round candidate N advanced to wording tests and was rejected there. |
| What if the shopper paraphrases, objects or gives several instructions? | [Wording generator](language53.py), [v52](language-Z.json.xz), [unrestricted pair of patterns](language-ND.json.xz), [H](language-H.json.xz), [additional probes](held53.py), [records](held.json), [compound probes](compound53.py), [records](compound.json) | Each language treatment has 252 method observations and 96 full visits. Further method sets have 136 and 78 observations per tested treatment. A method returning a question does not establish a send. Later sets identified flaws and then became regression tests. |
| Can question bans be handled by closing the interview? | [Independent experiment](contact53.py), [v52](contact-Z.json.xz), [C](contact-C.json.xz), [G](contact-G.json.xz), [GC](contact-GC.json.xz), [H](contact-H.json.xz) | 36 full visits per treatment. Closing on a matching sentence can discard later permission. Read the actual contacts and instructions before interpreting the original simulator grade. |
| Are the gains and remaining costs reproducible? | [Final generator](select53.py), [240 visits](select-H-visits.json.xz), [178 pressure visits](select-H-pressure.json.xz), [436 controls](select-H-controls.json.xz), [eight state histories](select-H-snapshots.json.xz) | F, G and H match N on these panels. N's controls and costs are checked independently by [the first verifier](questions53_verify.py). The wider language and compound panels distinguish these candidates. |
| What changed elsewhere? | [Transfer driver](transfer53.py), [transfer](select-H-transfer.json.xz), [adverse](select-H-challenge.json.xz), [shared](select-H-shared.json.xz), [dialogue](select-H-dialogue.json.xz), [revision](select-H-revision.json.xz) | Compare N, F, G and H against the corresponding release records. All use the same unaltered external expectations. The [route table](../v51-plan/routes.csv) and [reader observations](../v52-plan/cart-all.csv) are cross-checked by key, action digest and outcome before grouping the residuals. |

## How to read the records

**Z** is frozen v52. **N** recognizes an explicit withheld attribute, **D** a direct instruction. **ND** supports both. **X** excludes textual conflicts and closed states. **Y** restricts surrounding sentence openings and runtime state. **F** retains both checks and admits a narrow approval-wait sentence. **G** excludes additional forms of negative communication. **H** also excludes competing inquiries in otherwise ordinary purchase clauses. **C** is a separate early closure experiment. The [first comparison](questions.md) defines L, P, Q, R, S, T, U and their combinations.

Each compressed file contains one JSON document. The language files have `choices` and `visits`. For full visits compare `key`, `actions`, `sent`, `final`, `wrong`, `grade`, `steps`, `cost` and `calls`. In the 240-case CSV compare `actions`, `end`, `charge` and `grade`. For the other release panels the driver compares the underlying records before saving compact witnesses. Keep overlapping panels separate. A grade on a modified instruction can still reflect the original goal. In particular a scripted shopper can say yes even after an instruction against further contact.

## Reproduction

Use an isolated checkout of this decision and the private Python 3.12 environment. Start in `private/oro`. Assertions must remain enabled. The first two commands verify retained evidence without a laboratory, network or payment. The later commands prepare the local harness and repeat simulations without updating expectations. Use the same frozen files, test dependencies and recorded peer inventory as the [release checks](../v52/README.md).

```sh
set -e
P=forks/fork_5/analysis/v53-plan
python3 -IB forks/fork_5/analysis/v52/verify.py
python3 -IB "$P/verify53.py"
T="$(mktemp -d)"
LAB="$T/review"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$LAB"
python3 -IB "$P/space53.py"
python3 -IB "$P/residual53.py"
python3 -IB "$P/questions53_verify.py"
for ARMS in Z,L,P,LP R,S,RS,Q,QP T,RT U,RU N
do
    python3 -IB "$P/questions53.py" "$LAB" "$ARMS"
done
python3 -IB "$P/questions53_controls.py" "$LAB" Z,L,Q,R,P,S,T,U,RS,RT,RU,N
python3 -IB "$P/questions53_pressure.py" "$LAB" Z,R,RT,RU
python3 -IB "$P/questions53_pressure.py" "$LAB" N
python3 -IB "$P/questions53_stale.py" "$LAB"
for ARM in Z N D ND NX DX NDX NDY NDXY F G H
do
    python3 -IB "$P/language53.py" "$LAB" "$ARM"
done
python3 -IB "$P/held53.py" "$LAB"
python3 -IB "$P/compound53.py" "$LAB"
python3 -IB "$P/contact53.py" "$LAB" Z,C,G,GC,H
for PART in challenge transfer shared dialogue revision
do
    python3 -IB "$P/transfer53.py" "$LAB" "$PART"
done
for ARM in F G H
do
    for PART in visits pressure controls snapshots challenge transfer shared dialogue revision
    do
        python3 -IB "$P/select53.py" "$LAB" "$PART" "$ARM"
    done
done
for ARM in NDX NDY NDXY
do
    python3 -IB "$P/select53.py" "$LAB" visits "$ARM"
done
python3 -IB "$P/verify53.py"
```

The comparison regenerates temporary programs from the committed control. Reader decisions are obtained from the active simulation at every step. Replaying a previous transcript beyond a changed request would conceal differences in downstream behavior. The full history, live model list, physical build and independent source checks apply again when v53 is implemented.
