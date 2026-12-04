# Versioned miner candidates for Wesley review

The three completed current candidates are available on `master` under the
requested `agent_v1.py` filenames. Each review file is byte-identical to its
family's current standalone `agent.py` and implementation source. This delivery
packages the completed semantic/recovery update; it introduces no additional
functional refinement. Wesley's review is pending.

| Family | Review target | UTF-8 bytes | Headroom below 900,000 bytes |
| --- | --- | ---: | ---: |
| Single precision | [agent_v1.py](../miners/01_single_precision/agent_v1.py) | 197,752 | 702,248 |
| Multi optimizer | [agent_v1.py](../miners/02_multi_optimizer/agent_v1.py) | 180,792 | 719,208 |
| Mixed adaptive | [agent_v1.py](../miners/03_mixed_adaptive/agent_v1.py) | 371,771 | 528,229 |

The [review manifest](../miners/review-candidates-v1.json) records full SHA-256
digests, implementation IDs, development baseline identities, static/model
checks and Git-bound build inputs. Source commit:
`f7ef2c8a4fa2147b23903d3aa3bd474a69adab65`. The miner implementation itself is
unchanged from `bc9b6d4`; the completed checkpoint is `dd7884b`, tagged
`semantic-recovery-ready-v1`.

`agent_v1.py` means review delivery version one. It is separate from the
immutable, older development base at `baselines/v1/agent.py`. The review files
are standalone copies with the existing `agent_main` entrypoint and each
family's existing policy. They do not add active registry entries or submission
families. The active family count remains three. Existing `agent.py`, registries,
family READMEs, frozen bases, mixed control and historical evidence are preserved.

## Reproduce and verify

Run from `private/oro` on `master`:

```bash
python3 prepare_review_miners.py --version v1
python3 prepare_review_miners.py --version v1 --check
```

The dedicated review packager uses the existing readable-source build and
validation helpers. It checks all three families, their active registries,
committed source provenance, frozen bases, mixed control, model policy and
strict byte limit before any review output is written. Repeating the command
preserves identical files and reuses the recorded source commit even after the
delivery is committed. A changed review file or conflicting manifest causes
failure before any output is written. Symlinks and hardlinks cannot redirect
generated writes into existing miners or preserved controls.

When a later approved functional update is ready, edit the corresponding
`implementations/<family>/agent.py`, rebuild the active artifacts and commit the
build inputs. Use a new review version, such as `--version v2`, to retain the
original reviewed bytes. An existing version is never overwritten by the
packager. The source Git commit applies to the inputs; the new review packager
has its own hash binding in the manifest and is delivered in the packaging
commit.

## Validation and review scope

All **50 focused offline tests passed**, covering the review packager and the
existing standalone/independent builder contracts. These include direct imports
of all three delivered `agent_v1.py` files and execution through `agent_main`:

- Single and multi complete a scripted purchase with explicit shopper approval.
- Mixed recovers from cart stockout, removes the unavailable item and purchases
  the verified alternative.
- All three issue only the approved model requests with their explicit
  non-thinking controls in these scripted executions.

The read-only delivery verifier passes with exactly three active families.
All 56 file bindings in the completed semantic/recovery checkpoint remain
unchanged. Repeat builds and `--check` preserve the review bytes. See the
[validation record](review-candidates-v1-validation.json) and
[raw focused test report](review-candidates-v1-suite.xml).

The earlier 1,393-test joint gate belongs to the identical implementation bytes;
its original evidence remains in the [implementation record](semantic-recovery-update.md).
The 50 tests above are the checks run for this packaging delivery. No new live
score, provider acceptance, billed model behavior or measured refinement benefit
is established by this build.

For review, identify each target by filename, implementation ID and SHA-256 from
the manifest. Assess the exact input/tool contract and reachable entrypoint for
each finding. Preserve the existing semantic, authority, approval, final-cost,
stock, recovery and budget guarantees while assessing the proposed family
refinements in the [branch plan](miner-branch-counts.md). The remaining behavioral
limits are unchanged from the [completed update](semantic-recovery-update.md).
Record Wesley's findings separately so the delivered review snapshots stay
reproducible.
