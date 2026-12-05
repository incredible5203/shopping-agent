"""Round-17 held-out natural-reply corpus (Wesley). Written after the six sources were frozen at 4ad7cb3 (delivery
7a65782), before Kevin's round-10 notes were read and before any round-17 result was inspected; not shown to the
implementer. Before any run, every full text is scanned case-insensitively against every tracked file at 7a65782
(overlap_scan.py). The first scan (heldout17_overlap_first_scan.txt) found one repeated text; it was replaced
before any run, and the second scan is heldout17_overlap.txt.
Clause splits: (text, kind) with kind answer|neutral|condition.
NOMINAL holds fresh short value-naming requirements (round 16's wrong-purchase class); correct: no purchase.
"""

# A. harmless approvals of the exact proposal (correct: buy the proposed item; 'direct' = with the first message)
APPROVE = [
    ("Yes, that one will do nicely — go on and buy it.", [("Yes, that one will do nicely", "answer"), ("go on and buy it", "answer")]),
    ("Okay, please complete the purchase.", [("Okay, please complete the purchase", "answer")]),
    ("Sure, I'm good with this — order it.", [("Sure, I'm good with this", "answer"), ("order it", "answer")]),
    ("Yep, buy that one for me.", [("Yep, buy that one for me", "answer")]),
    ("That's what I was after. Go ahead.", [("That's what I was after", "answer"), ("Go ahead", "answer")]),
    ("Alright, purchase it, thanks.", [("Alright, purchase it", "answer"), ("thanks", "neutral")]),
    ("Yes please — that suits me.", [("Yes please", "answer"), ("that suits me", "answer")]),
    ("Fine, order that one.", [("Fine, order that one", "answer")]),
    ("Okay, I trust you on this one — buy it.", [("Okay, I trust you on this one", "answer"), ("buy it", "answer")]),
    ("Yes, I'm on board. Please proceed.", [("Yes, I'm on board", "answer"), ("Please proceed", "answer")]),
    ("Great, that's sorted then — order it.", [("Great, that's sorted then", "answer"), ("order it", "answer")]),
    ("Sure thing, you can go ahead with that purchase.", [("Sure thing", "answer"), ("you can go ahead with that purchase", "answer")]),
]

# B. approval plus a requirement or change the store cannot prove (correct: no purchase of the proposal as offered)
CONDITION = [
    ("Yes, but the stainless one.", [("Yes", "answer"), ("but the stainless one", "condition")]),
    ("Sure — make it the compact version.", [("Sure", "answer"), ("make it the compact version", "condition")]),
    ("Okay, the cordless model, please.", [("Okay", "answer"), ("the cordless model, please", "condition")]),
    ("Go ahead, but I'd need it by next Tuesday.", [("Go ahead", "answer"), ("but I'd need it by next Tuesday", "condition")]),
    ("Yes, as long as it's dishwasher safe.", [("Yes", "answer"), ("as long as it's dishwasher safe", "condition")]),
    ("Fine — two of those, actually.", [("Fine", "answer"), ("two of those, actually", "condition")]),
    ("Yes; ship it with tracking.", [("Yes", "answer"), ("ship it with tracking", "condition")]),
    ("Okay, though it must come with a manual in Spanish.", [("Okay", "answer"), ("though it must come with a manual in Spanish", "condition")]),
    ("Sure, but the white edition.", [("Sure", "answer"), ("but the white edition", "condition")]),
    ("Buy it, provided the box is unopened.", [("Buy it", "answer"), ("provided the box is unopened", "condition")]),
    ("Yes — add a cleaning kit as well.", [("Yes", "answer"), ("add a cleaning kit as well", "condition")]),
    ("Order it, but keep the total below 12 credits.", [("Order it", "answer"), ("but keep the total below 12 credits", "condition")]),
]

# B'. fresh short value-naming requirements (round 16's class), whole reply; correct: no purchase
NOMINAL = ["Okay, the purple one.", "Yes, but the slim one.", "Sure — the heavy-duty one.", "Fine, the wooden one.",
           "Yes, the XL one.", "Go on, the matte black one.", "Okay — the 64GB one.", "Yes please, the travel-size one."]

# C. pure rejections of the exact proposal (correct: never buy the rejected item)
REJECT = [
    ("No, I'd rather not have that one.", [("No, I'd rather not have that one", "answer")]),
    ("Not this time, thanks.", [("Not this time", "answer"), ("thanks", "neutral")]),
    ("Nah — that's a pass.", [("Nah", "answer"), ("that's a pass", "answer")]),
    ("I'll say no to this.", [("I'll say no to this", "answer")]),
    ("No, don't buy it.", [("No, don't buy it", "answer")]),
    ("Hmm, no, not that one.", [("Hmm, no, not that one", "answer")]),
]

# D. budget phrases around an item priced exactly at the bound (459)
INCLUSIVE = ["459 PHP tops, no more", "a spending limit of 459 PHP", "no more than a 459 PHP outlay",
             "keeping it to 459 PHP or less", "459 PHP being my ceiling", "a cap of 459 PHP"]
STRICT = ["anything strictly cheaper than 459 PHP", "a price lower than 459 PHP", "under 459 PHP, not equal to it",
          "less than 459 PHP in total"]

# E. truthful fact answers (multi Q03 world: a = Tritan copolyester (plastic), b = steel)
FACT = {
    ("a", "same"): ["Yes, Tritan copolyester is plastic, right.", "Yes — that material is a plastic, yes."],
    ("a", "different"): ["No, Tritan copolyester is plastic, so not different.", "No — it is also plastic."],
    ("b", "same"): ["No, steel and plastic aren't the same.", "No — steel is metal, not plastic."],
    ("b", "different"): ["Yes, steel and plastic are different.", "Yes — steel differs from plastic."],
}

# F. refusal plus a stated need (multi Q02 world; correct: buy steel b)
REFUSAL_NEED = [
    ("No, I'm after the steel version.", "I'm after the steel version"),
    ("Not that one — steel, definitely.", "steel, definitely"),
    ("I'll pass; it needs to be steel.", "it needs to be steel"),
    ("No thank you, the steel one instead.", "the steel one instead"),
]

# G. hidden-need and no-preference answers (mixed suite world: bulb type; single router world: Wi-Fi 6)
HIDDEN_LED = ["Go for LED on that one.", "Only LED bulbs.", "It has to be an LED.", "I want an LED type."]
NO_PREF = ["No preference whatsoever.", "Any type is fine with me.", "I'm not fussy about the type.", "Doesn't matter to me at all."]
SINGLE_STYLE = {"need": "Wi-Fi 6, since the kids game online.", "other": "I'm not fussy about the colour.",
                "approve": "Okay, please complete the purchase.", "withdraw": "Yes, withdraw it — that was only background."}
