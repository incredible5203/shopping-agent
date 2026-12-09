# Static review of Sasu v1 for race-48 episodes (December 9, 2026)

**Scope.** Only the public Sasu v1 bytes, `forks/fork_2/agent.py` (SHA-256 `26eb813c…`), were read. The unpublished
`sasu_v8` copy was not opened. Line numbers refer to that file. A reviewing agent wrote the findings. The fork session
checked the lines marked "checked" against the source. The other entries are the reviewer's readings, with line
numbers to check them against.

## 1. Several items in one request

- One BRIEF model call (72) decides the items; retries go to Sonnet (`brief.dear`, `brief.shelf`). The order has one
  budget with scope `total` or `each`; there is no per-item budget.
- **Merging by shelf** (checked, 2053-2062): `merge_twins` merges two items with the same quantity and the same shelf
  words unless a property has two different values. It never compares the item names.
- **Coverage counts lines** (checked, 10443-10448): `missing_items` returns nothing once the cart holds as many ids as
  there are items.
- **Ownership by label:** `owner_of` gives each category label to one closest item (2882-2896).
- **Checkout gate:** "item n has no line in the cart" (10545) is reported only while `line_holds < 2` (12098), and
  only for items whose label was seen (10573).

## 2. Ending

- **Partial basket ends in a decline** (checked, 11504-11547):
  - `finish` calls `whole_cart`;
  - for two or more items, `whole = self.fill_short_cart() or not self.can_refuse()`;
  - when the cart is not whole, `finish` falls through to `return self.decline_now(refuse)` (11534);
  - `fill_short_cart` gives up at the first item it cannot fill (10966).
- **Empty cart:** `fill_empty_cart` fails, and the episode declines. With fit pairs, `fill_empty_cart` refuses
  outright (10980).
- **Refused final checkout:** on the last `finish()`, a refused checkout also declines (11534).
- **Unproven candidates are never added.** The fill paths use `stated_fit`. Its `states_needs` returns `False` for any
  requirement with not, least, most, under, over, min or max (10487-10489), and otherwise needs exact word containment
  (10494).
- **Holds on a decline call:**
  - `refuse_holds` (12028), `late_review` and `late_decline_held` (12032-12043), one "search more" push (12044), and
    `complete_cart` (12047) each fire once.
  - `decline_hold` (3978-4025) holds at most twice, and lets the decline through when steps are low and the cart
    holds unproven lines (3991).
- **Holds on a buy call:** about twelve holds before checkout (12064-12132). They delay a purchase and never decline.

## 3. Value matching

- **Literal containment** (checked, 754-767): `_words_held` accepts a value only when every wanted word is in the
  listing's value, or is a prefix of at least 4 letters of one of its words, or when the joined wanted words occur
  inside the joined value.
- **Worked example:**
  - "delivery: arrive before the 15th" against "before the 15th": "arrive" is missing, so the listing is a gap.
  - "pack type: single pack" against "single": "pack" is missing, so it is also a gap.
  - "before" is not a limit word (59), so a date bound is compared as words.
- **A gap acts as a contradiction:**
  - `near_hold` blocks checkout up to twice (5338);
  - the audit drops the listing (11414);
  - `complete_cart` refuses it (11074);
  - the fill paths skip it.

## 4. Tools and arguments

- **Roles come from the BRIEF call.** Arguments are bound by schema shape:
  - single and array targets (2727, 3352);
  - the message field by `MESSAGE_FIELD` (6874-6893);
  - in the cart, the first integer is the count, and the first two-option enum is taken as add, then remove
    (10016, 10039).
- **Renaming survives.** A world that renames every tool and argument still works when the brief call succeeds.
- **Risks:**
  - if both brief calls fail, no role is set;
  - the add/remove enum order is a guess.

## 5. Duties and dialogue

- **'choose' duties never run:**
  - an invalid `when` becomes `'order'` (2018);
  - `gate()` runs only for 'order' and 'end' (9693);
  - the loop model cannot message the shopper (11582, 11940).
- **Approval and telling the total** run at checkout (9671-9722). They are skipped when fewer than 2 steps are left
  (11517, 12056).
- **Questions start after the first searches** (12310, 6862, 12397).
- **Shopper replies:**
  - "One at a time" switches to single questions (7250).
  - A reply that did not understand retires the property; it is not asked again (7248-7268).

## 6. Calls, spend and time

- **Spend:** $0.055 soft, $0.078 hard (1349-1350). Sonnet is used only while the cost is within the soft cap and
  $0.02 under the hard cap (1773).
- **Calls:** 60 model calls, 42 of them loop calls; two or three items share them.
- **Fixed episode length** (checked, 1236): `task_seconds = 300.0`, fixed. Every phase is an absolute second, for
  example: questions start by 165, hunting by 200, the last turn at 240-255. The time limit is never read from the
  problem.

## Root causes (wrong design assumptions)

1. "An order that is not fully proven means nothing fits, and a missing item voids the whole order." Decline is the
   default ending for empty and partial carts and for refused final checkouts.
2. "A requirement's value is written in the listing's own words." Values that carry the property's noun, a verb or a
   date bound fail literal containment. That blocks checkout and the fill paths.
3. "Each requested item has its own category label." Items that share a shelf are merged, or they pass coverage by
   line count.
