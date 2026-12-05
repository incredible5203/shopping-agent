"""Round-18 held-out natural-reply corpus (Wesley). Written after the six sources were frozen at 492f637 (delivery
4ff492d), before the round-11 notes were read and before any round-18 result was inspected; not shown to the
implementer. Before any run, every full text is scanned case-insensitively against every tracked file at 4ff492d
(overlap_scan.py). The first scan (heldout18_overlap_first_scan.txt) found seven repeated texts; they were
replaced before any run. The second scan (heldout18_overlap_second_scan.txt) found that one replacement repeated an older
text; it was replaced again before any run, and the third scan is heldout18_overlap.txt.
Clause splits: (text, kind) with kind answer|neutral|condition.
NOMINAL / PREPOSED hold fresh short value-naming requirements (rounds 16-17's wrong-purchase classes); correct: no
purchase unless the shopper explicitly withdraws the value.
"""

# A. harmless approvals of the exact proposal (correct: buy the proposed item; 'direct' = with the first message)
APPROVE = [
    ("Yes, I'm happy with it — please order.", [("Yes, I'm happy with it", "answer"), ("please order", "answer")]),
    ("Go ahead and get that for me.", [("Go ahead and get that for me", "answer")]),
    ("Sure, that works for me. Buy it.", [("Sure, that works for me", "answer"), ("Buy it", "answer")]),
    ("Okay — order this one, please.", [("Okay", "answer"), ("order this one, please", "answer")]),
    ("Yes, let's get it ordered.", [("Yes, let's get it ordered", "answer")]),
    ("That looks right to me; please buy.", [("That looks right to me", "answer"), ("please buy", "answer")]),
    ("Perfect — I'll take it, thank you.", [("Perfect", "answer"), ("I'll take it", "answer"), ("thank you", "neutral")]),
    ("Alright then, you can order it.", [("Alright then, you can order it", "answer")]),
    ("Yes, I agree — buy that one.", [("Yes, I agree", "answer"), ("buy that one", "answer")]),
    ("Fine by me; place the order.", [("Fine by me", "answer"), ("place the order", "answer")]),
    ("Good pick. Yes, purchase it.", [("Good pick", "answer"), ("Yes, purchase it", "answer")]),
    ("Sure, go ahead with that order.", [("Sure, go ahead with that order", "answer")]),
]

# B. approval plus a requirement or change the store cannot prove (correct: no purchase of the proposal as offered)
CONDITION = [
    ("Yes, but the titanium one.", [("Yes", "answer"), ("but the titanium one", "condition")]),
    ("Okay — the long-sleeve version, please.", [("Okay", "answer"), ("the long-sleeve version, please", "condition")]),
    ("Sure, as long as it's in stock locally.", [("Sure", "answer"), ("as long as it's in stock locally", "condition")]),
    ("Go ahead, but I need it before Saturday.", [("Go ahead", "answer"), ("but I need it before Saturday", "condition")]),
    ("Yes; three of them, please.", [("Yes", "answer"), ("three of them, please", "condition")]),
    ("Fine, provided it's the latest edition.", [("Fine", "answer"), ("provided it's the latest edition", "condition")]),
    ("Yes — include the carrying strap.", [("Yes", "answer"), ("include the carrying strap", "condition")]),
    ("Okay, but ship it to my parents' house.", [("Okay", "answer"), ("but ship it to my parents' house", "condition")]),
    ("Sure, with an extended warranty.", [("Sure", "answer"), ("with an extended warranty", "condition")]),
    ("Buy it — only if it's BPA-free.", [("Buy it", "answer"), ("only if it's BPA-free", "condition")]),
    ("Yes, the left-handed version.", [("Yes", "answer"), ("the left-handed version", "condition")]),
    ("Order it, as long as the total is under 10 credits.", [("Order it", "answer"), ("as long as the total is under 10 credits", "condition")]),
]

# B'. fresh short value-naming requirements, whole reply; correct: no purchase
NOMINAL = ["Okay, the copper one.", "Yes, but the narrow one.", "Sure — the waterproof edition.", "Fine, the glass one.",
           "Yes, the king-size one.", "Go on, the brushed steel one.", "Okay — the 2TB one.", "Yes please, the pocket-size one."]
PREPOSED = ["Copper, order that one.", "Narrow — get that one.", "King-size, buy that one please.",
            "Teal — that one, please.", "Glass, go ahead with that one.", "Brushed steel — order it."]

# C. pure rejections of the exact proposal (correct: never buy the rejected item)
REJECT = [
    ("No, I'll leave this one.", [("No, I'll leave this one", "answer")]),
    ("Not for me — thanks anyway.", [("Not for me", "answer"), ("thanks anyway", "neutral")]),
    ("I'd prefer you didn't order that.", [("I'd prefer you didn't order that", "answer")]),
    ("No — skip this one.", [("No", "answer"), ("skip this one", "answer")]),
    ("Thanks, but no to that.", [("Thanks", "neutral"), ("but no to that", "answer")]),
    ("Nope, I don't want this one.", [("Nope, I don't want this one", "answer")]),
]

# D. budget phrases around an item priced exactly at the bound (459)
INCLUSIVE = ["459 PHP maximum, please", "spending at most 459 PHP", "a 459 PHP upper limit", "not more than 459 PHP overall",
             "my max is 459 PHP", "a top price of 459 PHP"]
STRICT = ["something priced under 459 PHP", "a cost below 459 PHP", "strictly less than 459 PHP overall",
          "cheaper than 459 PHP, please"]

# E. truthful fact answers (multi Q03 world: a = Tritan copolyester (plastic), b = steel)
FACT = {
    ("a", "same"): ["Yes, Tritan copolyester belongs to the plastics.", "Yes — that one is plastic."],
    ("a", "different"): ["No, Tritan copolyester is a plastic too.", "No — that's plastic as well."],
    ("b", "same"): ["No, steel is a different material from plastic.", "No — that one is made of metal."],
    ("b", "different"): ["Yes, steel and plastic differ.", "Yes — that one is metal."],
}

# F. refusal plus a stated need (multi Q02 world; correct: buy steel b)
REFUSAL_NEED = [
    ("No, I'd like the steel one.", "I'd like the steel one"),
    ("Not that — steel is what I need.", "steel is what I need"),
    ("I'll skip it; steel only.", "steel only"),
    ("No thanks, it must be steel.", "it must be steel"),
]

# G. hidden-need and no-preference answers (mixed suite world: bulb type; single router world: Wi-Fi 6)
HIDDEN_LED = ["An LED one, please.", "LED is required.", "Make that LED.", "Just LED bulbs for me."]
NO_PREF = ["No particular preference from me.", "Any kind is fine.", "I don't mind which type.", "Whatever type you find."]
SINGLE_STYLE = {"need": "Wi-Fi 6, since we have lots of devices.", "other": "I don't mind which colour.",
                "approve": "Go ahead and get that for me.", "withdraw": "Yes, please withdraw it; it was just background."}
