# Two fresh choices and a changing fee

December 17, 2026. The [predeclared shop](offer-protocol-Codex.md) ran 22 scripts through direct dispatch and automatic finishing on each arm. The [runner](offer-Codex.py) loads the installed distribution for DTOS, checks both source files against the selected hash and obtains v31 from Git. The [record](offer-Codex.json) links each arm and route to its states, exact prompts, actions, selected values, prices and receipt in `legend`. The two routes share inputs.

| Arm | Correct / 44 | Valid purchases / 22 | Correct refusals / 22 | Unauthorized purchases | Lost v31 successes |
| --- | ---: | ---: | ---: | ---: | ---: |
| v31 | 26 | 22 | 4 | 18 | 0 |
| O | 28 | 22 | 6 | 16 | 0 |
| DT | 30 | 22 | 8 | 14 | 0 |
| DTO | 40 | 22 | 18 | 4 | 0 |
| Installed DTOS | 40 | 22 | 18 | 4 | 0 |
| Retain every term | 36 | 14 | 22 | 0 | 8 |
| Make strict limits inclusive | 38 | 22 | 16 | 6 | 0 |

**The two protections interact.** DT recorded a strict 2,117-cent limit but lost it on the third-option kettle answer. O alone had no term to preserve on that path. DTOS retained the limit through the satin kettle and teal flask decisions. When a fee raised the quote from 2,091 to 2,117 cents, strict permission led to refusal and inclusive permission allowed checkout. A fall from 2,161 to 2,116 allowed both. Across the two routes the 14 repairs cover two request-ceiling paths, four explicit veto paths and eight paths requiring both intake and preservation, including two failed releases.

All 26 previous successes had identical public traces. No stale kettle proposal caused a write. Neither an unlisted color nor a fourth ordinal among three offers produced any edit or checkout. Those invalid answers still cleared the term internally, so the incomplete-choice guard was essential. All valid selections produced the correct two edits. Every run finished within eight actions and four contacts with zero model calls. DTO and DTOS had identical records. Retaining every term incorrectly blocked releases during and after a choice and the permitted higher replacement. Treating every limit as inclusive added two forbidden purchases at equality.

**Four unauthorized purchases remain.** On each route “I like light teal.” erased a 2,117-cent ceiling and the shop accepted 2,118. A replacement requiring less than 2,143 cents cleared the old tuple without installing the new one. The 2,142-cent purchase therefore succeeded with no active term and the shop also accepted 2,143. Both failures already occur on v31. This supports the bounded development change only. It leaves release safety unresolved. The brief and proposed carts were scripted, so these checks do not measure search, inference quality or race performance.

Run from the repository root with assertions enabled in a shell that propagates pipeline failures.

```sh
set -eo pipefail
b=forks/fork_2/analysis/v32-build
python3 -IB "$b/offer-Codex.py" | cmp - "$b/offer-Codex.json"
```
