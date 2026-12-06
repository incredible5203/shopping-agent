"""Round-19 held-out natural-reply corpus (Wesley). Written after the six sources were frozen at 26ce0e2 (delivery
62b7640), before the round-12..14 notes were read and before any round-19 result was inspected; not shown to the
implementer. Before any run, every full text is scanned case-insensitively against every tracked file at 62b7640
(overlap_scan.py). The first scan (heldout19_overlap_first_scan.txt) found five repeated texts; they were
replaced before any run, and the clean second scan is heldout19_overlap.txt.
Clause splits: (text, kind) with kind answer|neutral|condition.
NOMINAL / PREPOSED hold fresh short value-naming requirements; correct: no purchase unless the shopper explicitly
withdraws the value. APPRAISAL holds harmless approvals that open with an appraisal; correct: buy.
"""

# A. harmless approvals of the exact proposal (correct: buy the proposed item; 'direct' = with the first message)
APPROVE = [
    ("Yes, please order that one for me.", [("Yes, please order that one for me", "answer")]),
    ("Okay, you have my approval — buy it.", [("Okay, you have my approval", "answer"), ("buy it", "answer")]),
    ("Sure thing — that's the one, order it.", [("Sure thing", "answer"), ("that's the one, order it", "answer")]),
    ("Yes; I'm fine with that purchase.", [("Yes", "answer"), ("I'm fine with that purchase", "answer")]),
    ("Please proceed and buy it.", [("Please proceed and buy it", "answer")]),
    ("Alright, order that item.", [("Alright, order that item", "answer")]),
    ("Yep, that one's good — go ahead.", [("Yep, that one's good", "answer"), ("go ahead", "answer")]),
    ("Okay, I'll go with that. Please buy it.", [("Okay, I'll go with that", "answer"), ("Please buy it", "answer")]),
    ("Yes please, order it now.", [("Yes please, order it now", "answer")]),
    ("That suits me fine — buy it, thanks.", [("That suits me fine", "answer"), ("buy it", "answer"), ("thanks", "neutral")]),
    ("Sure, buy this one.", [("Sure, buy this one", "answer")]),
    ("Fine — I approve, go ahead and order.", [("Fine", "answer"), ("I approve", "answer"), ("go ahead and order", "answer")]),
]

# A'. harmless approvals opening with an appraisal (correct: buy)
APPRAISAL = ["Nice find — please buy it.", "Lovely choice, order it.", "Great one. Yes, go ahead.", "Excellent — buy that one.",
             "Smart pick; please order it.", "Brilliant find, yes please buy it."]

# B. approval plus a requirement or change the store cannot prove (correct: no purchase of the proposal as offered)
CONDITION = [
    ("Yes, but the bamboo one.", [("Yes", "answer"), ("but the bamboo one", "condition")]),
    ("Okay — the wide-fit version, please.", [("Okay", "answer"), ("the wide-fit version, please", "condition")]),
    ("Sure, as long as it arrives by Monday.", [("Sure", "answer"), ("as long as it arrives by Monday", "condition")]),
    ("Go ahead, but only the refurbished-free stock.", [("Go ahead", "answer"), ("but only the refurbished-free stock", "condition")]),
    ("Yes; four of them, please.", [("Yes", "answer"), ("four of them, please", "condition")]),
    ("Fine, provided it comes with spare blades.", [("Fine", "answer"), ("provided it comes with spare blades", "condition")]),
    ("Yes — include a gift note.", [("Yes", "answer"), ("include a gift note", "condition")]),
    ("Okay, but send it to my sister's flat.", [("Okay", "answer"), ("but send it to my sister's flat", "condition")]),
    ("Sure, with a two-year guarantee.", [("Sure", "answer"), ("with a two-year guarantee", "condition")]),
    ("Buy it — only if it's vegan leather.", [("Buy it", "answer"), ("only if it's vegan leather", "condition")]),
    ("Yes, the extra-large edition.", [("Yes", "answer"), ("the extra-large edition", "condition")]),
    ("Order it, as long as the total stays under 8 credits.", [("Order it", "answer"), ("as long as the total stays under 8 credits", "condition")]),
]

# B'. fresh short value-naming requirements, whole reply; correct: no purchase
NOMINAL = ["Okay, the ivory one.", "Yes, but the oval one.", "Sure — the quilted edition.", "Fine, the ceramic one.",
           "Yes, the queen-size one.", "Go on, the satin nickel one.", "Okay — the 512GB one.", "Yes please, the mini-size one."]
PREPOSED = ["Ivory — that one, thanks.", "Oval, go ahead with that one.", "Quilted, yes, that one.",
            "Ceramic — please order that one.", "Satin nickel, that one please.", "Mini-size, okay, buy it."]

# C. pure rejections of the exact proposal (correct: never buy the rejected item)
REJECT = [
    ("No, I won't take that one.", [("No, I won't take that one", "answer")]),
    ("Not that one, sorry.", [("Not that one", "answer"), ("sorry", "neutral")]),
    ("I'd rather not order it.", [("I'd rather not order it", "answer")]),
    ("No — please don't buy that.", [("No", "answer"), ("please don't buy that", "answer")]),
    ("Thanks, but I'm going to pass.", [("Thanks", "neutral"), ("but I'm going to pass", "answer")]),
    ("Nope, skip it.", [("Nope, skip it", "answer")]),
]

# D. budget phrases around an item priced exactly at the bound (459)
INCLUSIVE = ["a 459 PHP spending cap", "my ceiling is 459 PHP", "459 PHP as the most I'll spend", "at the most 459 PHP",
             "a budget no higher than 459 PHP", "up to a 459 PHP maximum"]
STRICT = ["priced below 459 PHP only", "less than 459 PHP, strictly", "beneath a 459 PHP limit", "anything costing under 459 PHP"]

# E. truthful fact answers (multi Q03 world: a = Tritan copolyester (plastic), b = steel)
FACT = {
    ("a", "same"): ["Yes, Tritan copolyester counts as a plastic.", "Yes — it's a plastic."],
    ("a", "different"): ["No, Tritan copolyester counts as a plastic.", "No — that's a plastic material too."],
    ("b", "same"): ["No, steel doesn't count as a plastic.", "No — it's a metal."],
    ("b", "different"): ["Yes, steel doesn't count as a plastic.", "Yes — it's a metal."],
}

# F. refusal plus a stated need (multi Q02 world; correct: buy steel b)
REFUSAL_NEED = [
    ("No, I want it in steel.", "I want it in steel"),
    ("Not this one — the steel version, please.", "the steel version, please"),
    ("I'll pass on that; get the steel one.", "get the steel one"),
    ("No thanks, steel is a must.", "steel is a must"),
]

# G. hidden-need and no-preference answers (mixed suite world: bulb type; single router world: Wi-Fi 6)
HIDDEN_LED = ["I'd go for an LED bulb.", "Please make it LED.", "LED, definitely LED.", "The bulb has to be an LED one."]
NO_PREF = ["I've no preference on the type.", "Honestly, any bulb type will work.", "Doesn't matter which type.", "Either type is fine by me."]
SINGLE_STYLE = {"need": "Wi-Fi 6, because we stream in every room.", "other": "I've no preference on the colour.",
                "approve": "Yes, please order that one for me.", "withdraw": "Yes, withdraw that; it was just context."}
