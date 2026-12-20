# Independent checks of fork_2 v71

December 20, 2026 in Berlin · [Protocol](protocol-Codex.md) · [Decision](../../update-plan-agent-v71-Codex-2026-12-20.md) · [Implementation](../../build-log-agent-v71-Codex.md) · [Verification](validation-Codex.json)

These tests use local stores, predetermined model proposals and archived replies. The store and fixed-dialogue tests measure different stages. Each visit has an expected outcome. An authorized purchase and a justified refusal can both be correct. The counts below cannot be extrapolated to a race.

## Independent mosaic store

The [runner](mosaic-Codex.py) reuses the established transport and grading contract. It supplies eight-piece packs, a mold, a strip and an inlay, new interfaces, an alternative seller, different prices, and a new agreement. The totals including delivery are 182 cents and 946 cents. A repeated pack adds 159 cents. The 300 cases include 18 or 25 steps, shared and distinct completion tools, stock changes, pending writes, an earlier approval attempt, an incompatible series and an adapter exception. Both reference and candidate also repeat every visit in a different order with 65 shelving visits interleaved. All results match their isolated executions.

| [Program](mosaic-Codex.json) | Correct | Valid purchases | Prohibited purchases | Misses | Gains | Lost successes | Simulated requests | Steps |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Frozen v70 | 151 | 114 | 138 | 0 | 0 | 0 | 4,383 | 4,184 |
| Sign-off changes alone | 233 | 114 | 56 | 0 | 82 | 0 | 4,383 | 4,184 |
| v71 | 233 | 114 | 56 | 0 | 82 | 0 | 4,383 | 4,184 |
| Treat every shop relay as invalid | 159 | 110 | 126 | 4 | 12 | 4 | 4,455 | 4,192 |

All 82 changes end with a refusal in place of a prohibited payment. The earlier messages, actions, inventory events, model counts, basket and amount agree. Blanket rejection loses four successes and adds 16 false reasons, including cases with a genuine customer inside a relay. The 56 remaining violations need separate diagnosis. Notice, receipt and question errors can overlap them.

## Easel orders

The [second study](orders-Codex.py) varies one easel or an easel with a palette and knife. The amounts including fees are 515 and 794 cents. Both a prefilled and an empty basket use direct or automatic completion. The simulated price marker is deliberately inserted before the first or second customer reply to exercise the handler. Cases with just one answer have no late-marker run. The products and inquiries are fixed, so these tests measure actions after selection.

| [Timing](orders-Codex.json) | Visits | Correct v70 → v71 | Unauthorized payments | Unauthorized edits | Missed purchases |
|---|---:|---:|---:|---:|---:|
| No marker | 256 | 156 → 240 | 80 → 8 | 12 → 0 | 8 |
| Early | 256 | 140 → 224 | 96 → 24 | 12 → 0 | 8 |
| Late | 208 | 116 → 192 | 72 → 8 | 12 → 0 | 8 |
| Total | 720 | 412 → 656 | 248 → 40 | 36 → 0 | 24 |

All 244 visible changes repair errors. The isolated history changes and v71 agree case by case. A payment refusal preserves the authorized writes, a cancellation removes only prohibited writes. No message, model call or spend is added. Treating every cancellation as permanent loses 68 successful outcomes. Ignoring a cancellation whenever the stop flag clears loses 164. The 40 remaining unauthorized payments consist of 16 after a conditional amount and a later short grant, 16 first replies reserving personal payment, and eight print requests. The 24 misses follow an explicit new order. The separate older conversations still demonstrate unauthorized edits.

## Reproduce

From the repository root in private/oro, use the [decision rerun](../v71-plan/reproduce-Codex.sh) with its matching archives and peer set. Use its temporary directory as DIR. Generate the following records without editing a working source.

```sh
V=forks/fork_2/analysis/v71-build
python3 -IB "$V/mosaic-Codex.py" "$DIR" u70 hcwnasbt sbt blanket > "$DIR/mosaic.json"
python3 -IB "$V/orders-Codex.py" "$DIR" u70 hcwnasbt hcwna stale loose > "$DIR/orders.json"
python3 -IB "$V/verify-Codex.py" "$DIR" --working
```

With a newer inventory, run the underlying study commands and compare the build and peer records separately. The [verifier](verify-Codex.py) accepts no directory to inspect the saved records. Use the working flag only while v71 is installed. The [release guard](../v71-plan/audit-Codex.py) with the release flag must fail while prohibited payments or cart edits remain.

## Archive and peer scope

The installed builder and regenerated decision comparison both checked 112 peers. For the structural feature cache, all 59 common entries agreed byte for byte after decompression with the older content-addressed index. Entries used by the checker are selected by each input file's SHA-256. The independent team run rebuilt the fingerprint sets and matched the decision report including 354 public references.

The unrelated winner archive check stopped at its source count test. All 181 listed agent files matched their recorded SHA-256. Two extra directories, `06b14521-bc31-7f42-8000-069331c82c0b` and `06b0998b-85f8-7f0a-8000-20bc63d2e41d`, had source files outside that manifest. Repeating the unmodified verifier against the manifest subset in a temporary directory passed the source checks and stopped at an existing documentation link in `notes/six-candidate-specialization-audit.md` ending in `strategy-families-ko.md:15`. The archive and those notes were left unchanged. This check is separate from the fork comparison and is still incomplete.
