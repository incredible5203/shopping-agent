# X0: the dialogue and evidence orchestrator

X0 is the X family's first agent (`mixed_adaptive`). It reads the shopper's request, searches and opens listings,
asks the shopper about observed properties, judges evidence and finishes with an order or a decline. It has no
parent.

**Working source and build.** These stay where the gates and tests read them (AGENTS.md, "Version directories for
forks and X agents"):
- working source: `implementations/mixed_adaptive/agent.py`;
- build artifact: `miners/03_mixed_adaptive/agent.py`, written by `prepare_miners.py` or, while S and M are frozen,
  `notes/six-candidate-r19-remediation/build_x0_only.py`;
- release step: `release_x.py X0` writes `release/x0/agent.py` and `release/x0/release.json`. `release/x0/` stays as
  the release step's working output. When a version completes, its release artifact is copied here as the next
  `agent_vN.py`, and `release.json` feeds `agent_vN.json`.
- identity: registry-owned (`miners/registry.json`, `notes/six-candidate-r19-remediation/identities.json`); the
  release artifact carries none.

**Former paths.** None: this directory was created on December 9, 2026. Submissions stage `xfamily/X0/agent_vN.py`
by hash, never `release/x0/agent.py` or the `miners/` file.

## Versions

| Version | Completed | Build commit | Identity | Bytes | SHA-256 | Gates | Paid evaluations | Submissions | Status |
|---|---|---|---|---:|---|---|---|---|---|
| v0 | 2026-12-09 | `50aeef122` | `mixed_adaptive.orchestrator.v33` | 808,894 | `92cf324104b0f1596b990071444f425b9553c1ce33c38d96564565586b305d07` | built before the release gate; carries a module header, 182 docstrings, 407 comments and identity constants, as submitted | R19 run7-x0v32-30 (same program); replica run2-x0v33: 0/30 | ridge/hot3, `find_goods`, `06b19439-9274-763b-8000-f3946ec62b13`, ACCEPTED, qualifying 0.0 ([ledger](../../notes/submissions/x0-v33-hot3-2026-12-09/)) | submitted and accepted; superseded |
| v1 | 2026-12-10 | `7feafc5e1` (release `fbb54fe4d`) | `mixed_adaptive.orchestrator.v39` | 839,817 | `15abb9694c41cf320c3342ae64da9276bea19a5dd50235271c8025099c530cc5` | `release/x0/release.json` at `fbb54fe4d`: all 12 gates pass; v38 verification review fixes (D35); shared corpus 342/736 | sealed run `x0-v1-sealed` (2026-12-10 11:44 UTC): **0.0**, 30 of 30 did not finish; key total $0.155; see the R19 record, section 69 | none | failed its sealed run; not submitted |
| v2 | 2026-12-10 | `bce1f12bd` (release `d03b7b2f2`) | `mixed_adaptive.orchestrator.v40` | 860,581 | `66781bf0dae0ac4deda381436815fd258e290beadb4b36902f93f65da3574954` | `release/x0/release.json` at `d03b7b2f2`: all 12 gates pass; finish without a valid plan, real output shapes, schema-built calls; shared corpus 336/736, interface set 110/360 varied | D37 real-output check, then the sealed run | none | frozen candidate |

**Status: retired by D40 (December 10, 2026).**

- v2's D37 real-output check had 2 correct out of 10, with 4 wrong declines and 2 wrong orders (R19 record, section 78).
- No further sealed run or build follows.
- The version files and records stay as history.

## History (builds without a version file)

- **Not a version:** `release/x0/agent.py` at `d92fb60b9` (`841b1c48…`), a release build of v33 that was never
  submitted; it also fails the prompt identity rule.
- **v19 `mind`:** submitted on ridge/hot3 on December 6, 2026 (`06b15a90-6e9f-76a1-8000-a4a644aeddb0`, 562,631
  bytes; [ledger](../../notes/submissions/primary-v19-4520891/)).
- **R19 internal builds v24-v32:** recorded in the
  [R19 remediation record](../../notes/six-candidate-r19-remediation.md) and its `x0/` package records; v25, v26,
  v27 and v32 were paid-evaluated (`notes/submissions/r19-paid-eval-2026-12-08/`).
- Earlier identities (v11-v23) are in the R10-R18 remediation records listed in AGENTS.md.
- **R20 builds without a version file (December 9-10, 2026):** v34 (`a75019da7`, code-first control; reviewed, not
  submitted), v35 (`e5d2b35d1`, the plan-and-execute rebuild), v36 (scratch only, superseded), v37 (`b7e64d246`),
  v38 (`ff09eadb5`). Records: `notes/six-candidate-r19-remediation/x0/x0-r20-package1.md` to `x0-r20-package3.md`
  and their reviews.
