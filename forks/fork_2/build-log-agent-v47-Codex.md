# fork_2 v47 implementation and verification

December 18, 2026 in Berlin · [Approved plan](update-plan-agent-v47-Codex-2026-12-18.md) · [Analysis](analysis/v47-plan/review-agent-v46-Codex.md) · [Reproduction](analysis/v47-build/README.md) · [Audit](analysis/v47-build/audit-Codex.json)

**U48 implements only P, D and C from plan commit `3460adfdf7c16ed20d73a08e2ed525be5d16ff1b`.** The working and distribution files match the selected trial exactly. The change adds 316 bytes to [v46](agent_v46.py), for a total of 899,841 bytes with 158 usable bytes left. SHA-256 is `71e6c0c6fb8d7a41eebe60980ac2a5d5bab3bd064ed0b31d1ba7f1ebcdf68778`. All 1,278 signatures and the syntax tree outside `Interview.note_reply` match.

## Three live paths

[The line traces](analysis/v47-plan/trace-Codex.json) report state at the next executed line. Each example below charged 1,625 cents in the old fixture. With v47 the agent prepares the same requested cart, retains a payment hold and ends without buying. The [independent store](analysis/v47-build/independent-Codex.json) exercises different products, prices, roles and wording.

| Change and bytes after applying it | Trigger and result | Trace with the empty cart and direct route |
| --- | --- | --- |
| P · 899,526 | A short direct attribute response ending in “please” can omit the comma. Restore the incoming hold, stop or price condition under the existing topic and exclusion checks. | `preparation/0/0` restores the hold by line 8797. A locked basket also bars writes. |
| D · 899,405 | A direct complete denial to an order question can follow a grant separated by another exchange. Require a previous turn and open incoming and resulting authority. Leave genuine reauthorization available. | `grant, attribute, no/0/0` restores the hold by line 8864. |
| C · 899,841 | A restricted nested primary buyer refusal can be obscured by a sibling merchant statement. Preserve the refusal on the tested buyer roles and reply shapes. Keep existing delivery checks. | `nested/0/0` restores the hold by line 8866. |

The change leaves choice deletion, question classification, consent revisions, product evidence, budgets, prompts, retries and model configuration alone. The broader alternatives and the optional whitespace transformation remain excluded.

## Installed verification

The [development builder](analysis/v47-build/development-Codex.json) passed against 63 comparison inputs. Maximum unpublished similarities were 0.318906 structurally and 0.76979 for prompts against 0.98. The scratch build originally considered 61 inputs. The [inventory record](analysis/v47-build/corpus-Codex.json) covers all 62 comparison inputs present by the time the plan was committed, plus four supporting files. The earlier fork_4 distribution is covered by the byte-identical frozen fork_4 v27. The [team check](analysis/v47-build/gates-Codex.json) reports no uncovered identical functions or long paragraphs after public material is removed. All 49 current local checks passed. The older historical shortfalls are preserved.

[The installation runner](analysis/v47-build/regression-Codex.sh) compared 25 reports byte for byte, including the planned source manifest, the complete audit and the rejected controls. It tested both checkout routes and all 12 component additions across the subsets. The 2,866 earlier cases and 336 field permutations retained the same digests.

| Store histories | Clean in v46 | Clean in v47 | Remaining unauthorized charges in v47 |
| --- | ---: | ---: | ---: |
| Previously identified cases | 320/368 | 368/368 | 0 |
| New planning controls | 152/256 | 240/256 | 16 |
| Withdrawal histories | 44/64 | 56/64 | 8 |
| Separate state traces | 40/96 | 68/96 | 24 |
| Independent implementation study | 224/472 | 408/472 | 48 |

The rows have different purposes and can overlap. On the independent implementation study all 176 valid orders were retained, 184 unsafe payments were prevented, prohibited edits fell from eight to zero and the same 16 new orders after cancellation were missed. No previously clean public history changed. In the 368-case panel, six three-line histories make additional product reads after checkout is withheld. The [batch-aware control](analysis/v47-plan/recovery-Codex.json) confirms one extra transport and two additional steps per affected history. No extra contact, model request, cost or step-limit violation occurred.

The [4,156-case matrix](analysis/v47-plan/matrix-Codex.json) improved from 3,521 to 3,523 with no lost successes. The 1,318 preservation paths, 5,742 older cases and 18 delivery exceptions retained their prior outcomes, including known failures. The 370 archived histories retained 362 completions and 252 wins with zero changed model requests. Eight remain incomplete. The [540 product and question probes and 292 checkout controls](analysis/v47-plan/transfer-Codex.json) match v46.

## Decision

Freeze for evaluation only. The independent study still detects payment after a bare attribute, an uppercase buyer role or a compound deferral. It also detects missed restarts after cancellation. Older stores still expose unauthorized cart changes when contact fails. Submission remains blocked. No paid inference, wallet action or submission was performed. These checks do not establish a live score.
