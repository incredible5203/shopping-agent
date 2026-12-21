# Frozen v96 dependency review and v97 experiments

21 December 2026 in Berlin · [Diagnosis](review-Codex.md) · [Decision](../../update-plan-agent-v97-Codex-2026-12-21.md) · [Frozen control](../v96-build/README.md) · [Verified totals](selection-Codex.json)

## Coverage and limits

| Dimension | Variations used | Limit |
|---|---|---|
| World and order | 22 primary panels, five additional contract groups, trail lighting, outdoor and cards. Compare by store, alternating stores and reverse order in the schedule sample. | Local seller fixtures with prescribed proposals. No official qualifying or main-race score. |
| Inventory and request | Simple single-item purchases, a single item with multiple approvals, a held basket, mixed lines, kits and variants. Catalog choices vary independently from the requested quantity. | New joint controls use nursery goods, lamps and workshop supplies. Other products and links rely on existing regressions. |
| Tools and seller responses | Set versus movement, shared versus separate terminal action, direct and fallback, sparse and detailed records, failed or pending edits, explicit count aliases, stock changes, delayed and contradictory prices | A dispatch probe intercepts the call. Only full episode runs establish an effect at the simulated store. |
| Buyer and language | Approval after an arrival question, absolute and conditional waivers, later buyer instruction, literal card text, seller versus buyer, disputed ceiling, explicit disclosure, free and positive delivery | A later sign-off is independently required by these contracts. Unfamiliar paraphrases remain a measured weakness. |
| Resources and interaction | Tight and slack limits, one or more rechecks, one remaining action, contact count, requests, internal proposals, order effects and CPU | No model continuation, paid execution, network latency or throughput inference. Store groups overlap. |

## Comparative evidence

[The joint replay](joint-Codex.json) compares 39,554 recorded visits by group and exact input against the [physical baseline](../v96-build/physical-Codex.json). Twenty-six groups have equal full observation digests. The only differences are 128 corrected purchases withheld in each of `lamps` and `studio` and 24 corrected quantity records in each of `stress` and `extension`. The latter groups now reach 576/576 and 1,216/1,216. Their 24 previously unfinished visits finish. No selected change loses a correct visit, introduces a new fault, changes an edit or contact, increases an individual store action count or requests another model response. Primary attempts rise by 536 while physical actions remain 167,560.

| Isolated trial on [128 fee cases](quantity-Codex.json) | Correct | Unfinished | Visits with extra actions | Decision |
|---|---:|---:|---:|---|
| Frozen and compact controls | 80 | 24 | 0 | All observations equal |
| Copy only verified counts | 80 | 24 | 4 | Confirmation remains pending |
| Skip enrichment alone | 80 | 24 | 0 | Cannot confirm a count |
| Copy intent on any failed quote | 128 | 0 | 4 | Incorrectly accepts missing and contradictory information |
| Clear the pending edit with verified counts | 128 | 0 | 4 | Removes the repeat-edit barrier |
| Separate the barrier | 128 | 0 | 4 | Still spends extra steps on product details |
| Separate barrier and limit enrichment | 128 | 0 | 0 | Actions 896 → 864, reads 280 → 224 and attempts 1,140 → 1,136 |

[The 304 branch probes](challenge-Codex.json) use 16 observed uncertain reads and 19 variations each. Sixteen valid quotes restore the normal path. Thirty-two valid line sets with unusable money confirm only the basket. The other 256 adverse observations must leave the ledger and pending write alone. Probes include same-step and outdated reads, extra, duplicate or absent lines, inconsistent identities and counts, missing units, Boolean counts, refusal and pending flags. The [joint candidate](challenge-joint-Codex.json) and the [quantity-only candidate](screen-Codex.json) agree on the relevant results.

[Recovery](recovery-joint-Codex.json) varies the timing of the correction, count alias, explicit total, later fee and available steps. It retains all 216 valid sales and improves 264/408 to 360/408. All 48 remaining cases give incompatible counts, including 24 with no terminal action. [Without the final guard](recovery-Codex.json) eight orders take more actions.

[Waiver isolation](waivers-Codex.json) shows that matching a word loses 256 existing successes. A narrow turn-only write fixes 256 existing errors but leaves 256 of 640 follow-up cases wrong. [Retaining the existing wait](window-Codex.json) gets all 640 correct, up from 128. The fee selector alone matches v96 on those visits and the two original panels. The selected reply logic alone and together give identical observations for both panels.

[Additional language controls](language-Codex.json) were written after fixing the joint digest. The outcome improves from 640 to 896 of 1,280 without a loss. The remaining 384 charges come from an indirect question, a conditional instruction about postage and a quoted card message, 128 each. Each group varies context around one wording. These are three uncovered constructions, not 384 independent language discoveries.

| [Both problems in one visit](cross-Codex.json) | Correct / 1,080 | Wrong payments | Tracking faults | Unfinished | Valid payments | Store steps | Internal proposals |
|---|---:|---:|---:|---:|---:|---:|---:|
| Frozen v96 | 264 | 528 | 288 | 144 | 264 | 8,616 | 9,012 |
| Quantity changes alone | 552 | 528 | 0 | 0 | 264 | 8,424 | 9,000 |
| Retained wait alone | 792 | 0 | 288 | 144 | 264 | 8,616 | 10,164 |
| Joint trial | 1,080 | 0 | 0 | 0 | 264 | 8,424 | 10,152 |

[The combined histories](cross-Codex.py) start with a fixed basket, allow changes only and then ask about a ceiling, conditionally waive it or expressly authorize payment. They exclude incompatible quantities, which are measured separately in recovery. A delayed or invalid quote affects the same order. No lost visit, added store step, contact, write or model request occurs. The extra 1,140 internal proposals are a real tradeoff. A new missed ending or larger request budget disqualifies the change.

[Schedule check](order-joint-Codex.json) compares 474 histories across 29 groups three times, including the new recovery seller. All three orders reproduce the same paired observations. Seventy visits improve and five inherited incomplete cases remain. Median paired CPU changes by +0.0132 ms over 1,422 pairs. [Quantity only](order-Codex.json) improves 68 in the sample. The outdoor and card runners use different interfaces and appear separately in the full replay.

## Reproduction

Run in `private/oro` under CPython 3.12.15. [The verifier](verify-Codex.py) rebuilds proposed sources in a temporary directory, validates the numbered control, compares observation digests, reapplies the stored differences to original records and scores the selected changes. [Rebuilding all records](replay-Codex.sh) writes new timings and evidence. Use a separate working copy for regeneration.

```sh
J=forks/fork_2/analysis/v97-plan
bash "$J/replay-Codex.sh" --check
python3 -IB "$J/index-Codex.py" pending_write
python3 -IB "$J/index-Codex.py" Interview.note_reply
python3 -IB "$J/index-Codex.py" --flow active
bash "$J/replay-Codex.sh" --regenerate
```

The [graph](graph-Codex.json.xz), [definitions](flow-Codex.json.xz) and [trace](trace-Codex.json.xz) are pinned by uncompressed digest. The physical experiment summaries pin matching compressed JSON archives. [Quantity variants](trials-Codex.py) and [decision variants](decision-Codex.py) generate disposable sources. The joint archive stores changed observations against v96. For the two primary panels, overlay [the full v96 trial](../v96-plan/full-Codex.json.xz) on the [v95 control](../v96-plan/decision-Codex.py). For the two fee panels use the `base95` and `guard96` layers of [the contract records](../v96-plan/limits-Codex.json.xz). The new seller and language archives retain their baseline rows and changed results. No credentials or external calls are needed.
