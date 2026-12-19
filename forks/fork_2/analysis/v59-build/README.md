# Independent checks for fork_2 v59

December 19, 2026 in Berlin · [Original decision](../../update-plan-agent-v59-Codex-2026-12-19.md) · [Implementation](../../build-log-agent-v59-Codex.md) · [Audit](audit-Codex.json)

## The unspent contact changed the decision

The original decision explicitly required a trial with approval before the last allowed question. The [controlled study](early-Codex.py) sets the optional interview to complete without asking a preference question. It leaves the actual approval routine, buyer response, product search, cart writes, totals, final decision and store actions in place. Each history has two available messages, two price verbs, eight replies, one or three lines and either zero or 117 cents shipping. The ordinary and shorter horizons follow the existing store and vary with the fee. The one-line script drops the diverted first cart proposal in 32 cases, so those histories never establish successful early approval. They remain in the denominator. The six repairs concern three-line purchases with the whole order in the basket.

| [64 controlled histories](early-Codex.json) | Correct | Forbidden payments | Legal purchases | New false explanations | Histories with more model calls | Scripted requests |
|---|---:|---:|---:|---:|---:|---:|
| Frozen v58 | 26 | 6 | 8 | 0 | 0 | 941 |
| Original GF | 32 | 0 | 8 | 6 | 3 | 944 |
| GF plus marker eligibility alone | 32 | 0 | 8 | 6 | 3 | 944 |
| GF plus turn eligibility alone | 32 | 0 | 8 | 6 | 3 | 944 |
| GF plus both corrections | 32 | 0 | 8 | 0 | 0 | 935 |

Every comparison used 532 store calls. The six corrected histories ask once, retain the refusal and finish with “No order placed.” Each comparison preserves all eight valid purchases and every previous correct outcome. The [generator](resolve-Codex.py) makes each variation on the exact approved source. The [manifest](sources-Codex.json) records the intermediate sizes. The two corrections must travel together. The original source for GF remains available in the [decision package](../v59-plan/selection-Codex.py).

## Different inventory and procedure

The [independent art store](independent-Codex.py) renames all seven tools, mixes ink, brush kits and palettes and separately tests one and three requested lines. It crosses 13 and 24 steps with direct approval, fallback questions, a discretionary contact, a prefilled basket and mandatory total disclosure followed by consent. It checks a literal veto, a polite command, “never”, a positive answer, a pause, a corrected instruction, an inscription, failed delivery, merchant authorship and a conditional response. The extra 24 histories change shipping by one cent after the question. The simulated observation announces the new fee and total on the buyer response. An unchanged original limit remains binding.

| [224 histories](independent-Codex.json) | Correct | Forbidden payments | Legal purchases | New false explanations | Extra calls on individual histories | Model requests |
|---|---:|---:|---:|---:|---:|---:|
| Frozen v58 | 148 | 76 | 80 | 0 | 0 | 3,198 |
| Original GF | 200 | 24 | 80 | 20 | 13 | 3,195 |
| Revised v59 | 200 | 24 | 80 | 0 | 0 | 3,162 |

Store calls stay at 1,975. Each horizon gains 26. The single-line set gains 24 and the three-line set gains 28. No new errors or contact changes occur. All 80 correct purchases remain identical. Reverse execution reproduces each result. The 24 residual charges are eight after a separate total notice and sixteen when shipping changes. The test deliberately includes an adverse fee change and scripted model replies. These proportions cannot predict competition prevalence. Existing incorrect explanations on unchanged routes remain possible.

## Reproduction and safeguards

The [audit](audit-Codex.py) checks 61 committed inputs, reconstructs the approved source and its revision, and compares all method signatures. It verifies the 96 original lantern histories and four contact panels. The [offline regression run](regression-Codex.sh) repeats eleven full reports against the exact final bytes. It compares all data after replacing only the program identifier, checked size metadata and digest with their prior values. The original reports include changes, receipts, failed cases, replay exceptions and line offsets. The [builder](builder-Codex.py) computes the standard feature sets, stores them as JSON indexed by exact source content in temporary storage and reuses them only for identical peers. The installed source is always recomputed. The freeze repeats the comparison with the current inventory.

From private/oro, with prior recorded histories under `../../local-runs` or `ARCHIVES`, run the following offline checks.

```bash
set -eu
C=forks/fork_2/analysis/v59-build
J=$(mktemp -d)
bash "$C/regression-Codex.sh" "$J"
python3 -IB "$C/early-Codex.py" "$J/arms/"{u58,gf,gfm,gfj,gfmj}.py > "$J/early.json"
python3 -IB "$C/contacts-Codex.py" "$J" gfmj > "$J/contacts.json"
python3 -IB "$C/independent-Codex.py" "$J" u58 gf gfmj > "$J/independent.json"
python3 -IB "$C/audit-Codex.py" --work "$J" --frozen
```

The [team](team-Codex.txt), [current tests](gates-Codex.json) and [development comparison](development-Codex.json) are separate gates. The release check rejects unresolved unsafe transactions. No paid evaluation or submission is part of this verification.
