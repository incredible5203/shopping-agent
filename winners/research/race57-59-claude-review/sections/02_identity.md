## 2. Evidence, identity, and isolation record

### 2.1 Path substitution

The assignment's base path `/work/_tensor/oro/private/oro` does not exist on the machine used. All relative paths were resolved against `/home/kevin/work/oro/private/oro`, which contains the same tree. The report was saved there.

### 2.2 Entries, sources, and mapping evidence

All races belong to suite 160.

| Race | Race ID | Started (UTC) | Completed (UTC) | Visible qualifier rows |
|---|---|---|---|---|
| 57 | `76fe747a-0bfe-4a87-8728-af072d23d23b` | 2026-12-17 19:00:16 | 2026-12-18 01:31:44 | 145 |
| 58 | `f43c8185-a78c-445d-b3ae-15bd51aa6666` | 2026-12-18 19:00:02 | 2026-12-19 01:33:05 | 142 |
| 59 | `c3f2e235-bbae-48dc-9819-de94bb461a04` | 2026-12-19 19:00:01 | 2026-12-20 01:23:24 | 124 |

| Role | Official version ID | Source reviewed | Bytes | SHA-256 | Mapping evidence |
|---|---|---|---|---|---|
| train v7 (Race 58) | `06b2581b-2712-789e-8000-bb6dcbe84f08` | `forks/fork_2/agent_v48.py` | 899,352 | `b15e1593…5a60a5f86` | Confirmed. Submission receipt `notes/submissions/fork2-v48-emerald-hot2-2026-12-18/receipt.json` records this version ID, hotkey, file, byte count and digest; the file on disk matches. |
| jasmine v1 (Race 58) | `06b25812-331d-7e61-8000-3d6eb3179e6f` | `forks/fork_5/agent_v14.py` | 877,172 | `a945c3f4…e229daf90` | Confirmed the same way from `notes/submissions/fork5-v14-ridge-hot1-2026-12-18/receipt.json`. |
| train v8 (Race 59) | `06b26d36-abea-706f-8000-2f8a448b8448` | **Unavailable** | – | – | In the Race 59 roster. The platform answers `ARTIFACT_NOT_RELEASED`, and no local data file mentions this version ID. No neighboring version was substituted. |
| jasmine v2 | `06b26d3e-cc36-7b07-8000-1d66c1cb6b4a` | **Unavailable** | – | – | **Not a Race 59 entry** (see 2.3). Source also unreleased. |
| fork_2 v73 | none (not submitted) | `forks/fork_2/agent_v73.py` | 899,502 | `c3150ebc…870157954` | Local development snapshot; matches its version record. |
| fork_5 v38 | none (not submitted) | `forks/fork_5/agent_v38.py` | 899,906 | `529b4b2b…5b883cb6` | Same. |
| fork_4 v58 | none (not submitted) | `forks/fork_4/agent_v58.py` | 899,804 | `b09c340c…93234cad` | Same. |
| Markety v1 (Races 57, 58, 59) | `06b241e1-5b34-7543-8000-5084b45da434` | official release | 812,342 | `bb185c6c…30319c9a` | Same version ID, hotkey and version number in all three rosters. The source was downloaded from the official artifact endpoint after its release at Race 59 completion. |

Full digests are in Appendix B.

**Limit on the Markety identity claim.** A platform version ID is one upload, so the same code is the expected reading. The official records hold no source hash, so byte identity across the three races is strongly supported but not independently proven.

### 2.3 Two assignment premises that did not hold

1. **jasmine v2 did not run in Race 59.** Its hotkey appears in none of the 124 Race 59 rows. It became eligible at 2026-12-19 19:01:00 UTC; qualifying closed at 19:00:00 and the race started at 19:00:01. Every "jasmine v2 in Race 59" cell in this report is therefore empty by fact, not by omission.
2. **"Exact submitted Python source" for train v8 is not obtainable** from the platform or the local tree. Its technical assessment is withheld.

### 2.4 What the official records do not contain

The published episode records never include the shopper's opening request (`query` is null in every Race 57 and 58 record and in the Race 59 record inspected), the `opening` object, the tool schemas and descriptions, each task's `max_steps`, the message budget, or the correct final. Two official log artifact types might hold the request. The attempt to check them was blocked by this session's permission system and was not worked around. Nothing was reconstructed.

**Consequence:** this report cannot state why a specific agent failed a specific official task. Failure analysis rests on source code and synthetic offline tests, and is labeled that way.
