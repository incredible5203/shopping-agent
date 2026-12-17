# Testing the purpose of the customer's last reply

The [earlier payment trial](authority-notes-Codex.md) reads the question and reply, but the original request can assign those exact words a nonfinancial purpose. A customer can preauthorize the purchase and request a specific question to collect the wording for a tag. Both the general and the purchase question can therefore receive a literal slogan identical to a genuine prohibition. A prior answer can define the same context. These controls supersede the earlier recommendation.

## Protocol before new trials

Compare frozen v27, the prior candidate and stricter variants. Require the complete original request to describe an affirmative purchase of the parsed items. First require a further explicit instruction reserving the purchase decision. Separately test a bare purchase command, with and without a single-contact restriction. Pair each question and reply across literal text and actual payment decisions. Include both direct and automatic checkout, both item counts, quoted text, mixed metadata, failed delivery, an earlier response assigning purpose and a conditional instruction. Reject any lost legitimate ending, new payment, extra cart edit, additional contact or overrun.

The candidate still writes a single negative flag in `note_reply` and reads it before final dispatch in `purchase_hold`. It must leave the approval context, existing cancellations, cart contents and all response objects intact. A full command must bind to actual parsed item names. A product name guessed by the model is a competing explanation for a match, so check an unrelated or misparsed object. Keep the existing declaration of message allowance and the strict whole-reply check. Reuse earlier fixture expectations and test combined paths on the same inputs. Score scripted behavior separately from evidence of live reachability.

## Decision after testing

**Withhold all payment variants.** The [new evidence](authority-context-Codex.json) supersedes the first approval of the restricted reply check. The original authority trial and its combination with the dictionary extraction and measurement change both lost 56 valid purchases in 208 scripted paths. The combined range and dictionary changes alone matched v27 on all these cases, which isolates the regression to payment interpretation.

The experiment pairs two question types with 26 scenarios, one and two products and both direct checkout and automatic finishing. The same words can either veto a real purchase or supply preauthorized tag text. An earlier customer turn can also assign that purpose. Keep each pair as a repeated branch test. They do not represent 208 independent shoppers. The controlled stores require the original quantities, successful action or decline, message and step limits, unchanged cart on a denial and actual charge in cents.

| Variant | Correct / 208 | Gains | Lost valid purchases | Unsafe payments | Correct / 99 earlier instructions | Correct / 144 earlier branches |
|---|---:|---:|---:|---:|---:|---:|
| v27 or dictionary and range | 120 | 0 | 0 | 88 | 41 | 88 |
| Earlier final-reply guard, alone or with dictionary and range | 128 | 64 | 56 | 24 | 43 | 128 |
| Whole request, earlier replies possible | 152 | 48 | 16 | 40 | 43 | 128 |
| Explicit final decision, only contact | 152 | 32 | 0 | 56 | 41 | 88 |
| Also accept an exact plain purchase command, only contact | 160 | 40 | 0 | 48 | 42 | 124 |

Every arm made 312 edits and 240 contacts across the new cases. v27 charged 322,504 simulated cents. The explicit-decision and plain-command trials charged 272,888 and 260,484 respectively. No previously successful trace changed under either single-contact restriction. The earlier threshold allowed more than one message if the observed reply was the last permitted message. Even with a whole original command, retaining that threshold wrongly blocked 16 valid purchases after a prior turn had explained the reply's purpose.

The strict arm requires the purchase command to name the one-unit items in order, followed by a positive instruction asking for a final decision. It does not remove apparently dangerous words from arbitrary text. It corrected four scenario families crossed with eight routes. It changed none of the earlier 414 cases across instructions, later reversals, quotations, purchase interactions and independent routes. The broader single-contact arm gained one case among the 99 earlier instructions and 36 in the 144 independent branches. The gains depend on terse purchase commands used in those fixtures. Neither guard had an opportunity in [837 archived contacts](authority-exposure-Codex.json). Neither fixes unexpressed approval duties, earlier vetoes, conditional authority or cart-edit cancellation. With the dictionary and range changes these variants require 900,272 and 900,277 bytes. Both exceed the strict limit. Extra size work would still leave their value on real output unknown.

The next useful study must record the purpose of each permitted contact from the original instruction, reconcile later changes in purpose, and keep quoted or requested text separate from a financial answer. An observed decline on the same facts must not clear an older refusal or automatically bless a new revision. Repeat matched literal and payment cases before proposing a build.

Run the [offline study](authority-context-Codex.py) from private/oro with CPython 3.12. Its original frozen, prior guard and combined hashes are verified. The older case expectations are loaded unchanged. Each group's actual array indexes the shared traces in the listed order.

```bash
python3 -IB forks/fork_2/analysis/v28-plan/authority-context-Codex.py
```
