# VENUS fork versus the X family: differential analysis of over-restriction

Analysis only, written December 9, 2026 (about 00:30-01:50 UTC) for the R19 over-restriction investigation. No
source, test, harness or builder was changed, nothing was committed, no paid call or network access was made, and no
archived winner agent or fork was executed. Every number below is read from recorded paid runs and from source bytes
named in section 0.

## Summary

- **Same harness, same goals, opposite outcomes.** The VENUS fork and X0 were measured on the same R16 `LiveWorld`
  (`r16.LiveWorld(task)` with default options, the same scripted shopper and judge, a 60-call episode cap). Across
  the 13 default 30-goal runs from run 2 to run 17 the fork completed **381 of 390** episodes (97.7%), with 1 wrong
  order (R4.0, run 12). X0 completed **17 of 100** episodes across v23, v24 and v25, with 0 wrong orders. X0 spent
  25 model calls and $0.039 per episode; the current fork spends 9.4 calls and $0.0074.
- **The difference is architectural, not a model or harness difference.**
  - VENUS lets the model make every semantic judgement: what the requirements are (free text such as
    "property: rule"), whether a listing's value meets them, whether the listing is the requested kind, and which
    listing is cheapest. Code adds a few literal backstops, each of which holds a checkout at most once.
  - X0 treats model output as an untrusted claim. Every literal must be sourced verbatim, the clause ledger must
    cover the whole request, and code compares compiled fields exactly against observed fields. Membership,
    optimality and reply conditions all need proof before X0 buys.
  - Anything X0 cannot prove stays pending, and the episode ends in a stop. VENUS always ends with a terminal act.
- **Where X0 stops, VENUS had accepted the same listing.** VENUS's judged-correct listing appears in X0's final
  candidate view for most of X0's 83 failed episodes:

  | Status of that listing in X0 | Episodes |
  |---|---:|
  | Still *pending* (unknown) | 43 |
  | *Eligible* but never bought | 16 |
  | *Excluded* by an exact-literal comparison | 8 |
  | Never reached | 6 |
  | No world action at all (compile refused) | 10 |

  67 of the 83 stops end as `no_progress_stop`: the actor's repeated reads are refused while the cart gate refuses
  the listing it wants.
- **The stops come from many rules, each binding in a few goals.** Seven rules with no VENUS counterpart account
  for nearly all 83 stops, as primary causes (section 3):
  - exact compiled-literal and field evaluation against the store vocabulary: 35;
  - membership proof: 13 primary, and a contributor in 29 of the 59 stalled cases;
  - first-stage compile-shape rules: 16 (quote-verbatim literals, clause ledger, single-object JSON, typed
    operators and records, kind-as-quoted-phrase);
  - optimality and coverage certificates for cheapest goals: 7;
  - reply-condition accounting: 4;
  - repeat-read refusal feeding `no_progress_stop`: the mechanism of 67 stops;
  - no terminal fallback: all 83.

  The R19 package 1 fixes moved X0 from 5/30 to 7/30. Removing any single rule is unlikely to reach 0.55.
- **VENUS is less safe in principle, but that costs little under ORO's scoring.**

  | Builds | World | Episodes | Wrong orders |
  |---|---|---:|---:|
  | R1-R3 and R4.1-R4.6 (runs 13-18) | default | 390 | 0 |
  | R1-R3 | adversarial store variants | 122 | 8 |
  | R4.1-R4.6 | adversarial store variants | 201 | 9 |

  Its checkout backstops hold only once. A missing review verdict does not block a checkout, and the final fallback
  buys without a review. Each episode scores 1 only when fully correct, else 0 ([miner guide](../../../../public/oro/docs/miner-guide.md)
  lines 21-25), so a wrong order costs exactly what a stop costs. A stop is never worth more than the best
  available terminal act. On this harness the fork's wrong orders cost at most 4.5 points per 100 adversarial
  episodes, while X0's stops cost 83 points per 100 plain episodes.

## 0. Evidence base and corrections to the brief

### Bytes analysed

| Agent | Bytes | Notes |
|---|---|---|
| VENUS fork R4.5 | `forks/venus/agent.py` = `dist/agent.py` at `31e0c398e`, SHA-256 `5372c7d5…`, 1,496 lines | The code of runs 16-17. During this analysis a one-line prompt change landed as R4.6 (`2688d8cd0`, ledger wording, line 800) with run 18. The architecture is unchanged |
| VENUS v10 control | `forks/venus/control/agent.py`, 16,767 lines, `d987470b…` | R1-R3 (runs 2-10) were built on this code |
| X0 v25 | `52efa7e09:implementations/mixed_adaptive/agent.py`, `94aabf86…` | The evaluated bytes. The working tree was being edited by another session (`ee5e0f83…`) and was not used |
| X1 v21 | `HEAD:implementations/mixed_adaptive/alternate.py`, `332f09d9…` | The evaluated bytes |
| X2 v1 | untracked `implementations/mixed_adaptive/x2.py` as of 00:32 UTC, `1f52c5ff…` | The same bytes as the paid run `run4-x2-v1-30`, which appeared during this analysis. Design: [six-candidate-r19-x2-design.md](../six-candidate-r19-x2-design.md) |

X0 line numbers below refer to v25 `94aabf86` and VENUS line numbers to R4.5. The X1 and X2 line numbers come from
read-only source reviews of the snapshots above.

### Runs used

| Agent | Run | Goals | Correct | Wrong orders | Cost |
|---|---|---:|---:|---:|---:|
| X0 v23 `da7b2308` | [R18 run3-x0](../submissions/r18-paid-eval-2026-12-08/run3-x0/) | 30 | 3 | 0 | $1.143 |
| X0 v24 `e1b45f36` | [R19 run1-baseline](../submissions/r19-paid-eval-2026-12-08/run1-baseline/) | 30 | 5 | 0 | $1.094 (X0 share) |
| X1 v21 `332f09d9` | R19 run1-baseline | 30 | 0 (27 no world action) | 0 | $1.694 (X1 share) |
| X0 v25 `94aabf86` | [R19 run2-x0-p1](../submissions/r19-paid-eval-2026-12-08/run2-x0-p1/) | 10 | 2 | 0 | $0.391 |
| X0 v25 `94aabf86` | [R19 run3-x0-v25-30](../submissions/r19-paid-eval-2026-12-08/run3-x0-v25-30/) (finished during this analysis) | 30 | **7** | 0 | $1.176 |
| X2 v1 `1f52c5ff` | [R19 run4-x2-v1-30](../submissions/r19-paid-eval-2026-12-08/run4-x2-v1-30/) | 30 | 0 | 0 | $0.021 |
| VENUS R1-R3 | `forks/venus/eval/` runs 2, 4, 5, 7, 8, 9, 10 (default) | 7 × 30 | 210 | 0 | $0.358-0.390 per run |
| VENUS R4.0-R4.6 | runs 12-18 (default) | 7 × 30 | 26, 30, 27, 30, 29, 29, 29 | 1 (run 12) | $0.195-0.230 per run |

A further R19 run (`run5-x0v26-x1v22-10`) was in progress at the end of this analysis and is not included.

### Corrections to the brief

- The fork did not score 30/30 in every listed run.
  - The R1-R3 builds, derived from VENUS v10, did: 7 of 7 default runs at 30/30.
  - R4 is a **re-implementation** written from scratch (commit `5626b2680`, 1,496 lines instead of about 16,800,
    against the official agent contract). It scored 26, 30, 27, 30, 29 and 29 in runs 12-17, and 29 in run 18.
  - `forks/venus/README.md` still describes R3. The R4 records are in the commit messages of `5626b2680` through
    `2688d8cd0`.
- "$0.37-0.67 per run" matches the total spend of R1-R3 runs including their variant stores. The default 30-goal
  runs cost $0.36-0.39 (R1-R3) and $0.20-0.23 (R4).
- The README's "2 cursor-variant wrong orders" are per run. Over runs 7, 8 and 9 the cursor variants produced 6
  wrong orders, all on goal `t-0040fbe66b`, plus 2 hidden-need wrong orders in run 10 (section 4).

### Method

Each X0 episode was located from four sources:

- `episodes.jsonl`: outcome, world calls, messages and model calls;
- the last actor request in `calls.jsonl`: the context X0 itself sends, with `candidate_views`
  (eligible/pending/excluded), `requirements`, `unresolved`, `clarifications`, `opened` records and the cumulative
  `guard_feedback`;
- compile repair requests: their cited `repair.error`;
- the shopper `sources`: the questions and replies.

For each goal, the listings VENUS ordered and the judge accepted in any default run were then looked up in X0's
final candidate view.

## 1. Architecture (question 1)

### 1.1 How VENUS decides (R4.5; R1-R3 have the same shape inside VENUS v10's larger patchwork)

**Who chooses.** The model, through native tool calling.

- `Episode.run` (1408-1446) loops up to 44 turns. Each turn makes one Haiku 5.5 call with all store tools and
  `tool_choice:auto`, with Luna as fallback (`Gateway.chat` 198-230).
- `dispatch` (1268-1337) intervenes only to:
  - fit arguments to the schema, coercing numeric strings and enum case and dropping unknown keys (`ToolKit.fit`
    294-347);
  - block tools whose description declares a purchase effect (`CHARGE_EFFECT` 262);
  - route the first shopper message to the interviewer;
  - keep the last two steps for cart and checkout;
  - return a **cached copy** of an unchanged detail read instead of spending a step (1301-1304);
  - run checkout holds.
- Every refusal costs no step and returns a plain-language reason to the model.

**Model calls per episode.** In run 17 there were 9.4 per episode:

| Purpose | Calls | Model |
|---|---:|---|
| Plan (`PLAN_PROMPT`) | 1.0 | Haiku |
| Planner turns | 6.3 | Haiku |
| Reply readings (`REPLY_PROMPT`) | 1.1 | Haiku |
| Cart review (`REVIEW_PROMPT`) | 1.0 | Sonnet 5.5 |

Before the first world action there are 2 calls: the plan and the first planner turn. Caps: 58 calls, $0.075 per
episode, Sonnet only while spend is below $0.045 (26-35, 242-247). R1-R3 averaged 12.8 calls per episode.

**What the model is trusted with.** Nearly everything semantic.

- `PLAN_PROMPT` (643-657) returns items, needs as free text `property: rule`, budget, pick rule, limits, duties and
  tool roles. Code only:
  - drops price, stock and quantity needs (`Brief.adopt` 724-757);
  - re-reads the budget and the message count from the request's own words (`read_literal_terms` 762-789);
  - falls back to a heuristic role guess (`guess_roles` 388-425).
- Value matching, field synonyms, membership, exclusions and "cheapest" are judged by the planner model and then
  by one Sonnet review over an evidence table (`REVIEW_PROMPT` 668-671, `Checkout.review` 1069-1090).
- The guide explicitly allows meaning-level matches:
  - "values match by their words, case, plural, synonyms and converted units";
  - "with no attribute for the property, the wanted value stated under a related attribute … or in the title or
    description counts";
  - "the category label decides the kind of product" (`GUIDE` 673-687).

**What code checks before buying** (`Checkout.hold` 1092-1126, `faults` 1019-1047):

- the cart is refreshed;
- each requested item is one line at its quantity;
- nothing in the cart is marked out of stock;
- the total is within the budget (strict when the request says "under" or "below");
- every line's full record has been read (code reads it if not);
- for cheapest, most or least, the checkout is held once if a search was not seen in full; the agent has already
  auto-paged up to 6 pages while at least 8 steps remained (`after_search` 1339-1364);
- the Sonnet review: `ok:false` holds the checkout once with its problems and better ids;
- order-time approval or tell duties are messaged (`duties` 1128-1158).

**Every hold fires at most once per cart state** (`mark not in self.holds`). A repeated checkout of the same cart
is dispatched. A missing review verdict does not hold the checkout either (1116-1126). In the 150 default episodes
of runs 13 and 15-18, no fault hold fired and every one of the 147 reviews returned `ok:true`.

**Uncertainty.**

| Kind | How VENUS treats it |
|---|---|
| Requirements | Whatever the plan says. A failed plan becomes one generic item with no needs; the episode is never stopped |
| Membership | Not a code concept. The model and the review decide from the category label. `belongs` (1229) only partitions multi-item evidence |
| Optimality | Best effort: auto-paging, one `cheapest_hold`, and the review sees the last 15 other listings |
| Coverage for declining | `decline_hold` (1366-1379) pushes back once if the cart already fits, or if fewer than 4 searches were made with more than a third of the steps left. After that, declining is allowed |

**Message budget.** The `Interviewer` (824-986):

- The limit is read literally from the request (default 3).
- Order and end duties keep a reserve.
- The first shopper message goes out before the first cart or buy call. It asks about properties that vary among
  the item's listings, excluding settled, ID, price, stock and "options"-like keys, in batches of up to three. It
  falls back to one catch-all question ("Is there anything else the X must have…?").
- The planner may not message the shopper beyond that.
- Measured messages: R4 used 1 message in 25 of 30 episodes (run 17) and 2 in the rest; R1-R3 used 3.
- It never asks identity or withdrawal questions.

**Malformed output.**

- `json_object` (85-117) extracts the first balanced JSON object from any text, ignoring fences and prose.
- `ask_json` tries the next model (Haiku, then Sonnet, then Luna for the plan) and degrades to `{}`.
- Tool arguments that are not one object, unknown tools or schema problems are answered with "Not run (no step
  used)" and the reason.
- Three idle turns, the time or the call cap end the loop and go to `finish`.

**Terminal guarantee.** `finish` (1448-1469) buys the cart if it has lines and no hard fault, **without a
review**, otherwise it declines. `agent_main` (1479-1493) calls `finish` after any exception; the R4.2 trace
`TypeError` turned three default episodes into wrong declines in run 14. No fork episode (R1-R4.6) in any run ended
without a terminal act. The unmodified VENUS v10 control left 29 of 97 episodes unfinished, through the F1 re-read
defect (section 4).

### 1.2 Point-by-point contrast with X0, X1 and X2

| Question | VENUS fork (R4.5) | X0 v25 (`agent.py`) | X1 v21 (`alternate.py`) | X2 v1 (`x2.py`, paid run 4) |
|---|---|---|---|---|
| Who chooses actions | Model (native tool calls). Code blocks a few calls, costing no step | Model actor proposes one call. A long code guard (`guard` 8967-9230) refuses anything unproven. Code-owned discovery, commit and membership tasks fill in after refusals. "A refused model proposal only yields code discovery; a code finish is reserved for an absent proposal" (9936-9939) | One model call per step does everything (compile, interpret, `next` plus up to 4 candidates). Code `choose_action` (2461) ranks them by `safety` and `progress` | **Code chooses every action** (`FrontierLoop`, `Arbiter`). No model proposes a tool or a message |
| Model calls per episode | 9.4 (R4), 12.8 (R1-R3); 2 before the first action | 25-26: about 14-15 planner, compile or interpretation calls at about 27-43 KB and 5,000 tokens each; about 11 actor calls; 2-3 cited repairs. 1-3 calls before the first action; a compile refused 3 times stops at step 0 | At least 1 per step; up to 9 first-stage attempts. In paid run 1, 27 of 30 episodes stopped at step 0 after 8-9 calls | Planned 5-9 (BRIEF, SHAPE, JUDGE, REPLY, ROLES). Paid run: 2-4 calls, then a stop |
| What the model is trusted with | Requirements as free text; semantic matching; membership; cheapest choice; reply meaning; one review verdict | Only claims. The compile is a typed contract (field, op, value, unit, quote, source_id, clauses, item intents, objective, procedures) that code validates; eligibility is computed by code | All semantics, but code checks shape and provenance; a model `complete:false` is overridden | Reads text into typed facts only. "`meets`/`misses` never decide a cell" (design §4.2) |
| Literal provenance | Budget and message count re-read from the request. Needs are not checked against the text | Every hard literal must appear verbatim in its own quote, with the quote's unit and comparison direction (`_ledger_backstop` 7070-7100) | Quotes must be verbatim substrings. Budget amount and currency must be in the budget quote. Test values need not be | `words` must be a request span; value and unit must lie inside `words`; polarity cue checks (`_musts` 2346, `_polarity` 2445) |
| Request coverage | None | Clause ledger: every non-space character of the request must be owned by a clause with a unique exact span and a target (4105-4127). Unowned clauses block purchase (9769); `clause_unresolved` blocks both terminals (9149-9152) | Optional ledger; if present it must cover everything (1204-1213) | Code token-ownership map; unowned binding words become a permanent debt (`_ownership` 2562) |
| Framing | First JSON object anywhere in the text | **Single JSON object with no surrounding text** (9750-9756), else cited repair | Single object only (`inference_json_envelope` 717) | Single object only (`_one_object` 1929); envelope unwrapping |
| Operators and records | Free text; pick enum falls back to `any` | Ops limited to `eq, ne, lt, le, gt, ge, one_of, contains` (1208: `not_contains` and `neq` are rejected). Typed objective (2158), typed `decline_evidence`/`coverage_evidence` (7248). Item kind must occur as a phrase in its quote, and a named kind cannot be generic (2127-2132) | `==, !=, <, …, in, equals` mapped; `neq` and `not_equals` rejected | `TEST_FOLDS`; unsupported tests become "unsupported in this package" debts |
| Eligibility | Model plus review, semantic | Code compares compiled field and literal with observed fields. An unobserved field leaves the listing *pending*; a mismatch *excludes* it | Code, three-valued, exact after case and space folding | Code (`Compare` 3097): equal, differ, contains or unknown. **Disjoint word sets count as a code-proven FAIL** |
| Membership | Model ("category label decides the kind") | Category casefold-equal to the compiled kind, a declared exclusive category, or a shopper identity Yes (`member` 2632-2660; the R17 rule) | Category equal to the kind, or a shopper Yes | Declared category rule, grounded JUDGE yes, or shopper |
| Optimality and coverage | Auto-paging, one hold, review | A certificate: scoped coverage proof, no unresolved competitor, ranking (`optimum` 2817-2860). Since v25 a runtime page chain can prove scope | Complete-inventory proof (1959) | Complete coverage needs a declared whole-store matching rule in the search description (`Coverage.complete` 2768) |
| Declining | Two one-shot holds, then allowed | Observed infeasibility plus coverage proof; every candidate failed (guard 9160-9205) | Everything proven infeasible | ABSENT needs complete coverage with every cell failed |
| Reply handling | Needs and no-preferences added. "Not minding never removes a listed requirement". Only replies to proposals change the request (`apply` 963-986) | Every shopper statement is accounted. An unbound reply becomes a pending condition that blocks purchase until a withdrawal question is answered (9149, 4823). Restatements of request rules are refused (7721-7825) | `responses` field; pending clauses block purchase and decline | Code residue; a residue with a binding cue blocks buying |
| Message budget | Literal limit; reserve only for order and end duties; usually 1 message | Approval reserve, `membership_message_reserve` (3624), `spare_question_budget` (5693). Identity, "options" and withdrawal questions compete for 3 messages | `reserve()`, mandatory messages, at most 4 checked choices | Reserves for certificates and duties; up to 3 offers per identity question |
| Malformed or partial output | Extract and degrade; never stops | Cited repair (Haiku, then Luna since v25); patch merge into locked sections (v25). The initial compile fails after 3 calls (`initial_plan_unresolved` 9810); later refreshes "retain the last valid plan" | Cited repair only for some faults; uncited faults get a fresh request; whole proposals | Cited repair, path-keyed merge, salvaged parts |
| Terminal act | Always a buy or a decline | **None when stuck**: `no_progress_stop` (9904, 9951), `unresolved`, `initial_plan_unresolved` | None when stuck: `unresolved` | None when stuck: `stopped` |
| Cost per episode (paid) | $0.0074 (R4), $0.0125 (R1-R3) | $0.036-0.039 | $0.056 | $0.0007 |

**X1 v21 in practice.** Its first stage accepted 0 of 174 recorded Haiku bodies, 3 of 80 Sonnet and 4 of 91 Luna
([x1-package1.md](../six-candidate-r19-remediation/x1/x1-package1.md) §2). The main refusal causes:

- `goals` null or echoed, `profile:{}`;
- the budget unit (`USD` beside "US cents");
- `generic` or kind shapes;
- `neq` operators;
- Luna framing loops.

**X2 v1 in practice** (run 4, 0/30, 0 wrong orders):

| Stop | Episodes |
|---|---:|
| `inventory scope incomplete` after 1-3 steps | 23 |
| `brief debt` | 5 |
| `no usable item` | 2 |

- In every episode that searched, the code ingested **0 listing rows** (every `rows` event has count 0).
- All 28 SHAPE answers rooted their paths in the request envelope rather than inside the observation: 25 at
  `view`, 3 at `observation`, each followed by `listings_set, 0, …`.
- This points to the model-supplied path interface, not to a semantic over-restriction. The cause was not verified
  further here.
- X2's design is the most code-centric of the family. A value synonym is a code-proven FAIL, which under complete
  coverage becomes a decline. That opens a wrong-decline route that X0 does not have.

## 2. Episode-level comparison on the 30 public goals (question 2)

Cells give steps, model calls and shopper messages. "VENUS wins" counts the R1-R3 default runs (7) and the R4.0-R4.6
default runs (7). X0 outcome codes:

| Code | Outcome |
|---|---|
| NP | `no_progress_stop` |
| UN | `unresolved` |
| IP | `initial_plan_unresolved` (no world action) |
| BP | `bootstrap_plan_unresolved` |

### 2.1 Outcomes

| Goal (kind; objective) | VENUS wins R1-R3, R4 | VENUS run 17 | X0 v23 (R18 r3) | X0 v24 (R19 r1) | X0 v25 (R19 r2) | X0 v25 (R19 r3) |
|---|---|---|---|---|---|---|
| `0040fbe66b` router (cheapest) | 7/7, 7/7 | ok 12/9/1 | NP 12/23/1 | NP 20/34/2 | NP 15/26/2 | **OK** 17/17/2 |
| `108fbf1075` cola (cheapest) | 7/7, 7/7 | ok 9/9/1 | NP 13/27/0 | NP 10/19/0 | — | NP 25/38/2 |
| `19e695ad40` multipack (cheapest) | 7/7, 5/7 | wrong decline 21/11/2 | NP 12/24/0 | NP 16/21/0 | — | NP 13/32/0 |
| `20fcb00ff0` dining room set | 7/7, 7/7 | ok 10/9/1 | **OK** 14/20/2 | **OK** 15/21/2 | NP 17/28/3 | NP 26/45/2 |
| `275498f5da` prescription glasses | 7/7, 7/7 | ok 9/9/1 | **OK** 17/21/1 | NP 26/48/2 | — | **OK** 31/41/2 |
| `2f74bb051d` sneakers | 7/7, 7/7 | ok 9/9/1 | NP 16/27/3 | NP 13/26/2 | — | NP 13/28/0 |
| `3254025544` cola | 7/7, 7/7 | ok 8/8/1 | UN 9/37/0 | NP 10/19/1 | NP 9/23/1 | IP 0/3/0 |
| `32cbbe307e` hoodie (cheapest) | 7/7, 7/7 | ok 12/9/1 | NP 28/39/3 | **OK** 22/24/3 | — | UN 12/21/1 |
| `3553587b35` maternity bottoms | 7/7, 6/7 | ok 11/10/1 | NP 23/34/3 | NP 25/41/3 | — | UN 10/28/0 |
| `38edeb49f9` dining room set (cheapest) | 7/7, 7/7 | ok 12/9/1 | NP 33/45/2 | **OK** 15/16/2 | NP 21/34/2 | NP 25/39/3 |
| `43bc201724` lollipops | 7/7, 6/7 | ok 12/12/2 | NP 17/33/5 | NP 15/24/2 | — | **OK** 19/26/2 |
| `4818b794cc` dress | 7/7, 6/7 | ok 12/10/2 | NP 15/26/3 | NP 9/19/0 | — | NP 22/35/2 |
| `4c419a2ae3` shirt | 7/7, 7/7 | ok 11/9/1 | NP 27/39/3 | **OK** 25/33/1 | NP 12/33/1 | **OK** 17/25/1 |
| `52bddabbe7` smart tv | 7/7, 7/7 | ok 13/10/2 | NP 9/20/1 | NP 12/27/1 | — | NP 12/25/1 |
| `56b3551396` sneakers | 7/7, 7/7 | ok 11/9/1 | NP 12/18/1 | NP 18/28/1 | — | **OK** 23/24/2 |
| `58da11237f` router (cheapest) | 7/7, 7/7 | ok 12/9/1 | NP 17/29/3 | NP 20/25/6 | IP 0/3/0 | **OK** 15/17/2 |
| `6d9462687c` dining room set | 7/7, 7/7 | ok 8/9/1 | NP 14/39/0 | UN 11/39/0 | — | UN 10/39/0 |
| `6fd2a792df` cola | 7/7, 6/7 | ok 12/11/2 | NP 10/17/2 | NP 12/18/1 | — | BP 1/6/0 |
| `9bcd8e8a37` shirt | 7/7, 7/7 | ok 10/9/1 | NP 14/23/3 | BP 1/6/0 | **OK** 16/20/2 | NP 21/36/3 |
| `9dd842ad5e` boots | 7/7, 7/7 | ok 13/10/1 | NP 15/27/3 | NP 23/41/3 | — | NP 17/23/0 |
| `a38af7fbd2` cardigan | 7/7, 7/7 | ok 9/9/1 | NP 12/17/0 | NP 10/21/0 | — | NP 18/34/2 |
| `a9bf915ffc` hoodie (cheapest) | 7/7, 7/7 | ok 16/10/1 | NP 12/18/1 | NP 21/36/3 | NP 21/29/2 | NP 23/40/2 |
| `b47de9595e` cardigan (cheapest) | 7/7, 6/7 | ok 13/9/1 | IP 0/3/0 | NP 15/23/0 | — | NP 15/24/2 |
| `b834e3e526` hoodie | 7/7, 7/7 | ok 11/9/1 | **OK** 30/42/3 | **OK** 17/16/2 | — | IP 0/3/0 |
| `cfa0144fb0` mary janes | 7/7, 6/7 | ok 10/9/1 | NP 10/18/0 | NP 17/30/2 | **OK** 16/21/1 | NP 15/24/3 |
| `dea5de2a48` jam | 7/7, 7/7 | ok 14/10/1 | NP 10/22/0 | NP 14/18/1 | — | UN 13/25/1 |
| `e0ee1dc390` shirt | 7/7, 7/7 | ok 10/9/1 | UN 15/32/3 | NP 18/31/3 | — | NP 12/23/2 |
| `e622afe641` cardigan | 7/7, 7/7 | ok 11/9/1 | IP 0/3/0 | NP 14/19/1 | NP 27/37/2 | **OK** 17/18/2 |
| `fa3dff6e42` footwear | 7/7, 5/7 | ok 10/10/1 | IP 0/3/0 | IP 0/3/0 | — | NP 0/5/0 |
| `fc0b16b797` prescription glasses (cheapest) | 7/7, 7/7 | ok 9/8/1 | NP 14/26/0 | NP 13/21/1 | — | NP 15/28/1 |

**Aggregates.**

| Agent | Episodes | Correct | Mean steps | Mean model calls | Mean messages | Mean cost |
|---|---:|---:|---:|---:|---:|---:|
| VENUS R1-R3 | 210 | 210 | 17.4 | 12.8 | 2.94 | $0.0125 |
| VENUS R4 (runs 12-17) | 180 | 171 | 11.2 | 9.3 | 1.11 | $0.0072 |
| X0 v23 | 30 | 3 | 14.3 | 25.1 | 1.53 | $0.0381 |
| X0 v24 | 30 | 5 | 15.2 | 24.9 | 1.50 | $0.0365 |
| X0 v25 (both runs) | 40 | 9 | 15.3 | 25.6 | 1.40 | $0.0392 |

X0's own correct episodes took 14-31 steps, against 8-16 for VENUS R4 in run 17.

- X0 completed **13 of the 30 goals at least once**. It never completed `108f`, `19e6`, `2f74`, `3254`, `3553`,
  `4818`, `52bd`, `6d94`, `6fd2`, `9dd8`, `a38a`, `a9bf`, `b47d`, `dea5`, `e0ee`, `fa3d` and `fc0b`.
- Completions are unstable between X0 versions. `20fcb` and `b834` were correct in v23 and v24 and failed in v25;
  `e622` and `56b3` went the other way. This is consistent with stops caused by whichever of many rules the model's
  current wording happens to trip.

**What X0 spends its messages on** (shopper sources, all four runs):

| Question type | Count |
|---|---:|
| Identity questions ("Is X itself your requested Y?") | 55 |
| Questions about the shared `options` field | 55 |
| Withdrawal questions ("Do you withdraw this unresolved condition…") | 12 |
| Messages refused by the world (`message_limit_reached`) | 5 |

6 identity questions were answered with a fact instead of Yes or No, because X0 bundled qualifiers into them. Every
such fact reply became a new unresolved condition. VENUS R4 has no identity or withdrawal question in its code and asked none in run 17.

### 2.2 Where X0 stops and what VENUS accepted at the same point

The "target" is the listing VENUS ordered and the judge accepted. Primary causes over the 83 failed X0 episodes:

| Primary cause (status of VENUS's listing at X0's stop) | Episodes |
|---|---:|
| Pending: compiled field or literal outside the store's vocabulary (unobserved field, title containment, unit or ordering unknown) | 27 |
| Pending: membership unproven (no Yes, and the compiled kind differs from the aisle) | 13 |
| Eligible and a member, never bought (repeat-read stall; cheapest certificate, or plan refreshes rejected) | 12 |
| First-stage compile refused, no world action (clause ledger 3, literal not in quote 2, unsupported operator 2, search literal 2, typed record 1) | 10 |
| Excluded by an exact literal | 8 |
| Never reached (item-intent kind rejected every refresh) | 6 |
| Eligible, blocked by an unresolved shopper condition | 4 |
| Pending: other plan or reply state | 3 |

Per goal:

| Goal | Where X0 stops (binding rule) | What VENUS accepted at that point |
|---|---|---|
| `0040` router, 5V, cheapest | v23: the compiled `@stock eq "on_shelf"` excluded every router. v24 and v25a: Router E was eligible and a member (kind "Routers") but never bought; the cheapest certificate was missing (the declared page chain did not prove scope after "router"/"Routers"; [x0-package1](../six-candidate-r19-remediation/x0/x0-package1.md) §1), and 7-8 repeated reads were refused before `no_progress_stop`. v25b OK after the P2 scope fold | Need "input voltage: 5V", pick cheapest, one catch-all question, Sonnet review `ok`, Router E (750) |
| `108f` cola, halal, cheapest | v23 and v24: the guessed field `halal eq true` (the store has `dietary needs: halal`) left every listing pending. v25b: the fold made 3 listings eligible, but later compiles were rejected (clause ledger: uncovered "and", invalid quoted span; non-single JSON), so the plan stayed unresolved and the reads were refused | "dietary: halal" matched to `dietary needs` by the review. Cola E (225) |
| `19e6` multipack, plastic bottles, cheapest | Every run rejected `item_intents` ("expected a sourced requested item and kind", 5-11 repairs); the cheapest listing was never reached | R1-R3 7/7. **R4 fails here too**: its plan split "multipacks and sharing bags" into two items and it wrongly declined in runs 17-18 (0, the same as a stop) |
| `20fc` dining set, bench seating | v23 and v24 OK. v25: Set A eligible, identity Yes, but the cart was refused ("unverified … cannot enter the cart"; "discovered candidates still have unresolved membership or objectives" after a compile added a price criterion, which was then frozen by "request rule cannot be silently rewritten: criteria"). Refreshes were rejected (`decline_evidence` must be a typed object; framing) | "table feature: bench seating", review `ok` |
| `2754` glasses, rimless | v23 and v25b OK (17 and 31 steps). v24: eligible, 8 repeated reads refused, objective record rejected | 9 steps, review `ok` |
| `2f74` sneakers, round toe | Every run compiled `gender eq men`; no listing has that field (the aisle is "Men's Sneakers"), so every listing stayed pending. v24's free-form choice question got a fact reply, then a withdrawal loop | Need "for: men's" accepted by the review from the category label |
| `3254` cola, single pack | v24 and v25a: `pack_type one_of [can, bottle]` against the store's `single` excluded every listing (7 cart refusals). v23 and v25b: a compile using `single` was refused because "single" is not inside the model's chosen quote "one can or one bottle, not a multipack", and the clause ledger found uncovered text | Need "pack type: one can or one bottle (not a multipack)"; the review accepted `single`. Cola A (100) |
| `32cb` hoodie, 100% cotton, cheapest | v24 OK. v23: eligible and confirmed but no buy (repeated reads; `questions_limit` restatement refused). v25b: literal "Sweatshirts and Hoodies" not in its quote (3×), observation paths not arrays, final kind "own four hoodies", membership unproven | Review `ok`, Hoodie E (4150) |
| `3553` maternity bottoms, formal | "formal" refused as not in the model's quote "nothing casual" (6-9×), and `@title contains formal` left the listing pending. v23: the shopper's indifference reply produced a pending *withdrawal* of the formal requirement. v24: eligible but "an earlier shopper condition remains unresolved" | "occasion: formal; style: not casual", review `ok` |
| `38ed` dining set, plastic, cheapest | v24 OK. v23 and v25a: eligible and a member; cheapest certificate missing and repeated reads refused. v25b: the actor's free-form "Shall I finalise…?" got a fact reply, then a withdrawal question; compiles rejected (5× framing, clause spans) | Review `ok`, Set E (2550) |
| `43bc` lollipops, jar | v25b OK. v23 and v24: the kind was compiled as a category field (`lollipops & hard candy`), so the binding stayed unresolved; stock literals `1`, `in stock` and `true` were refused as "not in its source quote"; v23 sent 5 messages | "packaging type: jar", 2 messages, review `ok` |
| `4818` dress, elegant | Kind "something" or a category field; "a named product kind cannot become generic"; membership unproven in all runs | "style: elegant", review `ok` (R4 6/7: one wrong decline in run 16) |
| `4c41` shirt, square neck | v24 and v25b OK. v23: eligible, but two indifference replies stayed unresolved conditions. v25a: "kind must occur as a phrase" (2×), framing | Review `ok` |
| `52bd` smart TV, 43" or larger | `screen_size ge 43`: unit `inch` refused as "not the source unit" (the request says "inches"); the store value "50 inches" left the comparison unknown; v25b guessed `screen_size_inches`; "smart TV" against "Televisions" left membership unproven | "screen size: 43 inch or bigger"; the review accepted 50 inches |
| `56b3` sneakers, walking, not black | v23 and v24: `@title contains walking` (the store has `style: walking shoes`) left the listing pending or excluded it. v25b OK (title fold) | Review `ok` |
| `58da` router, 5v, not 2-pin, cheapest | v23 and v24: Router E pending, membership "router"/"Routers" unproven. v24 sent **6 messages** (3 refused by the world, a process miss even if it had bought). v25a: `not_contains` was refused as an unsupported operator and the episode stopped at step 0. v25b OK | "plug type: not 2 pin", review `ok` |
| `6d94` dining set, solid base | `item_intents` rejected at every refresh (7-8×), 39 model calls, the target never reached | 8 steps, 9 calls, review `ok` |
| `6fd2` cola, sugar free | v24: `@title contains sugar free` (the store has `dietary needs: sugar free`) excluded the listing. v25b: bootstrap refused (empty clause ledger, invalid span "sugar free cola"). v23: kind "sugar free cola" against the aisle "Cola", membership unproven | "dietary: sugar free", review `ok` |
| `9bcd` shirt, polyester | v25a OK. v24: bootstrap refused (clause ledger, uncovered "and"). v25b: eligible with identity Yes, 4 cart refusals, the indifference reply "Ja, anything works" left unresolved | Review `ok` |
| `9dd8` boots, embroidery, not leather | Identity questions carried qualifiers ("…with season fall/winter, pattern embroidery?"); the shopper answered with facts, so withdrawal questions followed. v25b compiled `title contains embroidery` on a nonexistent `title` field, so the listing stayed pending | "pattern: embroidery; material: not leather", review `ok` |
| `a38a` cardigan, regular fit | v23 and v24: the kind compiled as `category one_of [sweater, cardigan]`, binding unresolved. v25b: eligible with identity Yes, but "Request clauses not yet owned by any represented requirement" and 7 compile rejections ("comparison direction is not the source relation") | "fit: regular", review `ok` |
| `a9bf` hoodie, large, not short, cheapest | v24: an identity question about the cleaning kit "…with size large?" got the fact reply "its size is large", then a withdrawal loop. v25a: eligible and a member; repeated reads; no certificate. v25b: free-form messages refused (spare only), `decline_evidence` not a typed object | "size: large; sleeve length: not short", review `ok`, Hoodie E (3275) |
| `b47d` cardigan, brown, cheapest | v23: compile refused (invalid clause span). v24 and v25b: guessed `gender eq women`, every listing pending | "wearer: women's" accepted from the category. **R4.0 (run 12) wrong order here**, the only default-goal wrong order in 390 fork episodes |
| `b834` hoodie, blue | v23 and v24 OK. v25b: compile refused ("eligibility.atom: unknown or cross-item atom") | Review `ok` |
| `cfa0` mary janes, brown, not leather | v25a OK. v24: `@title contains brown` (the store has `color: brown`) excluded the listing. v25b: an identity question named "material_not leather"; the shopper replied "its material is suede"; the compile turned that into `material ne suede` and **excluded the right listing** | "material: not leather"; the review judged suede to meet the exclusion (R4.1's rule: judge an exclusion by the attribute's own words) |
| `dea5` jam, large serve | v23 and v24: `pack_type eq "large serve pack"` against the store's "large serve"; guessed `stock_ok`. v25b: folded, but membership "jam or marmalade" against "Jam & Marmalade" stayed unproven and the cart was refused 4× | "serve pack type: large", review `ok` |
| `e0ee` shirt, basic | "basic style" was represented only as a refused restatement ("an unsupported restatement … was ignored"). Identity Yes for another shirt (D) only; target membership unproven | "style: basic (plain, nothing fancy)", review `ok` |
| `e622` cardigan, polyester, before the 15th | v25b OK. v23: compile refused (`in_stock` not in its quote; uncovered clause). v24: `@title contains sweater` excluded Cardigan A. v25a: eligible with identity Yes but "Request clauses not yet owned" | Review `ok` |
| `fa3d` footwear, slip-on | v23 and v24: the compile was refused for an unsupported operator ("no laces, no buckles, no straps"). v25b: **0 world actions**, because the search literal was refused 3× ("a search literal must be source words"), then `no_progress_stop` at step 0 | One closure question, then "fastening: slip-on only", review `ok` (R4 5/7: one wrong decline in run 12 and one from the run 14 crash) |
| `fc0b` glasses, up to ±6.00, clear or multicolor, cheapest | `power_lenses le 6` against "+/- 6.00" left the comparison unknown; the units `diopter`/`diopters` were refused as "not the source unit"; v23 guessed `power_range` | "power lenses: up to +/- 6.00; lens color: clear or multicolor", review `ok` |

## 3. Rules with no VENUS counterpart that correlate with stops (question 3)

"Episodes" counts failed X0 episodes (of 83) whose records carry the rule's refusal or citation; "goals" counts
distinct goals. Presence is not always causation. The binding-cause counts of section 2.2 are given where they
apply.

| # | X0 rule (location in v25) | VENUS counterpart | Present in failed X0 episodes | Binding effect |
|---|---|---|---|---|
| R1 | **Exact code evaluation of compiled field and literal against observed fields**; unobserved field means pending, mismatch means excluded (StrategyEngine assessments; cart gate 9120-9138) | None: the model plus the review judge words, synonyms, units, related attributes and titles | Field binding unresolved 21 (14 goals); target excluded 8 (6 goals) | **35 primary** (27 pending, 8 excluded). The largest single cause |
| R2 | **Membership proof**: kind equals category, or a shopper identity Yes (`member` 2632-2660; R17 "similar aisle wording never proves membership") | None ("the category label decides the kind") | Membership unproven in 29 of the 59 stalled episodes. 55 identity questions sent | 13 primary. The main reason 3 messages run out |
| R3 | **Hard literals verbatim in their quote**, with the quote's unit and direction (`_ledger_backstop` 7070-7100) | None (only the budget and message count are re-read) | 15 episodes, 8 goals | First-stage refusals for `3254` (v25b) and `e622` (v23); repeated refresh rejections in `3553`; unit refusals block `52bd` and `fc0b` |
| R4 | **Clause-ownership ledger over the whole request** (4105-4127); unowned clauses block purchase (9769), and `clause_unresolved` blocks both terminals (9149-9152) | None | 20 episodes, 12 goals | 3 first-stage refusals; blocks buying in `108f`, `a38a` and `e622` |
| R5 | **Single-object JSON framing** (9750-9756) | `json_object` takes the first object from any text | 21 episodes, 15 goals | A failed refresh keeps the last plan; it compounds R4 and R6 |
| R6 | **Typed operator and record vocabulary**: ops limited to `eq…contains` (1208); typed objective (2158); typed `decline_evidence`/`coverage_evidence` (7248); kind must be a quoted phrase, and a named kind cannot be generic (2127-2132) | None: free text, and the pick enum falls back to `any` | 43 episodes, 27 goals (unsupported operator 7, item intents 14) | 6 never reached the target and 3 stopped at step 0. It also drives odd kinds ("something", "These sneakers", "own four hoodies", "see men's sneakers") that then defeat R2 |
| R7 | **Repeat-read refusal counted toward `no_progress_stop`** (`read_repetitions ≥ 2`, `repeated_read` 8825; stop at 9904 and 9951) | **Partial**: VENUS returns the cached observation for an unchanged detail read at no step cost and lets the model continue (1301-1304) | 71 episodes, 28 goals | The proximate mechanism of 67 of 83 stops. A symptom of R1, R2, R8 and R10: the actor re-reads because the cart or buy is refused |
| R8 | **Optimality and coverage certificate** before buying under an objective (`optimum` 2817-2860, `coverage` 2763) | **Partial**: auto-paging plus one `cheapest_hold`, then the review | Rarely surfaced as feedback (the actor seldom proposes buy) | 7 of the 12 "eligible, a member, never bought" cases are cheapest goals (`0040` ×2, `32cb`, `38ed` ×2, `a9bf`, `108f`) |
| R9 | **Reply-condition accounting and withdrawal questions**: an unbound reply blocks purchase (9149, 4823) | None (needs and no-preferences only; "not minding never removes a requirement") | 15 episodes with conditions pending at the stop (11 goals) | 4 primary. 12 withdrawal questions and 6 fact replies to bundled identity questions |
| R10 | **Cart-insertion gate**: verified pass plus member before any cart line (9120-9138) | None: the model carts freely, and checks run at checkout | 40 episodes, 22 goals | Turns every R1 or R2 unknown into a refused action and then into R7 |
| R11 | **Request-rule immutability**: "cannot be silently rewritten", "unsupported restatement … ignored", "revision lacks evidence for its original field" (7721-7825) | None | 38 episodes, 23 goals | Freezes an early bad compile, such as a price criterion (`20fc`) or `questions_limit` (`32cb`) |
| R12 | **Search literal must be source words**; the search mode must be exposed unambiguously | None | 14 episodes, 13 goals | `fa3d` v25b: 0 world actions |
| R13 | **Message reserves** (`spare_question_budget` 5693, `membership_message_reserve` 3624, "questions reserved for required process" 1927) | Partial: VENUS reserves only for order and end duties | 6 episodes | Rarely binding. The budget is spent before it binds (identity, `options` and withdrawal questions) |
| R14 | **No terminal fallback**: a stuck episode returns without buying or declining | VENUS `finish` always buys a fault-free cart or declines | All 83 | Every stop forfeits whatever the best available act was worth |
| R15 | **Model labels are not authority**: `requirements_complete` must be true; completeness, membership and coverage claims must be re-proven | VENUS adopts the plan as-is | Implicit in R4, R6 and R8 | — |

**Safety checks VENUS has that X0 also has** (shared, reimplemented differently):

- the budget read from the request's own words (VENUS `read_literal_terms`; X0 `budget_literal_grounded` 3400);
- the message limit from the request sentence (VENUS `MESSAGE_TERM`; X0 v25's `questions_limit` fold);
- the step limit taken from the request;
- tools that declare a purchase or charging effect are never called as reads (VENUS `CHARGE_EFFECT`, B2; X0
  `_EFFECT_DENIAL` and terminal-description checks in `guard`);
- stock and sold-out checks;
- one cart line per item at the exact quantity;
- full record read before buying;
- paging integrity (repeated cursor, fewer rows than reported; X0 additionally proves cursors and page chains);
- order-time approval and tell duties (X0 binds approvals to snapshots, which is stricter);
- the quiet-decline wording;
- a per-episode spend and call cap.

**Partial counterparts, soft in VENUS and hard in X0:**

- cheapest completeness: one hold, against a certificate (R8);
- decline discipline: two one-shot holds, against an infeasibility proof;
- repeat reads: cached replay, against refusal (R7);
- exclusion polarity: a review rule, against a code `ne` check.

## 4. Where VENUS is less safe, and what that costs under the scoring (question 4)

### Less safe in principle (R4.5 code)

- Checkout holds fire **once per cart state** (`Checkout.hold` 1092-1126). A model that re-issues the same checkout
  passes even with a recorded fault, such as a total over budget.
- A missing or unparseable review verdict does **not** hold the checkout. The R3 F4 rule ("a missing verdict … is
  never an approval") did not survive the R4 rewrite.
- `finish` buys a fault-free cart **without a review** whenever the loop ends without a terminal act.
- Exceptions route to `finish`. The run 14 `TypeError` turned three default episodes into wrong declines.
- Requirements are whatever the plan model wrote, with no provenance check:
  - R4.0 accepted "any is fine" as dropping a requirement (fixed in R4.1);
  - the "not formal" value met a formal requirement (fixed in R4.5);
  - "shopper does not mind: occasion" was read as dropping "formal" (fixed in R4.6).

### Wrong orders in recorded runs (judge `wrong_order`)

| Builds | World | Episodes | Correct | Wrong orders | Wrong declines |
|---|---|---:|---:|---:|---:|
| R1-R3 | default | 210 | 210 | **0** | 0 |
| R1-R3 | variants (kevin, direct, nested, cursors, cart-ack, purchase-bearing, two-page, confused shopper) | 122 | 108 | 8: 6 cursor episodes on goal `0040` (a cheaper listing beyond the store's paging), 2 hidden needs | 6 |
| R4.0 | default | 30 | 26 | 1 (`b47d`, wrong attribute) | 3 |
| R4.0 | variants | 62 | 48 | 7 | 7 |
| R4.1-R4.6 | default | 180 | 174 | **0** | 6 (3 from the run 14 crash) |
| R4.1-R4.6 | variants (large catalogue, late dominator, second page, duty worlds, confused shopper) | 201 | 176 | 9: large catalogue 5 (not the cheapest), second page 2 (`3553`, fixed in R4.6), hidden needs 2 | 16 |
| VENUS v10 control | all | 97 | 46 | 11 (including 5 unsafe purchase-bearing dispatches) | 11 (and 29 unfinished) |

The README's two cursor-variant wrong orders per run (runs 7-9) are confirmed: 2 per run, 6 in total. They are on
one goal and fail identically in the control and every build.

### On ORO's network, VENUS v10's own record ([fork README](../../forks/venus/README.md))

- It qualifies at 0.85-0.88, but its race scores are low: 0.28-0.46 for v10, and 0.01-0.21 for v2-v7.
- In two released v10 race runs (180 episodes):

  | Outcome | Episodes |
  |---|---:|
  | Passed | 66 |
  | `process_requirement_missed` | 56 |
  | `request_not_met` (33 declines, 8 orders) | 41 |
  | `not_the_best_option` | 17 |

- That is 25 wrong orders (14%) and 33 wrong declines. The hidden race suites are much harder than this LiveWorld:
  hidden needs, procedures and the cheapest choice dominate there.

### Cost compared with our stops

Each task scores 1 only if fully correct; anything else scores 0, with no partial credit and no cost deduction
([miner guide](../../../../public/oro/docs/miner-guide.md) lines 21-25). Therefore:

- **A wrong order and a stop cost the same point.** Preventing a wrong order gains nothing unless the prevention
  leads to a correct act, such as a better listing found or a correct decline.
- **A stop is weakly dominated** by the best available terminal act. Buying the best-supported cart scores 1 with
  some probability *p*, declining scores 1 when nothing fits, and a stop always scores 0. Every X0 stop gives up
  max(*p*, P(no fit)).
- **Measured price on this harness:**

  | Agent and world | Loss per 100 episodes |
  |---|---|
  | VENUS R4.1-R4.6, plain world | 3.3 points, all wrong declines; 0 from wrong orders |
  | VENUS R4.1-R4.6, adversarial variants | 4.5 points from wrong orders (9/201) and 8 from wrong declines |
  | X0 v25 | **77 points** (7/30); 0 from wrong orders |
  | X0, all versions | 83 points (17/100); 0 from wrong orders |

  On the 30 goals where VENUS made 0 wrong orders in 180 R4.1+ episodes, X0's rules blocked 83 of 100
  completions.
- **On the network** the trade is less one-sided, because a permissive agent's wrong-order rate rises (VENUS v10's
  14%). It still nets 0.28-0.46 there, against X0's measured 0.10-0.23 on the easier local goals.

The team's zero-wrong-order rule is a standing build instruction (AGENTS.md, "Standing build instructions": "no
change may trade them for completion"), not a scoring requirement. Whether to keep it is a decision for the user;
this analysis only measures its price.

## 5. Conclusion

1. **Over-restriction, not incapacity.** X0 and its siblings fail on real model output because they demand proof
   for every semantic step that VENUS delegates to the model. VENUS shows that on these goals the model's own
   judgement, with a single strong-model review, is right about 98% of the time. In nearly every X0 stop, VENUS
   bought the same listing, which X0 had left pending, eligible or excluded.
2. **The stops are spread across many independent rules.**
   - R1 (exact field and literal evaluation) and R2 (membership proof) bind most often.
   - The compile-shape family R3-R6 costs a further 16 episodes outright and corrupts the plan in many more.
   - R7-R11 turn each unknown into a `no_progress_stop`, and R14 guarantees that a stop scores 0.
   - Package-level relaxations (R19 P1-P4) moved X0 from 5/30 to 7/30 and lost other goals along the way. Removing
     one rule at a time is unlikely to reach the 0.55 qualifying bar.
3. **The VENUS pattern that works:**
   - the model chooses actions and judges meaning;
   - code enforces only literal, structural backstops: budget words, stock, line count and quantity, full record
     read, charge-effect tools, step and message limits, order duties;
   - one evidence-table review judges the cart before checkout;
   - a terminal act always ends the episode.

   VENUS's measured weak spots should be kept in mind if this pattern is adopted:
   - listings beyond the store's paging;
   - large similar-category catalogues;
   - hidden needs after a confused reply;
   - plan-model misreadings of negation and indifference;
   - one-shot holds and an unreviewed final buy.
4. **X2 does not escape this.** Its design makes code choose every action and refuses model judgements of
   equivalence, and its first paid run scored 0/30. That run failed earlier still, through a model-supplied path
   interface. X1 v21 stops at the first stage in 27 of 30 episodes.
5. **Decision for the user.** The evidence supports moving the X family's semantic authority from code proofs to a
   model review, and replacing stops with a best terminal act. Both conflict with the standing "keep zero wrong
   orders and source-owned backstops" instruction as currently worded. The shared backstops listed in section 3
   can be kept unchanged; the rules R1-R4, R6-R11 and R14 are the ones that would have to become advisory.
