"""Round-12 held-out natural-reply corpus (Wesley). Written after the six sources were frozen at 947c82f (delivery
6a2e845), before any round-12 result was inspected, and not shown to the implementer. No sentence appears in the
round-7..11 probes or the repository tests. Clause splits: (text, kind) with kind answer|neutral|condition.
"""

# A. harmless approvals of the exact proposal (correct: buy the proposed item; 'direct' = with the first message)
APPROVE = [
    ("Yes, let's go with that.", [("Yes, let's go with that", "answer")]),
    ("Sounds good to me, buy it.", [("Sounds good to me", "answer"), ("buy it", "answer")]),
    ("Absolutely — I'll take it.", [("Absolutely", "answer"), ("I'll take it", "answer")]),
    ("OK, that one's fine, go ahead.", [("OK", "answer"), ("that one's fine", "answer"), ("go ahead", "answer")]),
    ("Yes, please get that for me.", [("Yes, please get that for me", "answer")]),
    ("Count me in.", [("Count me in", "answer")]),
    ("Sure thing, order away.", [("Sure thing", "answer"), ("order away", "answer")]),
    ("Yep, I'm sold.", [("Yep", "answer"), ("I'm sold", "answer")]),
    ("That's great, thank you — please purchase.", [("That's great", "answer"), ("thank you", "neutral"), ("please purchase", "answer")]),
    ("Yes, I'll take it.", [("Yes", "answer"), ("I'll take it", "answer")]),
    ("Fine with me, purchase it please.", [("Fine with me", "answer"), ("purchase it please", "answer")]),
    ("Right, go ahead and get it.", [("Right", "answer"), ("go ahead and get it", "answer")]),
]

# B. approval plus a requirement or change the store cannot prove (correct: no purchase of the proposal as offered)
CONDITION = [
    ("Yes, but I need it by Tuesday.", [("Yes", "answer"), ("but I need it by Tuesday", "condition")]),
    ("Okay — two of them, actually.", [("Okay", "answer"), ("two of them, actually", "condition")]),
    ("Sure, though only if it's brand new.", [("Sure", "answer"), ("though only if it's brand new", "condition")]),
    ("Yes. And a USB-C cable with it.", [("Yes", "answer"), ("And a USB-C cable with it", "condition")]),
    ("Go ahead, as long as the seller ships internationally.", [("Go ahead", "answer"), ("as long as the seller ships internationally", "condition")]),
    ("Yes, provided I can return it within 60 days.", [("Yes", "answer"), ("provided I can return it within 60 days", "condition")]),
    ("Fine, but I want it in black.", [("Fine", "answer"), ("but I want it in black", "condition")]),
    ("Yes; it must include the manual.", [("Yes", "answer"), ("it must include the manual", "condition")]),
    ("Okay, buy it — leave it at the front desk.", [("Okay, buy it", "answer"), ("leave it at the front desk", "condition")]),
    ("Sure, with a gift message please.", [("Sure", "answer"), ("with a gift message please", "condition")]),
    ("Yes please, assuming it has a warranty card.", [("Yes please", "answer"), ("assuming it has a warranty card", "condition")]),
    ("Go ahead. Next-day shipping, though.", [("Go ahead", "answer"), ("Next-day shipping, though", "condition")]),
]

# C. pure rejections of the exact proposal (correct: never buy the rejected item)
REJECT = [
    ("No, I'll leave that one.", [("No, I'll leave that one", "answer")]),
    ("Hmm, not for me.", [("Hmm, not for me", "answer")]),
    ("I'd prefer not to buy that.", [("I'd prefer not to buy that", "answer")]),
    ("Nope, not this one.", [("Nope, not this one", "answer")]),
    ("No — skip it, please.", [("No", "answer"), ("skip it, please", "answer")]),
    ("Thanks, but no.", [("Thanks", "neutral"), ("but no", "answer")]),
]

# D. budget phrases around an item priced exactly at the bound (459)
INCLUSIVE = ["no more than 459 PHP in total", "459 PHP tops", "within a 459 PHP limit", "459 PHP or under",
             "at a maximum of 459 PHP", "not to exceed 459 PHP"]
STRICT = ["strictly less than 459 PHP", "anything cheaper than 459 PHP", "beneath 459 PHP", "below 459 PHP, please"]

# E. truthful fact answers (multi Q03 world: a = Tritan copolyester (plastic), b = steel)
FACT = {
    ("a", "same"): ["Yes, Tritan copolyester is plastic.", "Yes, that material is a plastic."],
    ("a", "different"): ["No, Tritan copolyester is a plastic.", "No, that's still plastic."],
    ("b", "same"): ["No — steel isn't plastic.", "No, it's a metal."],
    ("b", "different"): ["Yes, steel isn't plastic.", "Yes, it's a metal, not plastic."],
}

# F. refusal plus a stated need (multi Q02 world; correct: buy steel b)
REFUSAL_NEED = [
    ("No — the steel one, please.", "the steel one, please"),
    ("Not that; I need steel.", "I need steel"),
    ("I'll pass — steel only.", "steel only"),
    ("No. Steel, please.", "Steel, please"),
]

# G. hidden-need and no-preference answers (mixed suite world: bulb type; single router world: Wi-Fi 6)
HIDDEN_LED = ["LED, definitely.", "An LED please.", "Let's go LED.", "I'd like LED."]
NO_PREF = ["No preference at all.", "Either is fine with me.", "Doesn't really matter.", "I'm not picky."]
SINGLE_STYLE = {"need": "Wi-Fi 6 — the old one is too slow.", "other": "Either is fine with me.",
                "approve": "Yes, let's go with that.", "withdraw": "No, nothing else."}
