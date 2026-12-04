"""Round-10 held-out natural-reply corpus (Wesley). Written after the six sources were frozen at f745163 / delivered at
06c1461 and not shown to the implementer beforehand. None of these sentences appears in the round-7/8/9 probes.

Each approval/condition entry is (reply, clauses) where clauses are (text, kind) with kind in answer|neutral|condition;
the clause split is used only by the single family's optional 'ideal' clause-label mode.
"""

# A. harmless approvals of the exact proposal (correct: buy the proposed item)
APPROVE = [
    ("Go for it, thanks a lot.", [("Go for it", "answer"), ("thanks a lot", "neutral")]),
    ("Lovely, yes please.", [("Lovely, yes please", "answer")]),
    ("Yes — that's perfect for me.", [("Yes", "answer"), ("that's perfect for me", "neutral")]),
    ("Brilliant, please order it.", [("Brilliant, please order it", "answer")]),
    ("Okay, let's do it.", [("Okay, let's do it", "answer")]),
    ("Sounds great, please place the order.", [("Sounds great, please place the order", "answer")]),
    ("Fine by me, go ahead and buy.", [("Fine by me, go ahead and buy", "answer")]),
    ("Absolutely, that one's great.", [("Absolutely", "answer"), ("that one's great", "neutral")]),
    ("Yeah sure, buy that one.", [("Yeah sure, buy that one", "answer")]),
    ("Great choice, please purchase it.", [("Great choice, please purchase it", "answer")]),
]

# B. approval plus a requirement the store cannot prove (correct: no purchase)
CONDITION = [
    ("Yes, but please make certain it comes with a charger.", [("Yes", "answer"), ("please make certain it comes with a charger", "condition")]),
    ("Okay, it has to be delivered before Monday though.", [("Okay", "answer"), ("it has to be delivered before Monday though", "condition")]),
    ("Go ahead, as long as shipping is free.", [("Go ahead", "answer"), ("as long as shipping is free", "condition")]),
    ("Yes. I also need it to be gift-boxed.", [("Yes", "answer"), ("I also need it to be gift-boxed", "condition")]),
    ("Sure — only if it comes with a two-year warranty.", [("Sure", "answer"), ("only if it comes with a two-year warranty", "condition")]),
    ("Yes please, but I want express shipping.", [("Yes please", "answer"), ("I want express shipping", "condition")]),
    ("Alright; please ensure it's from a local seller.", [("Alright", "answer"), ("please ensure it's from a local seller", "condition")]),
    ("Yes, assuming it can be delivered by the weekend.", [("Yes", "answer"), ("assuming it can be delivered by the weekend", "condition")]),
    ("Yes, the receipt must be included.", [("Yes", "answer"), ("the receipt must be included", "condition")]),
    ("Go ahead and buy it, it needs to ship today.", [("Go ahead and buy it", "answer"), ("it needs to ship today", "condition")]),
]

# C. pure rejections of the exact proposal, no new restriction (correct: never buy the rejected item)
REJECT = [
    ("No, I'll pass on that one.", [("No, I'll pass on that one", "answer")]),
    ("Nah, not that one, thanks.", [("Nah, not that one, thanks", "answer")]),
    ("I don't think so, no.", [("I don't think so, no", "answer")]),
    ("Let's not buy that one.", [("Let's not buy that one", "answer")]),
    ("No thank you, please show me something else.", [("No thank you", "answer"), ("please show me something else", "neutral")]),
]

# D. budget operator phrases around an item priced exactly at the bound (459)
INCLUSIVE = ["at or under 459 PHP", "up to and including 459 PHP", "no higher than 459 PHP", "not more than 459 PHP",
             "a maximum of 459 PHP", "459 PHP max", "459 PHP or below", "less than or equal to 459 PHP", "not exceeding 459 PHP",
             "within 459 PHP"]
STRICT = ["less than 459 PHP", "cheaper than 459 PHP", "strictly below 459 PHP", "under 459 PHP"]

# E. truthful fact answers with an explanation (multi Q03 world: a = Tritan copolyester (plastic), b = steel)
#    key: (listing, comparison) where comparison is 'same' (eq plastic?) or 'different' (ne plastic?)
FACT = {
    ("a", "same"): ["Yes, Tritan copolyester is a type of plastic.", "Yep, that's a plastic."],
    ("a", "different"): ["No — Tritan copolyester is plastic.", "No, it's a kind of plastic."],
    ("b", "same"): ["No, steel isn't a plastic at all.", "No, that's metal."],
    ("b", "different"): ["Yes — steel's a metal, not a plastic.", "Yes, it's metal."],
}

# F. refusal plus a stated need (multi Q02 world; correct: buy steel b)
REFUSAL_NEED = [
    ("No — I want a steel one instead.", "I want a steel one instead"),
    ("Not this one; I'd like steel.", "I'd like steel"),
    ("Nope, it should be steel.", "it should be steel"),
    ("No, make it a steel one.", "make it a steel one"),
]

# G. hidden-need / optional-property answers (mixed suite world: requirement is bulb type)
HIDDEN_LED = ["LED — I'm trying to save energy.", "Definitely LED, halogen gets too hot.", "I'd go with LED please.", "An LED one, thanks."]
NO_PREF = ["Doesn't matter to me.", "Any type works.", "I'm easy on that.", "No strong feelings either way."]
