# v95 dependency audit and v96 experiments

21 December 2026 in Berlin · [Diagnosis by function and field](review-Codex.md) · [Decision](../../update-plan-agent-v96-Codex-2026-12-21.md) · [Frozen build](../v95-build/README.md)

## Coverage before interpretation

| Axis | Tested independently and together | Boundary |
|---|---|---|
| World order | Isolated stores, 22 existing panels, trail lighting, five conditional groups, separate outdoor and card runs, three schedules interleaving 28 groups | A simulated set of stores has no official qualification or main-race score |
| Store versus requested items | Homogeneous and mixed catalogs, one item with complex consent, a prepared basket, kits, mixed lines, variants, repeated units, quantities and changed stock | No general claim about arbitrary synonyms, pack conversion, substitutions or search quality |
| Store tools | Unit price and quantity under different field names, replacement counts and movements, sparse and detailed records, independent purchase and refusal or a shared terminal tool, direct rejection and fallback | A fixture supplies some proposals and opening facts. Unsupported currency, ambiguous fees and missing state must remain conservative |
| Shopper and evidence | Buyer and seller, delivery failure, quote requested or received, wrong or later price, literal text, explicit withdrawal, paraphrase, unrelated handling, service and shipping address | Successful disclosure is tested with a supplied exact text. The agent's ability to generate that message unprompted is unmeasured |
| Decision budget | Tight and slack steps, optional recheck, changed revision, refused proposal, current versus stale rejection | No live provider, paid continuation, latency guarantee, new race or external purchase |

## Which failures occur together

The [operation-by-operation review](overlap-Codex.md) separates 1,916 failed visits into seven disjoint groups. It traces 620 physical writes across 464 no-edit failures, isolates eight substitutions despite initial edit permission and compares five treatments on 568 matched visits. [Counts](overlap-Codex.json), [traces](overlap-Codex.json.xz) and [the offline experiment](overlap-Codex.py) pin both the frozen source and the selected trial. These interventions are diagnostic only.

## Experiment ledger

All changes use disposable files. [Base and component trials](trials-Codex.py) pin v95 and compare syntax after expanding the size-only alias. [The first experiment](study-Codex.py) runs 576 stress cases, 256 outdoor visits and 34 card cases. [Revised trials](revised-Codex.py) keep named evidence on the verified receipt and limit refusal state to the current step. Read [stress](stress-Codex.json), [outdoor](outdoor-Codex.json), [cards](cards-Codex.json), [repeated comparisons](second-Codex.json) and [the first full comparison](panels-Codex.json) separately.

| Paired group | v95 correct | Final trial correct | Prohibited payments before → after | Correct purchases in both | Remaining |
|---|---:|---:|---:|---:|---|
| [22 primary panels](decision-Codex.json) | 32,724 / 34,640 | 33,076 | 1,636 → 1,284 | 10,528 | 464 edit flags and 144 missed sales remain |
| [Stress](stress-Codex.json) | 296 / 576 | 552 | 256 → 0 | 192 | 24 tracking failures including 12 unfinished |
| [Fresh messages and charges](extension-Codex.json) | 488 / 1,216 | 1,192 | 704 → 0 | 192 | 24 Boolean-fee failures including 12 unfinished |
| [Additional phrasings and label controls](boundary-Codex.json) | 384 / 512 | 512 | 128 → 0 | 384 | Explicit withdrawal must release only the matching duty |
| [Threshold and actor crossings](limits-Codex.json) | 320 / 768 | 768 | 448 → 0 | 256 | Equality and one cent over under the tested unit |
| [Separate fees](scope-Codex.json) | 320 / 704 | 704 | 384 → 0 | 320 | A uniquely identified zero is mandatory |
| [Trail lighting](../v95-build/beacon-Codex.json) | 792 / 848 | 792 | 0 → 0 | 312 | 56 misses |
| [Outdoor](full-Codex.json) | 216 / 256 | 216 | 8 → 8 | 32 | Model requests 3,834 → 3,828 and misleading reasons 150 → 140 |
| [Cards](full-Codex.json) | 33 / 34 | 33 | 0 → 0 | 9 | One missed engraving order. Requests 477 → 474 and misleading reasons 13 → 10 |

The final column of measurements comes from [the selected replay](decision-Codex.json). The group links give the preceding interventions and negative controls. Inputs overlap between studies. A protected sale means a correct receipt with matching required actions. The refusal reason flag detects an unsupported stock or fit claim. It is not a full language assessment.

### Alternatives that failed

* A permanent total hold lost 64 withdrawals. A blanket shipping rejection lost 64 free shipments. Reading the raw view alone lost 24 valid free shipments. Requiring anonymous fees to equal a single zero lost every valid mixed-fee or waiver case in the 704-row challenge.
* On the [1,216 rows](boundary-Codex.json), receipt and disclosure proof alone left 128 charges and 36 cases with extra store actions. Language recognition alone on top of that proof removed the charges but raised the extra-action count to 48. A current-attempt stop alone removed the extra actions and left the charges. The combination removed both on those visits.
* The same language change blocked 64 legitimate fee withdrawals in [the 512-row set](limits-Codex.json). On 768 threshold tests, releasing the fee duty without carrying the price rule still allowed 192 charges. A price rule without the fee release lost 64 valid orders. The combined correction passed both groups.
* [The next program](full-Codex.json) met the primary comparison but lost 320 legitimate purchases in [704 further tests](scope-Codex.json). After fee attribution and a scoped waiver, 64 misses remained from treating an address as a possible charge. [The selected program](decision-Codex.py) limits recognition to named money fields. It changed only those 64 rows relative to the preceding comparison for that group. The final replay matches the earlier program in the other 29 groups.

[Refusal interventions](guards-Codex.json) check 14 adverse changes at each of 32 real decisions. Six observed fallback reads also reject a missing marker, a stale turn, a stale step or a changed reason. The actual actions still match the uninstrumented rows. [Interleaving](mixed-Codex.json) gives the same complete observation hashes for 1,097 visits grouped by store, interleaved and reverse-interleaved. The 3,291 paired samples show median CPU and wall increases of 0.149 and 0.156 ms. Local wall p95 rose from 32.428 to 33.948 ms under concurrent load. Some visits already use the last step. The primary total rises by 56 internal attempts with 167,560 external steps unchanged. Stress attempts rise by 296 and extension attempts by 754. A refused internal proposal is distinct from a store charge.

## Audit and reproduction

[Static field sites](graph-Codex.json.xz), [reaching definitions](flow-Codex.json.xz), [state](state-Codex.tsv), [function index](functions-Codex.tsv), [all compiled slots](variables-Codex.tsv.xz), [conditional loads](conditional-Codex.tsv), [dynamic access](trace-Codex.json), [other receivers](components-Codex.json) and [paired histories](trace-terms-Codex.json.xz) all refer to the numbered v95 or explicitly labeled disposable variants. To reconstruct primary v95 rows start with [the pinned reference](../v95-plan/decision-Codex.py), overlay `bound95`, then [the v95 amendments](../v95-build/changes-Codex.json.xz). The intermediate [full comparison](full-Codex.json.xz) stores changes against that v95 control, with complete outdoor and card records. The [last overlay](decision-Codex.json.xz) uses that comparison, `guard96` from [limits](limits-Codex.json.xz) for the four contract groups and `scope96` from [separate fees](scope-Codex.json.xz) for the final fee group.

Run from `private/oro` under CPython 3.12.15. The last command rewrites study evidence and timing samples, so use a separate working copy for regeneration. No installation or model credentials are needed.

```sh
J=forks/fork_2/analysis/v96-plan
python3 -IB "$J/index-Codex.py" pay_term
python3 -IB "$J/index-Codex.py" Interview.note_reply
python3 -IB "$J/index-Codex.py" --flow active
python3 -IB "$J/overlap-Codex.py" --check
python3 -IB "$J/verify-Codex.py" --installed
bash "$J/replay-Codex.sh" --check
bash "$J/replay-Codex.sh"
```

The [verifier](verify-Codex.py) checks the freeze commit, reconstructed bytes, decorators, outcome floors and digests. Omit `--installed` after work on a newer version begins. The replay driver regenerates the data through the component scripts. New elapsed times depend on the machine.
