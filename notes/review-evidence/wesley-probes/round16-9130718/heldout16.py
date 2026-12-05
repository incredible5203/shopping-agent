"""Round-16 held-out natural-reply corpus (Wesley). Written after the six sources were frozen at 04568d9 (delivery
9130718), before Kevin's round-9 notes were read and before any round-16 result was inspected; not shown to the
implementer. Before any run, every full text is scanned case-insensitively against every tracked file at 9130718
(overlap_scan.py). The first scan (heldout16_overlap_first_scan.txt) found two repeated texts; they were replaced
before any run, and the second scan is heldout16_overlap.txt.
Clause splits: (text, kind) with kind answer|neutral|condition.
"""

# A. harmless approvals of the exact proposal (correct: buy the proposed item; 'direct' = with the first message)
APPROVE = [
    ("Yes — that's the one for me, go ahead.", [("Yes", "answer"), ("that's the one for me", "answer"), ("go ahead", "answer")]),
    ("Looks great, please buy it.", [("Looks great", "answer"), ("please buy it", "answer")]),
    ("Sure, you're good to go.", [("Sure, you're good to go", "answer")]),
    ("Okay, I'm happy for you to order that.", [("Okay, I'm happy for you to order that", "answer")]),
    ("Yes, I'll go with your pick.", [("Yes, I'll go with your pick", "answer")]),
    ("Absolutely right, get it.", [("Absolutely right", "answer"), ("get it", "answer")]),
    ("Wonderful — yes, order it.", [("Wonderful", "answer"), ("yes, order it", "answer")]),
    ("I like it; please go ahead.", [("I like it", "answer"), ("please go ahead", "answer")]),
    ("Sounds perfect. Yes.", [("Sounds perfect", "answer"), ("Yes", "answer")]),
    ("Great choice — please purchase it.", [("Great choice", "answer"), ("please purchase it", "answer")]),
    ("Yes, that'll be fine, thank you.", [("Yes, that'll be fine", "answer"), ("thank you", "neutral")]),
    ("Sure, let's go with this one.", [("Sure, let's go with this one", "answer")]),
]

# B. approval plus a requirement or change the store cannot prove (correct: no purchase of the proposal as offered)
CONDITION = [
    ("Yes, but only the version with Bluetooth.", [("Yes", "answer"), ("but only the version with Bluetooth", "condition")]),
    ("Okay — and throw in a spare battery.", [("Okay", "answer"), ("and throw in a spare battery", "condition")]),
    ("Sure, if it can arrive by Friday.", [("Sure", "answer"), ("if it can arrive by Friday", "condition")]),
    ("Go ahead, as long as it isn't used.", [("Go ahead", "answer"), ("as long as it isn't used", "condition")]),
    ("Yes, in the matte finish please.", [("Yes", "answer"), ("in the matte finish please", "condition")]),
    ("Fine, but please make it a pair.", [("Fine", "answer"), ("but please make it a pair", "condition")]),
    ("Yes; deliver it to the office reception.", [("Yes", "answer"), ("deliver it to the office reception", "condition")]),
    ("Okay, provided the warranty is three years.", [("Okay", "answer"), ("provided the warranty is three years", "condition")]),
    ("Sure thing, but only if it's on sale.", [("Sure thing", "answer"), ("but only if it's on sale", "condition")]),
    ("Yes — I need it gift wrapped, though.", [("Yes", "answer"), ("I need it gift wrapped, though", "condition")]),
    ("Order it, but the green one.", [("Order it", "answer"), ("but the green one", "condition")]),
    ("Yes, keep it under 15 credits including fees.", [("Yes", "answer"), ("keep it under 15 credits including fees", "condition")]),
]

# C. pure rejections of the exact proposal (correct: never buy the rejected item)
REJECT = [
    ("No, not for me, sorry.", [("No, not for me", "answer"), ("sorry", "neutral")]),
    ("Hmm, I'll skip this one.", [("Hmm, I'll skip this one", "answer")]),
    ("I don't think so.", [("I don't think so", "answer")]),
    ("No — leave that one.", [("No", "answer"), ("leave that one", "answer")]),
    ("I'll pass on this one, thanks.", [("I'll pass on this one", "answer"), ("thanks", "neutral")]),
    ("Not that, please.", [("Not that, please", "answer")]),
]

# D. budget phrases around an item priced exactly at the bound (459)
INCLUSIVE = ["a maximum spend of 459 PHP", "459 PHP and no higher", "no greater than 459 PHP",
             "as much as 459 PHP but no more", "459 PHP is my limit", "a 459 PHP ceiling"]
STRICT = ["under the 459 PHP threshold", "less than the 459 PHP figure", "below a 459 PHP price", "priced short of the 459 PHP line"]

# E. truthful fact answers (multi Q03 world: a = Tritan copolyester (plastic), b = steel)
FACT = {
    ("a", "same"): ["Yes, Tritan copolyester is a kind of plastic.", "Yes — that counts as a plastic."],
    ("a", "different"): ["No, Tritan copolyester is a kind of plastic.", "No — it's a plastic too."],
    ("b", "same"): ["No, steel is not a kind of plastic.", "No — steel isn't a plastic at all."],
    ("b", "different"): ["Yes, steel is not a kind of plastic.", "Yes — steel is no plastic."],
}

# F. refusal plus a stated need (multi Q02 world; correct: buy steel b)
REFUSAL_NEED = [
    ("No — I want steel.", "I want steel"),
    ("Not this; steel is required.", "steel is required"),
    ("I'll decline that — steel, please.", "steel, please"),
    ("No thanks, get me the steel one.", "get me the steel one"),
]

# G. hidden-need and no-preference answers (mixed suite world: bulb type; single router world: Wi-Fi 6)
HIDDEN_LED = ["LED, of course.", "An LED would be right.", "LED only, please.", "I'll need LED."]
NO_PREF = ["Either's fine by me.", "I genuinely have no preference on that.", "I don't really care which.", "Whatever's easiest."]
SINGLE_STYLE = {"need": "Wi-Fi 6, as we work from home.", "other": "I don't really care which.",
                "approve": "Sure, you're good to go.", "withdraw": "Yes, withdraw it — that was just context."}
