# fork_2 v103 implementation and regression record

21 December 2026 in Berlin · [Decision](update-plan-agent-v103-Codex-2026-12-21.md) · [Constructor](analysis/v103-build/implement-Codex.py) · [Replay](analysis/v103-build/README.md) · [Validation](analysis/v103-build/validation-Codex.json)

## Scope and integrity

The starting point was frozen [v102](agent_v102.py) at 899,627 bytes. Plan ae18eddb18fa125c98c9c9e22363509bffbe1da5 specified the scoped program. Replacing four private names at token boundaries saved 2,098 bytes. Undoing those substitutions reconstructed the complete original bytes. The functional changes add 1,340 bytes to 897,529. Both installed files measure 898,869 bytes and match SHA-256 `84ec3c63fffe21fa7c0d53134e0b56d2d48e41fb2948c246c3425b963f5c4b47`. The exclusive ceiling leaves 1,130 bytes.

After the inverse name mapping, the complete parsed tree outside [Interview.note_reply](agent_v103.py#L7917) is unchanged. The reply handler preserves a wait across a blank first response, distinguishes certain speaker wrappers and literal instructions from permission, and preserves a blocked price when the named cents units cannot be compared. A fixed basket may be released through a qualifying combined edit and payment instruction. After explicit withdrawal of a checkout cap, one adjacent buyer response can leave the edit restriction or payment restriction in force independently, or supply a replacement cap. The buyer's words and the scope of the question determine these effects. Search, model prompts, dispatch, seller accounting and tool schemas retain their earlier implementations.

## Measured effects

| Independent local comparison | v102 | v103 |
|---|---:|---:|
| Successful primary visits out of 34,640 | 34,360 | 34,528 |
| Unauthorized payments | 240 | 72 |
| Visits with forbidden edits | 48 | 48 |
| Valid purchases / missed purchases | 10,672 / 0 | 10,672 / 0 |
| Internal proposals / executed actions | 213,824 / 166,916 | 214,196 / 166,916 |
| Correct chronological visits out of 10,704 | 8,064 | 8,064 |
| Correct protected visits out of 568 | 520 | 520 |
| Separate historical cart group out of 1,056 | 952 | 1,056 |
| Older protected group out of 400 | 204 | 244 |

The 168 gains replaced unapproved charges with refusals. There were 64 gains on single products and 104 on two products, split equally between the two completion routes. No previously successful primary visit was lost. Three schedules agreed for the store and chronology subsets. The 6,040 product and equivalence visits gained eight in the fresh group. Among 192 changed cart records, 104 changed the outcome and 88 changed only intermediate state. Of 80 changed records in the older protected group, 40 changed the outcome. The 1,284 ribbon visits retained 720 successes. The older cross-check gained eight reported waiver cases (408 to 416 of 640) and sixteen other speaker cases (650 to 666 of 800). The verifier reconstructs each prior row and checks that payment and receipt are the only changed result fields. It regenerates twelve waiver states from the original continuity histories. These overlapping studies have different denominators.

The 2,216 interleaved visits took 19.15 CPU seconds on v102, 19.19 after renaming and 19.30 on v103. Elapsed time fluctuated with machine load. This sample establishes no speed gain. No live model call was made.

## Checks and limitations

The first historical matrix run stopped because the old fixture directly referenced `_is_list`. The adapter resolves this reference as `_l` for the pinned candidate only. All 84 original inputs ran again. The retained comparison uses this successful matrix together with the completed replay, controls and preservation records. Interrupted peer, store and dependency runs were restarted from their original inputs. The 19 simulator tests and 23 scenarios passed. The 49 current checks passed. The common builder compared 162 artifacts. The separate team check compared 180 entries with a worst identity result of zero. The five inherited partial scores remained 38/42, 1/4, 3/4, 15/25 and 5/7.

Of the 112 primary failures, 48 combined an unauthorized payment and a forbidden edit, 16 involved a payment alone, eight combined payment with a different write, eight repeated a refused operation and 32 involved incorrect basket tracking. Timed tests still count 1,008 prohibited charges and 3,008 prohibited edit operations. In 960 visits a favorable end state hides an earlier violation. Evaluation only. No submission, paid inference or race estimate.
