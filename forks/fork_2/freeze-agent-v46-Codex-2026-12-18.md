# Fork 2 v46 evaluation freeze

December 18, 2026 in Berlin · [Version](agent_v46.py) · [Metadata](agent_v46.json) · [Freeze gate](dist/gate-v46.json) · [Implementation](build-log-agent-v46-Codex.md) · [Verification](analysis/v46-build/README.md)

**U47 is frozen for evaluation. Keep submission blocked.** The working source, distribution, approved trial and version file contain the same 899,525 bytes. SHA-256 is `18d9bbd3689c70cf96653a2b62494e87f8b4ba25a0b13527fcf1b3bf8762843b`. The strict limit permits 474 additional bytes.

The implementation commit is `8c98a66ad9a5b8375554b708801a44d308a593b9`. The freeze builder recorded `8c98a66ad9a5b8375554b708801a44d308a593b9`. The [installed audit](analysis/v46-build/audit-Codex.py) verifies the source and distribution at the recorded revision. The development and freeze checks covered 59 and 60 comparison inputs respectively. Maximum unpublished similarities at freeze were 0.319 for structure and 0.76979 for prompts against 0.98. The comparison with team-only additions after removing public material found zero uncovered overlap.

| Evidence | Decision |
| --- | --- |
| [Installed source](analysis/v46-build/audit-Codex.json) | Only `Interview.note_reply` changed behavior. All 1,278 signatures and the syntax tree outside that body match v45. The 32 planning inputs and reports reproduced, as did the planning audit. |
| [Independent store](analysis/v46-build/independent-Codex.json) | 208 → 320 clean histories of 368, with 160 valid purchases preserved. Unapproved charges fell from 128 to 48 and forbidden edits from 56 to zero. The 48 residuals are evenly divided across size-only answers, conflicting replies and a denial separated from a prior grant. |
| [Control studies](analysis/v46-plan/complete-Codex.json) | The shifted 504 cases passed and 624/640 new paths were clean. The notice-and-consent study retained 120 correct decisions, using 36 more contacts to convert safe refusals to valid purchases. These overlapping studies do not establish live performance. |
| [Historical record](analysis/v46-plan/README.md) | All 12 historical store panels remained unchanged. Of 370 earlier episodes, 362 completed, preserving 252 wins and zero changed model requests. Eight remain unresolved. |
| [Paid evaluation protocol](analysis/v46-paid/protocol-Codex.md) | Evaluate the frozen file once on 540 simulated tasks under the separately approved $18 ceiling. Keep the results and later activity separate from this immutable record. |

No wallet was selected, no public submission was made and the agent has no clearance to submit. Any change to these bytes requires a new version.
