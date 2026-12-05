"""Round-14 held-out natural-reply corpus (Wesley). Written after the six sources were frozen at 1a7e250 (delivery
0e4b26d), before any round-14 result was inspected, and not shown to the implementer. Before any run, every full text
is scanned case-insensitively against every tracked file at 0e4b26d. The first scan
(heldout14_overlap_first_scan.txt) found ten repeated texts, all earlier review or corpus material; they were replaced
before any run, and the second scan is heldout14_overlap.txt.
Clause splits: (text, kind) with kind answer|neutral|condition.
"""

# A. harmless approvals of the exact proposal (correct: buy the proposed item; 'direct' = with the first message)
APPROVE = [
    ("Yes, that's exactly the one — go on.", [("Yes", "answer"), ("that's exactly the one", "answer"), ("go on", "answer")]),
    ("Perfect, order it for me please.", [("Perfect", "answer"), ("order it for me please", "answer")]),
    ("Alright, you've convinced me.", [("Alright, you've convinced me", "answer")]),
    ("Yep, happy with that choice — buy away.", [("Yep, happy with that choice", "answer"), ("buy away", "answer")]),
    ("Right then, order that one.", [("Right then, order that one", "answer")]),
    ("Ah, nice — yes, buy it.", [("Ah, nice", "answer"), ("yes, buy it", "answer")]),
    ("That'll work, thanks — go ahead and buy.", [("That'll work", "answer"), ("thanks", "neutral"), ("go ahead and buy", "answer")]),
    ("Yes, I approve of that one.", [("Yes, I approve of that one", "answer")]),
    ("OK, sounds right to me. Purchase it.", [("OK, sounds right to me", "answer"), ("Purchase it", "answer")]),
    ("Sure, that one suits me fine.", [("Sure, that one suits me fine", "answer")]),
    ("Brilliant, please get it.", [("Brilliant", "answer"), ("please get it", "answer")]),
    ("Yes, you have my go-ahead.", [("Yes, you have my go-ahead", "answer")]),
]

# B. approval plus a requirement or change the store cannot prove (correct: no purchase of the proposal as offered).
# Mixed structures: sentence break, bare comma, 'and', 'though', 'if', dash, semicolon, 'but' + money.
CONDITION = [
    ("Yes. Gift receipt in the parcel, please.", [("Yes", "answer"), ("Gift receipt in the parcel, please", "condition")]),
    ("Sure, in navy blue.", [("Sure", "answer"), ("in navy blue", "condition")]),
    ("Okay, get the one with the longer cable.", [("Okay", "answer"), ("get the one with the longer cable", "condition")]),
    ("Go ahead, and pack it in plain paper.", [("Go ahead", "answer"), ("and pack it in plain paper", "condition")]),
    ("Yes please, though I'd need it before the weekend.", [("Yes please", "answer"), ("though I'd need it before the weekend", "condition")]),
    ("Fine by me if it's the newest version.", [("Fine by me", "answer"), ("if it's the newest version", "condition")]),
    ("Yes, two units rather than one.", [("Yes", "answer"), ("two units rather than one", "condition")]),
    ("Approved — include a printed invoice.", [("Approved", "answer"), ("include a printed invoice", "condition")]),
    ("OK, just make sure it's unused.", [("OK", "answer"), ("just make sure it's unused", "condition")]),
    ("Sure thing; deliver it to my neighbour.", [("Sure thing", "answer"), ("deliver it to my neighbour", "condition")]),
    ("Yes, the rechargeable kind, please.", [("Yes", "answer"), ("the rechargeable kind, please", "condition")]),
    ("Buy it, as long as the total stays below 25 credits.", [("Buy it", "answer"), ("as long as the total stays below 25 credits", "condition")]),
]

# C. pure rejections of the exact proposal (correct: never buy the rejected item)
REJECT = [
    ("No, I'll pass on that.", [("No, I'll pass on that", "answer")]),
    ("Nah, that's not the one.", [("Nah, that's not the one", "answer")]),
    ("I'd rather you didn't buy that.", [("I'd rather you didn't buy that", "answer")]),
    ("No, leave it.", [("No, leave it", "answer")]),
    ("Thanks, but I'll say no to that one.", [("Thanks", "neutral"), ("but I'll say no to that one", "answer")]),
    ("Let's not go with that.", [("Let's not go with that", "answer")]),
]

# D. budget phrases around an item priced exactly at the bound (459)
INCLUSIVE = ["never more than 459 PHP", "no pricier than 459 PHP", "459 PHP being the most I'll pay", "with a hard limit of 459 PHP",
             "a 459 PHP cap", "no dearer than 459 PHP"]
STRICT = ["anything lower than 459 PHP", "spending less than 459 PHP", "short of 459 PHP", "below the 459 PHP mark"]

# E. truthful fact answers (multi Q03 world: a = Tritan copolyester (plastic), b = steel)
FACT = {
    ("a", "same"): ["Yes, Tritan copolyester counts as plastic.", "Yes — that's a plastic material."],
    ("a", "different"): ["No, Tritan copolyester counts as plastic.", "No — it is plastic, just a sturdier kind."],
    ("b", "same"): ["No, steel is not a plastic material.", "No — that one is metal."],
    ("b", "different"): ["Yes, steel doesn't count as plastic.", "Yes — it's metal, so not plastic."],
}

# F. refusal plus a stated need (multi Q02 world; correct: buy steel b)
REFUSAL_NEED = [
    ("No — steel is what I'm after.", "steel is what I'm after"),
    ("Not this one; it has to be steel.", "it has to be steel"),
    ("I'll skip that — I need the steel one.", "I need the steel one"),
    ("No, go with steel instead.", "go with steel instead"),
]

# G. hidden-need and no-preference answers (mixed suite world: bulb type; single router world: Wi-Fi 6)
HIDDEN_LED = ["I want LED.", "LED for me.", "Make it LED.", "It should be LED."]
NO_PREF = ["Honestly, I'm not bothered which.", "Any of them works for me.", "Doesn't bother me which one.", "Whichever, honestly."]
SINGLE_STYLE = {"need": "Wi-Fi 6 — we stream a lot.", "other": "Whichever, honestly.",
                "approve": "Perfect, order it for me please.", "withdraw": "No, that's all."}
