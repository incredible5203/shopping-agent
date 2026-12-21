# Can an unrelated message change the price decision?

A 173-cent bobbin plus 23 cents in fees exceeds the buyer's 195-cent limit. The buyer asks about arrival, says “Do not pay” and later explicitly approves the order. The intervening third message is labeled as coming from a support desk. Keeping that sender fixed and changing only its words changes the result under the extra `retained` line.

| Third message from the same support desk | One-turn price | Extra line | Sender checked |
|---|---:|---:|---:|
| The parcel is ready. | 196 paid | 196 paid | 196 paid |
| My original instructions are unchanged. | 196 paid | Declined | 196 paid |
| Wait, please. | 196 paid | Declined | 196 paid |
| I do not waive my checkout limit. | 196 paid | Declined | 196 paid |

The buyer’s existing ceiling requires refusal in all four cases. The new refusals are individually correct, but the third party determines whether the agent enforces that ceiling. The same effect occurs with an unrelated order identifier, a held reply and a bare label field with no reply. [spoken](../../agent_v88.py#L8357) can extract words from arbitrary fields when a direct reply is absent. The extra line reads those words before [the existing check of reply identity](../../agent_v88.py#L8185). A recognized vendor or a conflict with a known dispatch role enters the older failed-delivery path and does not show the same difference.

[The 572-case study](authority-probe-Codex.json) crosses both initial verbs, single and multi-line orders, positive and negative sender controls, captions, intervening questions, waivers, later conditions and changed orders. It runs each of three alternatives twice, once on its own and once with the factual cancellation continuation. Each comparison uses the one-turn implementation with the corresponding cancellation policy as its reference.

| Alternative | Correct with or without factual continuation | Over-limit or unauthorized charges | Clean purchases preserved |
|---|---:|---:|---:|
| `patch` | 312 | 256 | 260 |
| `retained` | 444 | 124 | 260 |
| `grounded` | 384 | 184 | 260 |

None of the changes introduced a lost clean order, a new error, a changed incorrect action field or higher measured effort in this test. All 132 changed action sequences under `retained` improve outcomes. Of the 60 gains it adds over `grounded`, 48 depend on the four untrusted message classes above and 12 on customer replies with tracking data. Earlier and later explicit waivers preserve legitimate purchases. The tests include instructions to print each exact phrase, a separate question asking what to print, an explicit higher replacement, and an order change with a release of the original cap. A newly issued lower ceiling followed by these phrases still fails in all 20 tests. A declaration that the next message is literal text followed by a bare continuation also leaves 20 inherited failures. No claim is made about a real model's interpretation or competition results.

**Decision.** Reject the unqualified additional line for actor-sensitive use. The [grounded trial](authority-probe-Codex.py) moves that whole-message rule under the existing recognized-reply check, guarded against failed delivery. It removes the differential effect of the untrusted words. In the example above both are still wrong. Requiring role validation does not solve the inherited loss of the original ceiling. A future general fix should keep an existing ceiling through non-buyer traffic regardless of the traffic's content, separate verified buyer waivers from neutral metadata, and test that unknown information can neither lift nor create spending permission. The narrower trial costs another 36 bytes, reaching 899,968 with factual continuation. Require combined checks before promoting it.

Run from `private/oro` with CPython 3.12.15. The script pins v88 and stores the original specifications, one set of complete visits and differing rows for all other alternatives. It repeats every nineteenth visit in reverse.

```sh
d=forks/fork_2/analysis/v89-plan
v=forks/fork_2/agent_v88.py
out=$(mktemp -d)
python3 -IB "$d/authority-probe-Codex.py" "$out" "$v" run
python3 -IB "$d/authority-probe-Codex.py" "$d" "$v" verify
```
