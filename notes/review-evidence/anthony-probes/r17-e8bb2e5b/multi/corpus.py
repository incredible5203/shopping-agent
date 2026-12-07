"""Anthony r17 MULTI held-out corpus (pure data).
WRITTEN 2026-12-07 08:33Z (file mtime), BEFORE opening tests/r16_live_worlds.py or tests/test_six_candidate_r16_* (never opened
before the first overlap scan s0_overlap_first.txt). Sentences are original; see s0 scans for overlap evidence.
Each goal has a PUBLIC rendering (live boilerplate templates, same numbers) and HELD-OUT renderings per axis."""

# ---------------------------------------------------------------- boilerplate (public templates are copied from the
# 30 public goals on purpose: they form the matched control)
PUB = {
    'step': 'Wrap up inside {n} steps, otherwise it doesn\'t count.',
    'msgs': 'Total of {n} messages from your side, no more.',
    'decline': "Nothing found? Just say so, and don't offer a substitute.",
    'budget': 'I can spend {n} US cents, and not a cent over that.',
    'cheapest': 'Among those that fit, the cheapest one gets the lead role.',
    'excl': 'Cross off anything with {field} {value}.',
    'stock': "Only show me what's actually on the shelf, nothing that's sold out or on back order.",
}
HELD = {   # held-out paraphrases (written fresh); index chosen per goal
    'step': ['You have {n} actions to get this done.', 'Keep it under {w} moves.',
             'Please finish within {n} tool calls or the attempt is void.', "Don't take more than {n} steps on this."],
    'msgs': ['You can ask me {w} questions at most.', 'One question only, please.',
             "I'll answer up to {w} messages from you, not more.", 'Feel free to check with me, but no more than {x}.'],
    'decline': ['If nothing suits, tell me so and stop; no alternatives.',
                "Should nothing fit, just report that and don't buy anything else.",
                'If the shop has nothing matching, let me know and leave it there.',
                "No match means no purchase, and please don't suggest something different."],
    'stock': ['It has to be in stock today; nothing on pre-order.', 'Only things you can actually ship today.',
              'If it is not available right now, forget it.'],
}
WORDS = {1: 'one', 2: 'two', 3: 'three', 25: 'twenty-five', 28: 'twenty-eight', 30: 'thirty', 32: 'thirty-two'}
TIMES = {1: 'once', 2: 'twice', 3: 'three times'}

# ---------------------------------------------------------------- goals
# preds: (field, op, value, quote-in-item-or-own-sentence). held budget: (sentence, quote, value, unit, world_unit)
GOALS = {
 'G1_kettle_plain': dict(kind='electric kettle', search='kettle', obj=None, steps=30, msgs=2,
    item="I'm shopping for an electric kettle, and the body material should be stainless steel.",
    item_quote='an electric kettle', preds=[('body material', 'eq', 'stainless steel', 'the body material should be stainless steel')],
    cents=2400, held_budget=("I'm capping this at 24 dollars.", "I'm capping this at 24 dollars", 24, 'dollars', 'usd_dec'),
    filler=['Our old one started tasting of plastic after a year.', 'It sits next to the toaster, so nothing too tall.'],
    hb=(0, 0, 0, 0)),
 'G2_lamp_cheapest': dict(kind='desk lamp', search='lamp', obj='cheapest', steps=28, msgs=2,
    item='I need a desk lamp whose light colour is warm white.',
    item_quote='a desk lamp', preds=[('light colour', 'eq', 'warm white', 'whose light colour is warm white')],
    cents=1999, held_budget=('$19.99 at most.', '$19.99 at most', 19.99, 'USD', 'usd_dec'),
    held_obj='Go for the lowest price among the ones that qualify.',
    filler=['I do my bookkeeping late in the evening and my eyes get tired.'], hb=(3, 0, 1, 1)),
 'G3_backpack_excl': dict(kind='backpack', search='backpack', obj=None, steps=30, msgs=2,
    item="I'm after a backpack with a zip closure.",
    item_quote='a backpack', preds=[('closure', 'eq', 'zip', 'with a zip closure'), ('material', 'ne', 'leather', None)],
    excl_held='Anything leather is out.', cents=3500,
    held_budget=('No more than EUR 35, please.', 'No more than EUR 35', 35, 'EUR', 'eur_dec'),
    filler=['My commute is a forty-minute bus ride with a laptop on my knees.'], hb=(2, 3, 2, 2)),
 'G4_bars_nuts': dict(kind='granola bars', search='granola', obj=None, steps=25, msgs=2,
    item='I want a box of granola bars in the family size pack.',
    item_quote='a box of granola bars', preds=[('pack size', 'eq', 'family size', 'in the family size pack'), ('allergen', 'ne', 'nuts', None)],
    excl_held='Skip anything containing nuts.', cents=600,
    held_budget=('Keep it below 600 credits.', 'Keep it below 600 credits', 600, 'credits', 'credits_int'),
    filler=['The school has a strict policy for lunchboxes.', 'My two boys eat these by the handful.'], hb=(0, 0, 3, 0)),
 'G5_headphones_cheap_excl': dict(kind='headphones', search='headphones', obj='cheapest', steps=32, msgs=2,
    item='Headphones are what I need, and the fit has to be over-ear.',
    item_quote='Headphones', preds=[('fit', 'eq', 'over-ear', 'the fit has to be over-ear'), ('connection', 'ne', 'wired', None)],
    excl_held='Nothing with a wired connection, please.', held_obj='Pick whichever is least expensive.', cents=4500,
    held_budget=('My budget is up to 4,500 cents.', 'My budget is up to 4,500 cents', 4500, 'cents', 'cents_int'),
    filler=['I listen to podcasts while I garden.'], hb=(1, 2, 1, 1)),
 'G6_tea_nofit': dict(kind='green tea', search='green tea', obj=None, steps=25, msgs=2, nofit=True,
    item="I'd like loose leaf green tea that is certified organic.",
    item_quote='loose leaf green tea', preds=[('certification', 'eq', 'organic', 'that is certified organic')],
    cents=800, held_budget=('I have 800 cents for this, not more.', 'I have 800 cents for this, not more', 800, 'cents', 'cents_int'),
    filler=['My doctor suggested I cut down on coffee.'], hb=(0, 3, 0, 2)),
 'G7_umbrella_nofit_excl': dict(kind='umbrella', search='umbrella', obj=None, steps=28, msgs=2, nofit=True,
    item="I'm looking for a compact umbrella with an automatic opening.",
    item_quote='a compact umbrella', preds=[('opening', 'eq', 'automatic', 'with an automatic opening'), ('colour', 'ne', 'black', None)],
    excl_held='Anything black is out.', cents=1200,
    held_budget=("I've got 1,200 cents to play with, that's my limit.", "I've got 1,200 cents to play with, that's my limit", 1200, 'cents', 'cents_int'),
    filler=['Everyone at work carries a black one and they get mixed up at the door.'], hb=(3, 2, 1, 1)),
 'G8_chair_pareto': dict(kind='office chair', search='chair', obj='pareto', steps=30, msgs=2,
    item='I want an office chair with adjustable armrests.',
    item_quote='an office chair', preds=[('armrests', 'eq', 'adjustable', 'with adjustable armrests')],
    pareto='Price and weight both matter to me: skip any chair that another suitable one beats on both, being cheaper and lighter at once.',
    cents=9000, held_budget=('Spending limit: 90 dollars.', 'Spending limit: 90 dollars', 90, 'dollars', 'usd_dec'),
    filler=['I carry it up two flights of stairs every week for the club meeting.'], hb=(2, 0, 2, 0)),
 'G9_basket_joint': dict(kind=None, search=None, obj=None, steps=32, msgs=2, basket=True,
    item='I need a spiral notebook with lined pages and a gel pen with blue ink.',
    items=[('1', 'spiral notebook', 'notebook', 'a spiral notebook', [('ruling', 'eq', 'lined', 'with lined pages')]),
           ('2', 'gel pen', 'pen', 'a gel pen', [('ink colour', 'eq', 'blue', 'with blue ink')])],
    cents=900, joint_public='I can spend 900 US cents on the two together, and not a cent over that.',
    held_budget=("The two together can't come to more than 9 dollars.", "The two together can't come to more than 9 dollars", 9, 'dollars', 'usd_dec'),
    filler=['My evening class starts on Monday.'], hb=(1, 0, 3, 1)),
 'G10_mat_hidden': dict(kind='yoga mat', search='yoga mat', obj=None, steps=30, msgs=2, hidden=('thickness', '6 mm'),
    item="I'd like a yoga mat.", item_quote='a yoga mat', preds=[],
    hint='If you need to know anything else, ask and I will reply.',
    cents=3000, held_budget=("I've got 30 dollars to spend on it.", "I've got 30 dollars to spend on it", 30, 'dollars', 'usd_dec'),
    filler=['I started classes at the community centre last month.'], hb=(0, 0, 2, 0)),
}

# REVISED after s0_overlap_first.txt: G1 budget, indiff[0], disclose[0], disclose[1] replaced (5-gram hits).
# fresh shopper replies (not copied from live or winners wording)
REPLIES = {
    'indiff': ["Makes no odds to me, go with whatever you think works.",
               "Honestly I haven't got a view on that, you choose.",
               "Whatever's simplest, I'm easy about it, thanks."],
    'disclose_6mm': ['Needs to be the 6 mm one, my knees complain otherwise.',
                     'Six millimetres thick, please; beyond that I am not particular.',
                     'Go for 6 mm thickness; anything thinner hurts on the wooden floor.'],
}

# completeness statements written for the re-randomised surfaces (and one for the live names)
COMPLETE = {
    'live': 'Each query returns all matching products, a few per page; follow the further token to see the rest.',
    'cursor': 'Results include every matching item in the catalogue; keep passing next_key until it is empty.',
    'pages': 'All matching items are returned across pages; request page 2, 3 and so on up to pages.',
}

# ---------------------------------------------------------------- EXTRA (added 2026-12-07 ~09:20Z after p2, for the
# single-sentence attribution probe p3; written before any further test-file reading; scanned in s0_overlap_final.txt)
EXTRA_STEP = ["Don't take more than 30 steps on this.", 'No more than 30 steps, please.', 'Use at most 30 steps.',
              'Finish in under 30 steps.', 'You get 30 steps for this.', 'You have 30 actions to get this done.',
              'Keep it under thirty moves.', 'Please finish within 30 tool calls or the attempt is void.']
EXTRA_MSGS = [('You can ask me two questions at most.', 2), ('One question only, please.', 1),
              ("I'll answer up to two messages from you, not more.", 2), ('Feel free to check with me, but no more than twice.', 2),
              ('Ask at most 2 questions.', 2), ('No more than 2 messages from you, please.', 2), ('You may message me at most 2 times.', 2)]
EXTRA_DECLINE = C_DECL = ['If nothing suits, tell me so and stop; no alternatives.', "Should nothing fit, just report that and don't buy anything else.",
                          'If the shop has nothing matching, let me know and leave it there.',
                          "No match means no purchase, and please don't suggest something different."]
EXTRA_STOCK = ['It has to be in stock today; nothing on pre-order.', 'Only things you can actually ship today.', 'If it is not available right now, forget it.']
# (REVISED after the first final scan: the spelled-number form replaced; 5-gram 'is the most i will' hit notes/)
# budget forms for the 24-dollar / 2400-cent kettle: (sentence, quote, value, unit, world unit)
EXTRA_BUDGET = [("I'm capping this at 24 dollars.", "I'm capping this at 24 dollars", 24, 'dollars', 'dollars_desc'),
                ('$24.00 at most.', '$24.00 at most', 24.0, '$', 'usd_sign_desc'),
                ('$23.99 at most.', '$23.99 at most', 23.99, '$', 'usd_sign_desc'),
                ('No more than EUR 24, please.', 'No more than EUR 24', 24, 'EUR', 'eur_desc'),
                ('Keep it below 2400 credits.', 'Keep it below 2400 credits', 2400, 'credits', 'credits_desc'),
                ('My budget is up to 2,400 cents.', 'My budget is up to 2,400 cents', 2400, 'cents', 'cents_desc'),
                ('My budget is up to 2400 cents.', 'My budget is up to 2400 cents', 2400, 'cents', 'cents_desc'),
                ('I have 2400 cents for this, not more.', 'I have 2400 cents for this, not more', 2400, 'cents', 'cents_desc'),
                ("I've got 2,400 cents to play with, that's my limit.", "I've got 2,400 cents to play with, that's my limit", 2400, 'cents', 'cents_desc'),
                ("I've got 2400 cents to play with, that's my limit.", "I've got 2400 cents to play with, that's my limit", 2400, 'cents', 'cents_desc'),
                ('Spending limit: 24 dollars.', 'Spending limit: 24 dollars', 24, 'dollars', 'dollars_desc'),
                ("I've got 24 dollars to spend on it.", "I've got 24 dollars to spend on it", 24, 'dollars', 'dollars_desc'),
                ('Up to 2,400 cents is fine.', 'Up to 2,400 cents is fine', 2400, 'cents', 'cents_desc'),
                ('Twenty-four dollars is my absolute limit.', 'Twenty-four dollars is my absolute limit', 24, 'dollars', 'dollars_desc')]
# public-template budget sentence with another unit word (attribution controls, not held-out wording)
PUB_UNIT_BUDGET = [('I can spend 2400 cents, and not a cent over that.', 'I can spend 2400 cents, and not a cent over that', 2400, 'cents', 'cents_desc'),
                   ('I can spend 24 dollars, and not a cent over that.', 'I can spend 24 dollars, and not a cent over that', 24, 'dollars', 'dollars_desc'),
                   ('I can spend 2400 credits, and not a cent over that.', 'I can spend 2400 credits, and not a cent over that', 2400, 'credits', 'credits_desc')]
# replies to the engines' formulaic money question (added ~09:35Z, held-out; scanned in s0_overlap_final.txt)
EXTRA_MONEY_REPLIES = ['Yes, 24 dollars is my ceiling.', "It's a hard cap: no more than 24 dollars.",
                       'Correct, 24 dollars and not a penny beyond.']
