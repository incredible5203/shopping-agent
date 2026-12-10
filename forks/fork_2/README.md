# fork_2: fork of Sasu v1

| | |
|---|---|
| Forked miner | Sasu v1, agent version `06b0b206-c76e-7149-8000-8b5db213d16e` (miner hotkey `5GUMXBevY9ScznPbtyUvpkVnDVxkjp9uhT5iDQQZ3qVQKV2X`) |
| Source bytes | 698,490 bytes, SHA-256 `26eb813c776cab1e9767b20b48d13eea724549803a1bdbd1495f26bf9494c14a`; no comments and no docstrings |
| Release observation | submitted 2026-11-28 18:41:48 UTC; `code_available_at` and `released_at` 2026-12-03 18:41:48 UTC on the public agent-version API; downloaded 2026-12-09 15:02 UTC through `/v1/public/artifacts/download-url` |
| Unmodified original | [`winners/research/consistency-2026-12-09/sources/06b0b206-c76e-7149-8000-8b5db213d16e/agent.py`](../../winners/research/consistency-2026-12-09/sources/06b0b206-c76e-7149-8000-8b5db213d16e/agent.py), kept byte-for-byte |
| Working source | `forks/fork_2/agent.py`, created 2026-12-09 from the public Sasu v1 bytes (SHA-256 `26eb813c…`, unmodified so far). Built and gated with `python3 -I forks/fork_1/build_fork.py --line fork_2`; identity matches inherited from the source (its own names, such as `param` and `tally`) are reported separately and only matches the fork adds fail |
| Former paths | none |

**Status (2026-12-09, 23:30 UTC):** the baseline is measured and the plan is revised
([section 9](plan-2026-12-09.md#9-revision-after-the-baseline-measurement-december-9-2026-2330-utc)). No package is
built yet, and no version is complete, so there is no version file. Version 0 will be the first completed build
(AGENTS.md, "Version directories": a line never submitted starts from its latest completed version).

- **Plan:** [plan-2026-12-09.md](plan-2026-12-09.md).
- **Selection analysis:** [consistency analysis](../../winners/notes/2026-12-09-consistency-selection.md).
  Sasu is the most consistent line over races 40-48: mean percentile 0.15, top quarter in 8 of 9 races, top 5% in
  both shock races. Its race-48 version, `sasu_v8`, is hidden until about December 13.

## Unpublished code: a `sasu_v8` copy (not used)

- **Receipt.** An untracked file `forks/fork_2/sasu_v8.py` (713,705 bytes, SHA-256
  `707b95125eee7ff5959c8b92a2da4d8e255c0061e7f930a5b9a184ad7e3cde12`, owner root) appeared in the working tree at
  16:31 UTC on 2026-12-09. Per the user, a colleague provided it as Sasu's race-48 version, whose code is not yet
  public (release expected around December 13).
- **Handling** (Kevin's review, U6; the user's instruction at 16:50 UTC):
  - It was moved out of the repository working tree, unopened, to
    `/work/_tensor/oro/quarantine-unpublished/sasu_v8-707b9512.py` (directory mode 700). Its hash was checked
    unchanged after the move.
  - It is never committed.
  - It is not a base, reference or control for fork_2 before its public release.
- **Sessions that opened it.** The fork session has not opened it. It computed the SHA-256 only, as Kevin's review
  did.
- **Binding check 2.** The fork session tried to make `team_check.py` compare candidates with this file. That would
  have meant programmatically reading another miner's unpublished code, and the session's permission check refused
  it. The comparison is therefore not in place. Whether and how a gate may read the file is the user's decision.
  Until then, the clean-room rule is the safeguard: no fork_2 code is written from it.
- **After release.** Download v8 through the public API and record its release observation. Compare the public bytes
  with the pinned hash, and only then decide the re-base, from the public bytes.

## Strengths and weaknesses (rule 2), with the baseline

No paid call was made. The evidence is in [analysis/](analysis/); the decisions are in
[plan section 9](plan-2026-12-09.md#9-revision-after-the-baseline-measurement-december-9-2026-2330-utc).

| | Finding | Evidence | Decision |
|---|---|---|---|
| Strength | Reads race-48 text records | 99.8% of 88,622 text rows absorbed; shape learning can run on 98.7% of result pages | Keep |
| Strength | Guaranteed finish | `sasu_v8` in race 48: no unfinished episode, no budget exhaustion | Keep, and make it buy (P-A) |
| Strength | Lineage leads the field | `sasu_v8`: single items 40.0% (field 31.7%), several items 6.7% (field 3.0%) | Base stays Sasu |
| Weakness | Decline as the default ending (R1) | `sasu_v8`: 27 of 90 episodes declined, all failed; partial and empty carts and refused final checkouts decline in v1 | P-A |
| Weakness | Literal value matching (R2) | A value that restates the property's word is a gap that blocks checkout and fills | P-B |
| Weakness | Items merged or counted by shelf (R3) | `merge_twins`; `missing_items` counts lines | P-C |
| Weakness | Hidden requirements not drawn out per item (R4) | Within task, a revealed requirement goes with −25.9 points of process misses and +11.6 points of passes | P-D |
| Weakness | Fixed 300 s schedule (R5) | `task_seconds = 300.0`; 60 calls shared by all items | P-E |
| Not a loss | Wrapped observations (W1) | No wrapped result page in 360 race-48 episodes | Dropped |
| Not a lever | Pacing handling (W2) | Pacing complaints: −0.1 points of process misses within task | Only a plain re-ask after confusion (P-D) |

## Packages in progress (plan section 9)

| Package | State | Evidence |
|---|---|---|
| P-A. Whole basket, then buy | Done in the working source. <ul><li>The fill paths take each item's best-evidence listing: proven first, then one that nothing rules out</li><li>A decline call with a sound cart checks out instead</li><li>The decline hold no longer lets a sound cart decline</li><li>A refused last checkout rebuilds the cart once and checks out again</li></ul> A listing is ruled out when: <ul><li>it is out of stock or over a price limit;</li><li>it states an excluded value;</li><li>the property's own attribute holds another value;</li><li>other listings of its shelf state the requested value verbatim and it does not;</li><li>or it leaves the property unstated while at least a tenth of the shelf's read listings (and at least one) state it</li></ul> | <ul><li>[`checks/finish.py`](checks/finish.py): 12/12 (Sasu v1: 7/12; its five misses are all buyable cases)</li><li>[`checks/decline_tasks.py`](checks/decline_tasks.py): the three decline-correct qualifying tasks rebuilt from real records, all still decline (Sasu v1: 3/3)</li><li>Unstated threshold from [`analysis/unstated_judge.py`](analysis/unstated_judge.py): an unstated required field was judged unmet in every order whose aisle states it for 2% or more (55 of 56), and met only where 1% states it</li></ul> |
| P-B. Value matching by meaning | Done in the working source. <ul><li>An attribute named exactly as the property decides; looser names decide only without one</li><li>Text in parentheses and words restating the property or key are not required</li><li>An exclusion is proven when the property's own value holds none of the excluded values</li><li>A bound is proven when the stated amount is inside it</li><li>Word forms that differ only in a short ending match ("embroidery", "embroidered")</li><li>A wanted word right after "not", "no", "non" or "without" in the listing's value is not held</li></ul> | <ul><li>[`checks/value_match.py`](checks/value_match.py), [output](analysis/value_match.out): requirements from the paid run-25 plans for the 30 qualifying goals, listings and verdicts from the replica</li><li>Judge-accepted listings proven: 96 of 112 (Sasu v1 and P-A: 66), wrongly ruled out 1 (P-A 6)</li><li>Rejected listings (request not met) ruled out: 75 of 84 (P-A 72), proven 7 (9)</li><li>Fill pick on the 27 tasks with a fitting listing: correct 17 (P-A 16, Sasu v1 9; v1 picked nothing in 12); the 3 decline-correct tasks still pick nothing</li><li>`finish.py` 12/12, `decline_tasks.py` 3/3</li></ul> |
| P-C. Items by identity | Done in the working source. <ul><li>Coverage counts items, not lines: an item is missing when no held line belongs to it, even if none of its listings was seen</li><li>At the finish, several listings held for one item become one line, the best-ranked</li><li>Items of one shelf merge only when their names share a root, or both names are words of the shelf's name (a department the brief split in two)</li></ul> | <ul><li>Race 48: 78 of 78 passing multi-item orders took their lines from different categories; 15 of 1,360 multi-line orders, all failed, put two lines in one category. So the measured loss is small, and the package stays small</li><li>[`checks/finish.py`](checks/finish.py) 13/13: two lines for one item and none for the other now end with one line each (P-B bought both cardigans)</li><li>[`checks/items.py`](checks/items.py) 5/5 (P-B 4/5: merged a cardigan and a hoodie of one shelf)</li><li>`decline_tasks.py` 3/3; `value_match.py` unchanged</li></ul> |
| P-D, P-E | Not started | |

**Gate.** The fork_2 gate (`build_fork.py --line fork_2`) finds no identity string, explanatory text or security fault.
After P-B, structural Jaccard against the public Sasu v1 source is 0.967. The prompts are still the source's own
(prompt Jaccard 1.0), so the tool's 0.98 ceiling still fails on prompts. The fork rules
replaced numeric ceilings with the ORO-aligned checks, but the R3 rejection at 0.95 is a caution. The amount of change
is decided at freeze.

## Versions

None yet.

## History

None yet.
