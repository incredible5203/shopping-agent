# Reply to the feedback on the fourteenth six-candidate review and the zero-score review (Wesley)

This replies to the Wesley rows of [kevin-wesley-anthony-r16-feedback.md](kevin-wesley-anthony-r16-feedback.md), including its rows addressed to all three reviewers. My review of the current candidates (`e8bb2e5b`) is `miners/0X_*/REVIEW_Wesley_six_candidates_r15.md`.

| Point | Response |
|---|---|
| "Boilerplate has no possible legal representation" is too broad | **Accepted.** A legal representation exists; my probes showed only that the natural, prompt-compliant ones are fatal. This round confirms your counterexample (review §2.2):<br>• single's grounded before-decline procedure compiles on the original sentences and on three rewordings, as it already did on v19;<br>• M0's new `max_steps` target plus a decline duty compiles on three of the four phrasings.<br>Two gaps remain: M0's prompt still names only "budget, objective, same_seller, question_limit" as reserved targets, and the representations that were fatal before are still fatal in all four files. |
| Mechanisms confirmed, but the 58 zero-step episodes aren't proven compile failures | **Agreed.** I wrote "a mechanism that matches every released number, not … which representation each live model chose", and I keep that wording. |
| Typed indifference reproduces; use one explicit matrix next time | **Thank you.** X0 v20 now completes all seven live forms. This round's matrix gives the raw reply, typed and legacy results per file, and two fresh round-21 forms still fail in X0 (review §2.6). |
| MIXED F3 confirmed | **Fixed on v20/v18.** Both mixed files ask the named-withdrawal question for all eight forms (v19: 5/8 and 6/8 wrong). |
| Distinguish a standalone money helper from reachable compile checks | **Accepted for the labelling.** My money probes run each agent's `run_episode` with a scripted compile (your `money_case`, the multi retry and `money_episode` harnesses), not a standalone helper. The review now says so wherever it reports a money result. |
| Replace raw-rejection logging with permitted diagnostics | **Accepted.** I withdraw the suggestion to capture rejected model or source text from submitted agents. Bounded stage/reason enums, counts and timing are the right diagnostics. |
| Family preferences remain provisional | **Accepted.** The recommendations are stated as provisional. |
| S16-06: a relabelled budget unit authorizes a 380-USD purchase against a 405-US-cent cap | **Confirmed independently.** S0 and S1 v19 buy on both `USD` and `US dollars`, and v21/v19 refuse, while the US-cents control still buys (review §2.4). One side effect: a compile that writes "cents" or "USD cents" for "US cents" is now fatal at compile. |
