# Which reply loses the shopping restriction?

[Protocol](reply-protocol-Codex.md) · [Temporary changes](reply-Codex.py) · [Results and new inputs](reply-check-Codex.json) · [State interventions](reply-state-Codex.json)

The control is `aabed4ce0`, 893,601 bytes. Only `Interview.note_reply` changes in the candidate. It adds 1,301 bytes, reaching 894,902 bytes, SHA-256 `7d4b71b6301db19e0a7b594fb2916b274c31072c6834c744f2a765375dd2d819`. All measurements use a local store and scripted responses. The comparison covers recognition after the agent asks as well as forced questions. It leaves the working source untouched.

## Mechanism and proof

1. [`read_request`](../../agent.py#L3181) records the first restriction in `self.mandate`. `stop` protects cart writes and payment, `hold` protects payment, and `wait` means a reply is required. Two falsy states differ. `None` marks a release that a later refusal can still revoke, while `''` bypasses subsequent mandate interpretation.
2. [`ask_next`](../../agent.py#L8298) can generate a question about properties. [`send`](../../agent.py#L8586) receives the reply and calls [`note_reply`](../../agent.py#L8609). A failed delivery skips the state transition. `spoken` extracts the text and `order_question` decides whether the message proposed a purchase. The local whole-question match `q` also recognizes requests for final instructions. It excludes property questions and some otherwise valid delivery envelopes.
3. After [`record_spending`](../../agent.py#L2584) the old default at [line 8637](../../agent.py#L8637) clears the mandate when no prior branch applies. A color answer can release an existing ban. A direct “Please pay now.” can release as `''` so a later “Do not pay.” gets skipped. The explicit approval branch initializes permission only when an approval duty exists and the question qualifies. It cannot restore a vanished ban in an omitted-duty case.
4. [`act`](../../agent.py#L2305) checks `stop` before sending a cart write. Its separate purchase branch calls [`purchase_hold`](../../agent.py#L13728), where the amount check precedes the [mandate guard](../../agent.py#L13786). The automatic ending reaches these same checks. A final decline alone says nothing about a prohibited earlier write.

The [intervention](reply-state-Codex.py) swaps only the post-reply mandate between the control and candidate after every answer. It checks observed versus unobserved operation and both directions of the swap on 64 paths. In 30 changed paths, substituting the candidate state into the original reproduced the candidate's store actions, edit holds and checkout reasons. Substituting the old state back into the candidate reproduced the original failure. The other 34 paths stayed identical. The experiment identifies a sufficient state transition for these paths. It cannot establish that all failures originate here.

| Observed branch | Original | Narrow intervention |
|---|---|---|
| Cancellation followed by “Brown is fine.” | `stop` becomes `''`. The store receives an edit and a 1,100-cent checkout. | `stop` remains. The cart attempt is blocked, then the store receives only the ending after the message. |
| Cart-only, permission, then refusal | `hold → '' → ''`. A later refusal is skipped. | `hold → None → hold`. The same prepared cart remains unpaid. |
| Hearing required, agent asks about color or material, answer forbids payment | `wait` is released. | An explicit denial creates a durable `hold`. A property preference alone still satisfies `wait`. |
| Cancellation, then a cheap conditional restart | `stop` clears. A write reaches the store before the numerical veto. | Unchanged. The payment oracle passes while a cart edit remains questionable. A separate edit decision is needed. |

## Selected scope and limitations

The trial isolates five changes. `n` preserves an existing hold or stop on narrowly shaped nontransactional replies. `g` preserves it on ambiguous assent or “No.” to a generic instructions question. `r` keeps the first explicit immediate release revocable. `e` admits a reply with exactly one additional true Boolean delivery indicator. `p` admits a first whole property question with common property labels and a simple item name. It excludes price interpretation on that question. A plain direct purchase is eligible for a newly expressed refusal only on a simple first request. The property pattern is a textual approximation of [`ask_text`](../../agent.py#L8283) and [`question`](../../agent.py#L8574). It does not prove which caller supplied an identical question. No catalog attribute value is used to confer or revoke permission.

| Comparison | Original correct | Trial correct |
|---|---:|---:|
| Initial restrictions | 336 / 352 | 348 / 352 |
| Revisions | 208 / 220 | 220 / 220 |
| Other replies | 40 / 40 | 40 / 40 |
| Literal, preference and restart | 55 / 61 | 61 / 61 |
| Later instructions | 172 / 200 | 192 / 200 |
| Additional dialogue | 244 / 268 | 264 / 268 |
| Immediate refusal | 112 / 120 | 116 / 120 |
| New controlled branches | 100 / 144 | 140 / 144 |
| Agent-selected question | 9 / 16 | 15 / 16 |
| Additional agent-selected questions | 10 / 20 | 17 / 20 |
| Catalog substitutions | 8 / 8 | 8 / 8 |

These families overlap. There were no lost or changed prior successful store traces, drops in correct units, extra contacts, higher charges or increased steps, writes, simulated model requests or cost in the selected comparison. The four remaining initial failures are the existing no-answer resource cases. The new tests cross one and two items and both completion routes. The natural-question fixtures exercise one product with scripted model responses.

The broad preference rule `b` lost 20 of the new paths, including valid financial acknowledgements. Treating every question as an order or instructions question (`x`) lost 16, including literal text. The broad price alternative `pengra` fixed the remaining original live price error and a strict boundary with a low quote. Both episodes went from five to ten store actions and ten to seventeen model requests, with five additional searches. Simulated usage rose from $0.0040 to $0.0068 each. The continuation must distinguish a real opportunity to improve the basket from retrying the same blocked action before widening price interpretation.

Remaining cases include an unsupported single-word value envelope, an unchanged-price condition followed by repricing, a vague second question, a multi-sentence prohibition, a bare color, a customer wishing to handle payment personally, and amounts after property questions. The preference grammar can misclassify unfamiliar commercial language and may miss unlisted forms. Test new authorization wording and restart contexts before any implementation. Discard only the dialogue changes to roll back this trial. Preserve separate amount handling around `record_spending` in a combined experiment. Release remains blocked.

## Reproduction

Run in `private/oro` with CPython 3.12 and assertions enabled.

```bash
set -eu
R=forks/fork_2/analysis/v28-residual
T=$(mktemp -d)
git show aabed4ce0:forks/fork_2/agent.py > "$T/base.py"
python3 -IB "$R/reply-Codex.py" "$T/base.py" "$T/reply.py"
python3 -IB "$R/reply-check-Codex.py" "$T/base.py" chosen,pengra,b,x,p,n,g,r,e > "$T/check.json"
python3 -IB "$R/reply-state-Codex.py" "$T/base.py" > "$T/state.json"
cmp "$R/reply-check-Codex.json" "$T/check.json"
cmp "$R/reply-state-Codex.json" "$T/state.json"
```
