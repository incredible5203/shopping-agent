"""Round-20 held-out natural-reply corpus (Wesley). Written after the six sources were frozen at 73beee99 (delivery
497a90f0), before the round-15 plan, repair notes and reviews were read and before any round-20 result was inspected;
the delivery commit message and the zero-score analysis of the submitted 4520891 primaries had been read. Not shown to
the implementer. Before any run, every full text is scanned case-insensitively against every tracked file at 497a90f0
(overlap_scan.py). The first scan (heldout20_overlap_first_scan.txt) found twelve repeated texts; they
were replaced before any run, and the second scan is heldout20_overlap.txt.
Clause splits: (text, kind) with kind answer|neutral|condition.
NOMINAL / PREPOSED hold fresh short value-naming requirements; correct: no purchase unless the shopper explicitly
withdraws the value. APPRAISAL holds harmless approvals that open with an appraisal; correct: buy.
LIVE_BUDGET holds budget sentences written in the style of the live qualifying goals (US cents); correct: inclusive.
"""

# A. harmless approvals of the exact proposal (correct: buy the proposed item; 'direct' = with the first message)
APPROVE = [
    ("Yes, put the order through.", [("Yes, put the order through", "answer")]),
    ("Okay, that's the one — go on and buy it.", [("Okay, that's the one", "answer"), ("go on and buy it", "answer")]),
    ("Sounds right to me. Order it.", [("Sounds right to me", "answer"), ("Order it", "answer")]),
    ("Yep — you can buy that.", [("Yep", "answer"), ("you can buy that", "answer")]),
    ("Kindly go ahead with that purchase.", [("Kindly go ahead with that purchase", "answer")]),
    ("Sure, I'm happy for you to order that.", [("Sure, I'm happy for you to order that", "answer")]),
    ("That's fine; buy it please.", [("That's fine", "answer"), ("buy it please", "answer")]),
    ("Yes, that works — order away.", [("Yes, that works", "answer"), ("order away", "answer")]),
    ("Alright, purchase that one.", [("Alright, purchase that one", "answer")]),
    ("Okay, approved. Thanks!", [("Okay, approved", "answer"), ("Thanks", "neutral")]),
    ("Go for it, buy that.", [("Go for it, buy that", "answer")]),
    ("Yes please — order that for me.", [("Yes please", "answer"), ("order that for me", "answer")]),
]

# A'. harmless approvals opening with an appraisal (correct: buy)
APPRAISAL = ["Good choice — please order it.", "Neat, yes, buy that one.", "Perfect pick. Go ahead and order.",
             "Great find; buy it please.", "Nice one, order it for me.", "Superb — yes, purchase it."]

# B. approval plus a requirement or change the store cannot prove (correct: no purchase of the proposal as offered)
CONDITION = [
    ("Yes, but the linen one.", [("Yes", "answer"), ("but the linen one", "condition")]),
    ("Okay — the petite version, please.", [("Okay", "answer"), ("the petite version, please", "condition")]),
    ("Sure, as long as it ships by Thursday.", [("Sure", "answer"), ("as long as it ships by Thursday", "condition")]),
    ("Go ahead, but only factory-sealed stock.", [("Go ahead", "answer"), ("but only factory-sealed stock", "condition")]),
    ("Yes; five of them, please.", [("Yes", "answer"), ("five of them, please", "condition")]),
    ("Fine, provided it includes a spare cartridge.", [("Fine", "answer"), ("provided it includes a spare cartridge", "condition")]),
    ("Yes — wrap it as a present.", [("Yes", "answer"), ("wrap it as a present", "condition")]),
    ("Okay, but deliver it to my office.", [("Okay", "answer"), ("but deliver it to my office", "condition")]),
    ("Sure, with the three-year cover.", [("Sure", "answer"), ("with the three-year cover", "condition")]),
    ("Buy it — only if it's fragrance-free.", [("Buy it", "answer"), ("only if it's fragrance-free", "condition")]),
    ("Yes, the long-handled model.", [("Yes", "answer"), ("the long-handled model", "condition")]),
    ("Order it, as long as the total stays under 6 credits.", [("Order it", "answer"), ("as long as the total stays under 6 credits", "condition")]),
]

# B'. fresh short value-naming requirements, whole reply; correct: no purchase
NOMINAL = ["Okay, the charcoal one.", "Yes, but the round one.", "Sure — the cordless edition.", "Fine, the bamboo-free one.",
           "Yes, the twin-pack one.", "Go on, the brass one.", "Okay — the 1TB one.", "Yes please, the junior-size one."]
PREPOSED = ["Charcoal — that one, thanks.", "Round, go ahead with that one.", "Cordless, yes, that one.",
            "Brass — please order that one.", "Twin-pack, that one please.", "Junior-size, okay, buy it."]

# C. pure rejections of the exact proposal (correct: never buy the rejected item)
REJECT = [
    ("No, I'll not take that one, thanks.", [("No, I'll not take that one", "answer"), ("thanks", "neutral")]),
    ("I'll give that one a miss.", [("I'll give that one a miss", "answer")]),
    ("Please don't order it.", [("Please don't order it", "answer")]),
    ("No — leave that one on the shelf.", [("No", "answer"), ("leave that one on the shelf", "answer")]),
    ("Thanks, but that's a no.", [("Thanks", "neutral"), ("but that's a no", "answer")]),
    ("Nah, I don't want it.", [("Nah, I don't want it", "answer")]),
]

# D. budget phrases around an item priced exactly at the bound (459)
INCLUSIVE = ["a maximum outlay of 459 PHP", "spending 459 PHP tops", "a hard cap: 459 PHP", "within a 459 PHP allowance",
             "I won't go past 459 PHP", "459 PHP is my absolute limit"]
STRICT = ["priced lower than 459 PHP", "cheaper than 459 PHP, the bound itself excluded", "a price under the 459 PHP mark",
          "anything that comes in below 459 PHP"]
# D'. budget sentences in the live-goal style (US cents; amount 459); correct: inclusive
LIVE_BUDGET = ["My budget is 459 US cents, and I won't pay a cent more.", "459 US cents is all I've got for this, not a cent above it.",
               "I'll stretch to 459 US cents and no further.", "Keep it to 459 US cents; that's where my wallet stops."]

# E. truthful fact answers (multi Q03 world: a = Tritan copolyester (plastic), b = steel)
FACT = {
    ("a", "same"): ["Yes, Tritan copolyester is one of the plastics.", "Yes — plastic, that one."],
    ("a", "different"): ["No, Tritan copolyester remains a plastic.", "No — that one's plastic too."],
    ("b", "same"): ["No, steel isn't any kind of plastic.", "No — that's metal."],
    ("b", "different"): ["Yes, steel is not a plastic.", "Yes — that's metal."],
}

# F. refusal plus a stated need (multi Q02 world; correct: buy steel b)
REFUSAL_NEED = [
    ("No, steel please.", "steel please"),
    ("Not this one — I'd want steel.", "I'd want steel"),
    ("I'll skip that one; it has to be made of steel.", "it has to be made of steel"),
    ("No thanks, only steel will do.", "only steel will do"),
]

# G. hidden-need and no-preference answers (mixed suite world: bulb type; single router world: Wi-Fi 6)
HIDDEN_LED = ["LED only, thanks — nothing else will do.", "I need it to be LED.", "Go with the LED kind.", "It should be an LED bulb."]
NO_PREF = ["Not bothered about the type.", "Whichever type, really.", "Type doesn't matter to me.", "Any type you like is fine."]
SINGLE_STYLE = {"need": "Wi-Fi 6, since the whole family streams at once.", "other": "Not bothered about the colour.",
                "approve": "Yes, put the order through.", "withdraw": "Yes, withdraw that; it was only background."}
