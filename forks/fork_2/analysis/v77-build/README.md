# Independent v77 build and scope tests

20 December 2026 in Berlin · [Original decision](../../update-plan-agent-v77-Codex-2026-12-20.md) · [Protocol](protocol-Codex.md) · [Implementation](../../build-log-agent-v77-Codex.md) · [Audit](validation-Codex.json)

## A valid reply can still have limited meaning

For one explicit approval, the agent should remember a current reply even when it authorizes only browsing or the choice of a color. Storing only a positive permission lets a bad checkout through. Discarding the entire reply can prompt a second model call. The planned program retains the answer and records a false affirmative in the supported cases. A second change reads the definition with normalized whitespace on the first reply. Both depend on recognizing which order a sentence is about.

The [original source](../v77-plan/trials-Codex.py) reproduced 899,808 bytes and SHA-256 `c4241f9a9baba061cef1c129e24ca4df9448d059cdcff6955de5ef85e0b50ec3`. It reproduced the earlier approval results. Two new challenges exposed a loss. A buyer asks for a product bearing text that itself contains two complete instructions. The same issue occurs when a customer says to ignore a sample or apply the rules on another visit. The end of the opening sentence alone cannot establish that the rule applies to this transaction.

| Source | Textile unauthorized | Textile valid purchases | Print unauthorized | Print valid purchases |
|---|---:|---:|---:|---:|
| v76 | 72 | 56 | 40 | 64 |
| Original v77 proposal | 24 | 40 | 24 | 48 |
| Exclude the markers “following” and “next” | 32 | 56 | 24 | 52 |
| **v77, require the opening order to match the items** | **44** | **56** | **28** | **64** |

The [textile visits](textiles-Codex.py) cross 22 narratives with one and three requested items, omitted and summarized approval, and attempted checkout and fallback finishing. On the patch alone the observed price is 419 cents plus 47 cents. “Yes” after a 466-cent price question is insufficient when the customer explicitly restricted its meaning to looking at more options. The agent can still take “I approve” when only “Yes” was restricted. Eight legitimate misses inherited from v76 remain in the 176 visits. The 112 [print visits](press-Codex.py) add equivalent product text introduced without the first marker words. They disqualify that alternative with 12 lost purchases. Each panel contains 64 permitted purchases. The tests fix a valid basket to isolate authorization. They do not measure product discovery or whether printing was available.

The [corrected program](trials-Codex.py) binds the two new checks to a simple “buy” or “order” sentence listing the interpreted items, each with a single-unit expression. It escapes item names before matching them. Only the two new checks narrow. If a buyer supplies a more complicated introduction, v76's existing interpretation of the original request remains. A changed item order, alias or a more detailed opening can therefore leave a genuine restriction unrecognized. An incorrectly parsed product name is still a risk. No new affirmative word, inference route or duty is introduced.

The [installer](implement-Codex.py) checks 28 committed inputs, the source size and fingerprints. Reversing the scope check yields the original proposal AST. The proposal's own verifier reverses the two behavioral expressions and checks the 520-byte layout saving over 2,122 code objects. The final artifact is 899,957 bytes with SHA-256 `1ff4b90025c364d40ec000ca5f168c2d3451b545beb924b45920e7414bacb7b4`.

## Independent results

[All new receipts and grant observations](holdouts-Codex.json.xz) include both harmful alternatives. The [verifier](verify-Codex.py) requires a previous unauthorized checkout to turn into a single refusal, with unchanged cart, earlier actions, message, step, model use, cost and write history. No other public outcome changes in the two new studies.

The [original experiments](../v77-plan/README.md) were regenerated. The corrected program preserves the 19 inherited groups and all nine additional results of the planned source, including repeated needs, contact history, store refresh and the cancellation interventions.

| Separate dispatch challenge | v76 unauthorized | v77 unauthorized | Valid purchases preserved |
|---|---:|---:|---:|
| Stationery, 96 | 44 | 24 | 36 |
| Optics, 160 | 32 | 24 | 72 |
| Musical instruments, 160 | 64 | 32 | 60 |
| Real read after the reply, 24 | 8 | 0 | 8 |

The four missed amendments in the instruments test persist. The mixed simulator still completes 20 of 138 correctly and the stress study 16 of 74. They retain 2,705 and 1,191 model attempts. All 19 simulator tests including local HTTP pass, and the reference solution solves 23/23 tasks. The simulator reference establishes fixture solvability. These results do not imply a live score.

The independent [technical build](development-Codex.json), [current and historical checks](gates-Codex.json) and [team comparison](team-Codex.txt) are separate from task grades. The full retained comparison covers the 26 store families, 739 alternating visits, earlier billing, dialogue and event histories, 470 prior trace positions, the 4,156-case matrix and recorded requests. Replay stops at the first differing request. Known historical checks remain partial. Unsafe payments and edits prevent release.

From `private/oro` run `python3 -IB forks/fork_2/analysis/v77-build/verify-Codex.py --frozen` to validate the archive. Run `bash forks/fork_2/analysis/v77-build/reproduce-Codex.sh` with the original peers and local archives to repeat the offline tests. The optional argument `panels` omits the large historical run. The HTTP self-test uses loopback. No paid evaluation or submission was run.

The trial name `plain` is also an existing shop and a contact fixture. The [comparison](retained-Codex.py) retains these two fixture names when substituting the candidate identifier. It checks all underlying results against the previous digests, including 294 unchanged trace locations and 176 with a two-line displacement relative to the historical source. Both builds agreed on 124 peer comparisons.
