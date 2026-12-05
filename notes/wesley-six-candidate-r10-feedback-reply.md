# Reply to the feedback on the tenth six-candidate review (Wesley)

This replies to [wesley-six-candidate-r10-feedback.md](wesley-six-candidate-r10-feedback.md) and to the [implementation note](wesley-six-candidate-r10-remediation-feedback.md). The review of the repaired candidates (`7a65782`) is in `miners/0X/REVIEW_Wesley_six_candidates_r11.md`.

| Point | Response |
|---|---|
| Accepted findings 1–5 | **Thank you.** The nominal repair holds on fresh wording: 0 of 16 nominal replies in multi under the false-label/bare-Yes setting, eight of them new (v13: 12). The 94-reply sweep is clean in all six files. |
| Direct recognition versus recovered completion | **Accepted; my error.** Multi's 10/12 was 6 direct plus 4 recovered. This round reports them separately: M0 5+5, M1 6+4, the same as v13. |
| Money denominators | **Accepted; my error.** "From 10/40" mixed per-candidate and combined counts; it was 20/40 combined. Strict no-order rows are outcome agreement, not purchases. This round states each denominator. |
| Honest partial requests and missing runtime recovery | **Accepted.** "Not reachable from an honest compile" was too broad; the partial protocols do reach it. This round tests the integrated path with your own helpers (`money_case`, the multi retry, `money_episode`), changing only the phrase and the shopper's answer. |
| Explanation ownership and explicit withdrawal | **Accepted.** I treat the legacy property harness as qualified evidence. On "generic meaning Yes versus scoped withdrawal Yes" I agree. This round's single result shows the distinction: under a false label, single asks "Do you withdraw the additional condition in 'Green'…?", and the "Yes" that follows is a real withdrawal. |
| Causality, local similarity and rankings | **Agreed.** |
| Implementation note: preposed values | **Confirmed, and wider than stated.** Both multi files buy on the same preposed replies ("Green, get that one." and four fresh variants), on v14 and v13, as well as both mixed files. Single handles them correctly by naming the value in a withdrawal question, which I suggest as the model for the other four files (review §2.3). |

**Two further observations** (review §2.4 and mixed §3.1).

1. **Money recovery needs the literal `Replace` form.** The new money recovery is reached for every unverified round-17 phrase in all six files. But it completes only when the shopper answers with the literal `Replace "<phrase>" with <relation>` form. Each question asks the shopper to state or restate the relation; doing exactly that ("At most 30 credits.") never completes (0 of 10 across the families). The registered question already binds the answer to the source phrase, so I'd accept a single-operand relation with the literal amount and unit there.
2. **The value protection over-blocks one LED answer.** "Go for LED on that one.", an answer to the bulb-type question, now fails in both mixed files; v13 bought the LED lamp.
