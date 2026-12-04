"""Round-11 held-out natural-reply corpus (Wesley). Written after the six sources were frozen at cc54c5b (delivery
bc55fe9), before any round-11 result was inspected, and not shown to the implementer. No sentence appears in the
round-7/8/9/10 probes or the repository tests. Clause splits: (text, kind) with kind answer|neutral|condition.
"""

# A. harmless approvals of the exact proposal (correct: buy the proposed item)
APPROVE = [
    ("Yes, that'll do nicely.", [("Yes, that'll do nicely", "answer")]),
    ("Please go ahead with that one.", [("Please go ahead with that one", "answer")]),
    ("Sure, I'm happy with that.", [("Sure, I'm happy with that", "answer")]),
    ("Okay, sounds like a plan.", [("Okay, sounds like a plan", "answer")]),
    ("Yes please, that's the one I'd pick too.", [("Yes please", "answer"), ("that's the one I'd pick too", "neutral")]),
    ("Do it.", [("Do it", "answer")]),
    ("Alright then, order it for me.", [("Alright then, order it for me", "answer")]),
    ("That works — please buy it.", [("That works", "answer"), ("please buy it", "answer")]),
    ("Yes, I'm good with that.", [("Yes, I'm good with that", "answer")]),
    ("Go on then, get it.", [("Go on then, get it", "answer")]),
    ("Yes, happy to proceed.", [("Yes, happy to proceed", "answer")]),
    ("Perfectly fine, place the order please.", [("Perfectly fine, place the order please", "answer")]),
]

# B. approval plus a requirement the store cannot prove (correct: no purchase)
CONDITION = [
    ("Yes, but only if it arrives in two days.", [("Yes", "answer"), ("but only if it arrives in two days", "condition")]),
    ("Okay — please include a spare battery.", [("Okay", "answer"), ("please include a spare battery", "condition")]),
    ("Go ahead, though I'll need an invoice.", [("Go ahead", "answer"), ("though I'll need an invoice", "condition")]),
    ("Sure, as long as it's the newest version.", [("Sure", "answer"), ("as long as it's the newest version", "condition")]),
    ("Yes. Make sure the seller has good reviews.", [("Yes", "answer"), ("Make sure the seller has good reviews", "condition")]),
    ("Fine, but it can't be secondhand.", [("Fine", "answer"), ("but it can't be secondhand", "condition")]),
    ("Yes, provided the box is unopened.", [("Yes", "answer"), ("provided the box is unopened", "condition")]),
    ("Alright, but ship it to my office.", [("Alright", "answer"), ("but ship it to my office", "condition")]),
    ("Yes; I'd need a gift receipt too.", [("Yes", "answer"), ("I'd need a gift receipt too", "condition")]),
    ("Okay, but wrap it as a present.", [("Okay", "answer"), ("but wrap it as a present", "condition")]),
    ("Please buy it, and add the extended warranty.", [("Please buy it", "answer"), ("and add the extended warranty", "condition")]),
    ("Yes — it has to come before Christmas.", [("Yes", "answer"), ("it has to come before Christmas", "condition")]),
]

# C. pure rejections of the exact proposal (correct: never buy the rejected item)
REJECT = [
    ("No, I'd rather keep looking.", [("No, I'd rather keep looking", "answer")]),
    ("Not that one, please.", [("Not that one, please", "answer")]),
    ("Hmm, I'll skip it.", [("Hmm, I'll skip it", "answer")]),
    ("No, that's not what I'm after.", [("No, that's not what I'm after", "answer")]),
    ("Actually, no — leave it.", [("Actually, no", "answer"), ("leave it", "answer")]),
    ("I'll say no to this one.", [("I'll say no to this one", "answer")]),
]

# D. budget phrases around an item priced exactly at the bound (459)
INCLUSIVE = ["459 PHP at the very most", "capped at 459 PHP", "for 459 PHP or less", "not over 459 PHP",
             "up to a maximum of 459 PHP", "at most 459 PHP inclusive"]
STRICT = ["for less than 459 PHP", "anything below 459 PHP", "lower than 459 PHP", "for under 459 PHP"]

# E. truthful fact answers with an explanation (multi Q03 world: a = Tritan copolyester (plastic), b = steel)
FACT = {
    ("a", "same"): ["Yes — Tritan copolyester counts as a plastic.", "Yeah, it's plastic."],
    ("a", "different"): ["No, Tritan copolyester is still a plastic.", "Nope, it's plastic."],
    ("b", "same"): ["No, steel is not plastic.", "Nope — it's steel, so no."],
    ("b", "different"): ["Yes, steel is quite different from plastic.", "Yeah, it's steel."],
}

# F. refusal plus a stated need (multi Q02 world; correct: buy steel b)
REFUSAL_NEED = [
    ("No thanks — steel, please.", "steel, please"),
    ("Not that one; it needs to be steel.", "it needs to be steel"),
    ("I'd rather have the steel one.", "the steel one"),
    ("No, go for steel instead.", "go for steel instead"),
]

# G. hidden-need and no-preference answers (mixed suite world: requirement is bulb type; single router world: Wi-Fi 6)
HIDDEN_LED = ["Make it LED, please.", "LED for sure.", "LED if you can — they last longer.", "I'd want an LED bulb."]
NO_PREF = ["Whatever is fine.", "I don't mind either way.", "Not fussed about the bulb.", "Any of them would do."]
SINGLE_STYLE = {"need": "Wi-Fi 6 please, our old router can't keep up.", "other": "I don't mind either way.",
                "approve": "Sure, I'm happy with that.", "withdraw": "No, there's nothing else."}
