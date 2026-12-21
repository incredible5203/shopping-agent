# fork_5 after v51 · evidence for the v52 decision

[Decision](../../update-plan-agent-v52-Codex-2026-12-21.md) · [Manifest](../../agent_v51.json) · [Release verification](../v51/README.md) · [Paired counts and digests](summary.json) · [Verification code](verify52.py)

V51 is frozen at commit `01738955805783017ba0f4ecb72bca62a02185cb`. The distribution, source and numbered program have the same digest. The scripts use temporary variants, local fixtures and scripted model replies. The selected trial changes only `CatalogNotes.note_changes`. No v52 artifact, paid result or submission exists.

## Reading the evidence

[Summary](summary.json) arrays for paired comparisons give the number of cases, baseline successes, alternative successes, gains and losses in that order. Each comparison matches an original key and the same inputs. Other measurements use named fields. Model spend in the summary uses millionths of a dollar. Prices are amounts in the simulated store's units. The same designs recur in multiple files. A successful state transition can leave the final merchandise grade unchanged.

| Study | Method, records and exclusions |
|---|---|
| Program paths | [Collector](residual52.py) · [167 entries](related.csv) · [Full graph](dependencies.json.xz) · [State probes](diagnostics.txt). Static caller, callee and state data cover 1,138 definitions and 536 fields. Repeated probes use three prior store responses and controlled interpretations. They exercise owner adoption, enum direction, paged reads, repeated withdrawals, topic retirement, unit conversion and evidence polarity. Only 20 detail occurrences across six IDs were observed in the one-field sample. |
| A repeated amendment | [Generator](bounds52.py) · [96 paired cases](bounds.csv) · [162 additional cases](bounds-extra.csv). B is v51. J looks for the canonical target in the prior deletion list. L considers one explicit line after a previous drop. L0 deliberately omits prior history and the test stops on the first valid deletion. JL requires both signals. Exact repeat, fresh delivery, synonym, reverse direction, new owner, re-addition and unrelated changes are varied separately. |
| Current versus historical state | [Generator](overlap52.py) · [Records](overlap.csv). K checks the integer owner and the live same-field constraints. In the K-only arm an earlier deletion is required but its exact identity is ignored. JK retains the exact target. JLK also requires the shopper's words. The 96 replacement cases deliberately put a new valid bound first, so an incorrect suppression is visible as a loss. The earlier 96 and 162 are reruns. |
| Wording and scope | [Generator](wording52.py) · [240 cases](wording.csv) · [Replay of the three older panels](wording-overlap.csv). Q allows the “you can” prefix and “now” suffix. D adds the explicit “I no longer need a maximum/minimum …” pattern. U applies both to L without J or K. JLKU applies both with those protections. Only a single eligible drop is cleared. The active sets in the 240-case panel exclude duplicate records. The other panels compare exact deletion lists. The raw lists remain visible. Short lines can be filtered by `wordy_values` before the note reader is called. |
| Approval | [Collector](consent52.py) · [160 cases per arm](consent.csv). Two item counts, two directions, two grant states and twenty conditions. The order view is supplied, so the real signature and approval-due functions are isolated from the basket reader. Grant and signature tests cannot validate an actual order by themselves. |
| Visit outcomes | [Collector](visits52.py) · [Initial 192 per arm](visits.csv) · [Final 240 per arm](final-visits.csv). The harness inserts two interpreted notices at `first_moves` except in plain controls. Their inputs are fixed. The rest of the task runs normally against its original scoring contract. The final design adds two phrasings and leaves all action digests, steps, contact counts, charges and outcomes unchanged. In these rows the style named `fresh` uses a new wording. Actual `fresh=True` redelivery is tested in the wording and original panels. |
| Why 32 orders failed | [Predicate isolation](questions52.py) · [160 histories](questions.json). Two approval designs, two stores, one degraded reader, ten styles, two programs and two predicate settings. The unmodified runs match the recorded visit histories. Only `duty_keeps_message` temporarily sees an empty note list in the intervention. Compare `9/A/degraded/approval` and `10/A/degraded/approval` by arm and `isolate`. The price grant, missed resolution, recovered question and price-change event can be read separately. The purchase-ban controls detect the extra contact. |
| Transfer and pressure | [JLK replay](transfer52.py) · [JLKU replay](final52.py). [Initial transfer](proposed-transfer.json), [shared](proposed-shared.json) and [dialogue](proposed-dialogue.json) and [final transfer](final-transfer.json), [shared](final-shared.json) and [dialogue](final-dialogue.json) match the v51 controls. The 774 visits compare complete records. Additional tests include 58 clauses, 80 maps, 144 schemas, 72 missed duties, isolated and reused modules and 144 product visits. The separate v51 release challenge is excluded from these trial digests. It must be repeated before a future freeze. |
| Cart admission | [Collector](cart52.py) · [Four alternatives](cart-four.csv) · [Full paired comparison](cart-all.csv) · [Fault generator](reader52.py) · [Faults and instructions](reader.csv). V changes what counts as a readable basket declaration. T changes edit-echo recognition and verification. The collector records proposed reads before calling the original action and counts a step only when it advances. A corrupted return is injected after the simulated call. It does not change the actual simulated invoice. Direct sends count even when the grade ignores a shopper instruction. |
| Repeated proposals | [Full eight-way report](retry.md) · [Results](retry_summary.json) · [Packed observations](retry_evidence.json.xz). The delayed lookups test evidence obtained, separately from order success. The negative controls include startup, fee, role, emergency, late read and terminal faults. Only B and G repeat the entire transfer study in this family. |

## Reproduce

From private/oro in a checkout of this decision with Python 3.12 and assertions enabled, the first two commands verify the retained results. The rest recompute the comparisons without replacing recorded files. Use the extra steps in [retry.md](retry.md) to regenerate the eight retry programs. Do not mix a later working agent with this release.

```sh
set -e
P=forks/fork_5/analysis/v52-plan
python3 -IB forks/fork_5/analysis/v51/verify.py
python3 -IB "$P/verify52.py"
T="$(mktemp -d)"
LAB="$T/review"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$LAB"
for CHECK in residual52 bounds52 overlap52 wording52 consent52
do
    python3 -IB "$P/$CHECK.py"
done
python3 -IB "$P/cart52.py" "$LAB" four B,V,T,VT
python3 -IB "$P/cart52.py" "$LAB" all B,V
python3 -IB "$P/reader52.py" "$LAB"
python3 -IB "$P/visits52.py" "$LAB"
for PART in transfer shared dialogue
do
    python3 -IB "$P/transfer52.py" "$LAB" "$PART"
    python3 -IB "$P/final52.py" "$LAB" "$PART"
done
python3 -IB "$P/final52.py" "$LAB" visits
python3 -IB "$P/questions52.py" "$LAB"
python3 -IB "$P/verify52.py"
```

Work on v52 should use an isolated copy of the exact control. The SHA-256 values in [summary.json](summary.json) cover the non-Markdown evidence and its generators, excluding the summary itself. Any change in the fixtures, programs, approval logic or action history needs a fresh paired comparison.
