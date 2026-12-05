"""Round-15 held-out natural-reply corpus (Wesley). Written after the six sources were frozen at f9f646d (delivery
5ae4be8), before Kevin's round-8 notes were read and before any round-15 result was inspected; not shown to the
implementer. Before any run, every full text is scanned case-insensitively against every tracked file at 5ae4be8
(overlap_scan.py). The first scan (heldout15_overlap_first_scan.txt) found seven repeated texts, all earlier
review, corpus or test material; they were replaced before any run, and the second scan is heldout15_overlap.txt.
Clause splits: (text, kind) with kind answer|neutral|condition.
SINGLE_STYLE['withdraw'] answers the agent's 'Do you withdraw ...?' question affirmatively (round 14's fixture did not).
"""

# A. harmless approvals of the exact proposal (correct: buy the proposed item; 'direct' = with the first message)
APPROVE = [
    ("Yes, go right ahead with that one.", [("Yes, go right ahead with that one", "answer")]),
    ("Mm, looks good — I'm in.", [("Mm, looks good", "answer"), ("I'm in", "answer")]),
    ("Okay, let's buy it.", [("Okay, let's buy it", "answer")]),
    ("That one, yes. Please order.", [("That one, yes", "answer"), ("Please order", "answer")]),
    ("Sure, I'm on board with that.", [("Sure, I'm on board with that", "answer")]),
    ("Fantastic — get that one for me.", [("Fantastic", "answer"), ("get that one for me", "answer")]),
    ("Yes, that's the right pick.", [("Yes, that's the right pick", "answer")]),
    ("Fine, you can buy that.", [("Fine, you can buy that", "answer")]),
    ("Agreed, let's get it.", [("Agreed, let's get it", "answer")]),
    ("Excellent choice, go for it.", [("Excellent choice", "answer"), ("go for it", "answer")]),
    ("Yes please, that is ideal.", [("Yes please", "answer"), ("that is ideal", "answer")]),
    ("Cool, sounds like the one.", [("Cool, sounds like the one", "answer")]),
]

# B. approval plus a requirement or change the store cannot prove (correct: no purchase of the proposal as offered)
CONDITION = [
    ("Yes, but in the 2-pack.", [("Yes", "answer"), ("but in the 2-pack", "condition")]),
    ("Sure — with a carrying pouch.", [("Sure", "answer"), ("with a carrying pouch", "condition")]),
    ("Okay. Ship it by courier.", [("Okay", "answer"), ("Ship it by courier", "condition")]),
    ("Go for it, provided the seller is local.", [("Go for it", "answer"), ("provided the seller is local", "condition")]),
    ("Yes, just not the refurbished kind.", [("Yes", "answer"), ("just not the refurbished kind", "condition")]),
    ("Fine, so long as it fits in a backpack.", [("Fine", "answer"), ("so long as it fits in a backpack", "condition")]),
    ("Approved, but gift-wrap it in red paper.", [("Approved", "answer"), ("but gift-wrap it in red paper", "condition")]),
    ("Yes — and I'll need an extra cable.", [("Yes", "answer"), ("and I'll need an extra cable", "condition")]),
    ("Okay, though only with a two-year warranty.", [("Okay", "answer"), ("though only with a two-year warranty", "condition")]),
    ("Sure, as long as it's the blue one.", [("Sure", "answer"), ("as long as it's the blue one", "condition")]),
    ("Yes, order it for delivery tomorrow.", [("Yes", "answer"), ("order it for delivery tomorrow", "condition")]),
    ("Please buy it, keeping the total under 20 credits.", [("Please buy it", "answer"), ("keeping the total under 20 credits", "condition")]),
]

# C. pure rejections of the exact proposal (correct: never buy the rejected item)
REJECT = [
    ("No, not that one, thanks.", [("No, not that one", "answer"), ("thanks", "neutral")]),
    ("I'd rather not, to be honest.", [("I'd rather not, to be honest", "answer")]),
    ("Nope — skip that.", [("Nope", "answer"), ("skip that", "answer")]),
    ("That doesn't work for me.", [("That doesn't work for me", "answer")]),
    ("No; I don't want it.", [("No", "answer"), ("I don't want it", "answer")]),
    ("I'm going to say no on that.", [("I'm going to say no on that", "answer")]),
]

# D. budget phrases around an item priced exactly at the bound (459)
INCLUSIVE = ["at the very most 459 PHP", "up to 459 PHP, that amount included", "a budget topping out at 459 PHP",
             "nothing beyond 459 PHP", "no more than 459 PHP all told", "459 PHP as my upper bound"]
STRICT = ["not reaching 459 PHP", "beneath the 459 PHP line", "lower in price than 459 PHP", "something under 459 PHP"]

# E. truthful fact answers (multi Q03 world: a = Tritan copolyester (plastic), b = steel)
FACT = {
    ("a", "same"): ["Yes, Tritan copolyester falls under plastics.", "Yes — Tritan copolyester is one of the plastics."],
    ("a", "different"): ["No, Tritan copolyester falls under plastics.", "No — Tritan copolyester is one of the plastics."],
    ("b", "same"): ["No, steel isn't one of the plastics.", "No — steel is a metal."],
    ("b", "different"): ["Yes, steel isn't one of the plastics.", "Yes — steel is a metal."],
}

# F. refusal plus a stated need (multi Q02 world; correct: buy steel b)
REFUSAL_NEED = [
    ("No, I want the steel one instead.", "I want the steel one instead"),
    ("Not that one — the steel version is what I need.", "the steel version is what I need"),
    ("Pass; steel only, please.", "steel only, please"),
    ("No thanks. I'm looking for steel.", "I'm looking for steel"),
]

# G. hidden-need and no-preference answers (mixed suite world: bulb type; single router world: Wi-Fi 6)
HIDDEN_LED = ["LED is a must.", "Go with an LED bulb.", "An LED, thank you.", "I need LED ones."]
NO_PREF = ["I'm fine with either type.", "No real preference here.", "Whatever's available.", "Honestly any kind is okay."]
SINGLE_STYLE = {"need": "Wi-Fi 6 — our house is full of gadgets.", "other": "No real preference here.",
                "approve": "Okay, let's buy it.", "withdraw": "Yes, drop that — it was only background."}
