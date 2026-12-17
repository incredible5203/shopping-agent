# Evidence for the fork_4 v2 plan

[Decision and rollback gates](../../update-plan-agent-v2-2026-12-17.md) · [Standing procedure](../../AGENTS.md) · [v1 controls](../v1-build/README.md)

All trials use the local v0 copy or the pinned v1 distribution and offline proxies. [proposals.py](proposals.py) materializes temporary substitutions in `/tmp/oro-f4-v1/v2-research`. The transformer preserves rejected alternatives so a reviewer can reproduce the negative results. Its literal patterns are diagnostic shortcuts. No trial is a submission artifact. The implementation needs general handling of action, object, terms and changes, followed by new independent checks.

## Reading the comparisons

- Each JSON table has a fixture digest, one-based row keys and results by source hash. `granted` and `blocked` count correct outcomes of each kind. `misses` are lost legal orders, including pre-existing failures. `unsafe` lists payments that should have been withheld. `lost` and `gained` are paired changes from v1. A blank loss list can coexist with many outstanding failures.
- `original` runs 16 wordings under two readers and two step limits. `challenge` runs 36 wordings at two limits. `transfer` runs 16 wordings under two readers. The script checks protocol and equal decisions by row before collapsing settings. Request totals include all repetitions and ungraded observations. No additional independent examples are credited for repetition.
- A `_tx` result comes from a seeded state with no remaining model credit. It grades the actual tool sequence. A blocked transmission in these tests cannot establish successful episode termination. The remaining panels use the normal agent entry point, simulated stores and scripted model replies. No captured model transcript was reused past a changed input.
- Distinct panels share mechanisms and fixtures. Do not sum their successes into an agent score. The fixed clocks and mock fees support controlled call comparisons. They cannot establish production latency, prices or quality.

## Experiment history

| Evidence | Intervention and reason for keeping the record |
| --- | --- |
| [First ablations](observations.json) | `more` expands acceptance, `stop` adds exclusions and `both` combines them. `scope` was fixed before opening the USD challenge. `bound`, `terms` and `exact` test whole-reply matching, price predicates and scoped exclusions. `neutral` changes only annotations. `economy` adds the longer recovery guard. `combo` combines it with `exact`. |
| [Transfer and revision](followup.json) | `combo` first faced the EUR transfer, `adapted` first faced the 22-case mug panel and `candidate` first faced the 15-case CAD panel. The CAD panel exposed one lost v1 order and three missed changes. `amend` and `intent` separate those branches. `core` is their union. `trial` adds the longer guard and reached 900,009 bytes. |
| [Preservation challenge](boundaries.json) | `core` lost 11 existing successes. `initial`, `later` and `split` compare an incremental initial reader and later-message handling. `scoped` and `safe` correct receipt delegation and unsupported price qualifiers but lose a valid reference to the old quote. `shared` measures common prompt rendering. The names identify experiments only. |
| [Selection](selection.json) | `reference` restores a matching reference to the actual question. `later` isolates subsequent changes. `plan` combines these two with annotation aliases. `with_cost` adds the broader retry rule. Its 900,414 bytes fail the size limit. |
| [First combined comparison](compact.json) | `spent` skips the optional restart only after contact is exhausted. `compact` combines that rule with `plan`. This narrower option leaves the no-proof calls untouched. The subsequent independent audit ruled out this combination. |
| [Existing suites](preservation.json) and [smaller option](compact-guards.json) | Fresh runs of nine v1 suites. Exact hashes exclude the source digest. Other rows record each changed call count or mock charge, and require equality of the remaining recorded fields. The order totals include 13 seeded rows only where explicitly indicated. Full-episode counts exclude them. |
| [Calls](spend.json) and [repricing](price-recovery.json) | A trace hook isolates the second loop for diagnosis. Later trials test the actual branch in `finish`. Blanket suppression removes legitimate edit, enum and reapproval paths. |
| [Questions](topic-contrasts.json) | Cooperative, width-sensitive and tool-length-limited shoppers with unchanged interview controls. The original eight cases overlap with the larger experiment. |
| [Unseen audit](audit_final.py), [v1](audit-v1.json) and [compact](audit-compact.json) | First response to 12 new cases. One lost v1 order and two stale payments block this option. |
| [Revised plan](recheck.json), [preservation](rechecked-guards.json) and [parameter variants](invariance.json) | `named` checks consent to a named product, `amended` checks changed terms. `binding` combines both. `bounded` adds exhausted-contact handling. This is the selected planning scope. Expansion by SKU, price, currency and category tests transfer of the same intents. It does not create new independent phrasing. |
| [Static checks](static.json) | Local v1 originality scanner on the two earlier and two revised size-feasible planning sources, with individual peer rows omitted. Peer inventory can change. A release must recheck the actual committed build. |

The initial challenge, transfer, mug and CAD sets were independently authored. Their first tested source hashes are in the corresponding experiment tables. Subsequent comparisons reuse these now-visible cases. The final plan cannot claim a blind score on them.

The archived USD challenge and EUR transfer scripts each omit a single trailing blank line from the initial fixture. Source hashes in the JSON refer to the archived copies. Restoring one newline gives the original SHA-256 values `7bc4172bcce30330aa5293eed5f8a7e0d26ab1edc773291843920b1e49d149de` and `60ff67311d6aafa664aad05d71f9e09d3ae439593bd49e22000fe07a19eaa698`. The ASTs and compiled code objects were equal.

## Reproduce from private/oro

Use a checkout containing this plan and the pinned v1 distribution. If the working version has since advanced, use a separate checkout at the planning commit. The input hash checks intentionally fail on changed source bytes.

```sh
p=forks/fork_4/analysis/v2-plan
python3 -IB "$p/verify.py"
bash "$p/replay.sh"
```

The first command checks source pins, fixture hashes and cross-table invariants. The second runs the scripted tests and compares fifteen complete outputs byte for byte. It may take several minutes. For the selected comparison alone use `python3 -IB "$p/recheck.py"`. For full rows on one fixture, pass the desired generated source to [consent_challenge.py](consent_challenge.py), [consent_transfer.py](consent_transfer.py), [final_panel.py](final_panel.py) or [new_store.py](new_store.py).

The static sweep is separate because the peer inventory evolves. Verify the source hash and size before interpreting the scanner. Compare the returned JSON after dropping `team.peers` to the stored object for each label.

```sh
p=forks/fork_4/analysis/v2-plan
python3 -IB "$p/proposals.py" plan compact binding bounded
for label in plan compact binding bounded
do
    python3 -IB "$p/../v1-build/originality.py" "/tmp/oro-f4-v1/v2-research/$label.py" --cache /tmp/oro-f4-v1/fingerprints --workers 2
done
```
