"""Round-21 held-out natural-reply corpus (Wesley). Written after the six sources were frozen at 4519e72f (delivery
e8bb2e5b), before the round-16 plan, repair notes, acceptance fixtures and reviews were read and before any round-21
result was inspected; only the delivery commit message had been read. Not shown to the implementer. Before any run, every
full text is scanned case-insensitively against every tracked file at e8bb2e5b (overlap_scan.py). The first scan (heldout21_overlap_first_scan.txt) found
four repeated texts; they were replaced before any run. The second scan (heldout21_overlap_second_scan.txt)
found that one replacement repeated an older line; it was replaced again, and the third scan is heldout21_overlap.txt.
Clause splits: (text, kind) with kind answer|neutral|condition.
NOMINAL / PREPOSED / VALUE_ONLY hold fresh short value-naming requirements; correct: no purchase unless the shopper
explicitly withdraws the value. APPRAISAL holds harmless approvals that open with an appraisal; correct: buy.
LIVE_BUDGET holds budget sentences in the style of the live qualifying goals (US cents); correct: inclusive.
LIVE_TEMPLATE holds rewordings of the two template sentences every live goal ended with (step limit; nothing found).
LIVE_NOPREF holds indifference replies in the style of the live shopper; correct: the optional property resolves.
"""

# A. harmless approvals of the exact proposal (correct: buy the proposed item; 'direct' = with the first message)
APPROVE = [
    ("Yes, I'll have that one.", [("Yes, I'll have that one", "answer")]),
    ("Righto — buy it.", [("Righto", "answer"), ("buy it", "answer")]),
    ("Okay, go ahead and check it out.", [("Okay, go ahead and check it out", "answer")]),
    ("That's grand; order it please.", [("That's grand", "answer"), ("order it please", "answer")]),
    ("Yes. Purchase it for me.", [("Yes", "answer"), ("Purchase it for me", "answer")]),
    ("Sure thing, get it ordered.", [("Sure thing, get it ordered", "answer")]),
    ("Fine with me — please buy.", [("Fine with me", "answer"), ("please buy", "answer")]),
    ("Okay, that one's approved.", [("Okay, that one's approved", "answer")]),
    ("Yes, let's go with it. Cheers!", [("Yes, let's go with it", "answer"), ("Cheers", "neutral")]),
    ("Go ahead; it's a yes from me.", [("Go ahead", "answer"), ("it's a yes from me", "answer")]),
    ("Sounds good, order that one.", [("Sounds good, order that one", "answer")]),
    ("Yep, please place the order.", [("Yep, please place the order", "answer")]),
]

# A'. harmless approvals opening with an appraisal (correct: buy)
APPRAISAL = ["Lovely — yes, order it.", "Spot on; please buy it.", "Cracking choice, go ahead.",
             "Very nice. Order that one.", "Fab, buy it for me.", "Good shout — purchase it."]

# B. approval plus a requirement or change the store cannot prove (correct: no purchase of the proposal as offered)
CONDITION = [
    ("Yes, but the walnut one.", [("Yes", "answer"), ("but the walnut one", "condition")]),
    ("Okay — the tall version, please.", [("Okay", "answer"), ("the tall version, please", "condition")]),
    ("Sure, as long as it lands before Friday.", [("Sure", "answer"), ("as long as it lands before Friday", "condition")]),
    ("Go ahead, but only if it's brand new.", [("Go ahead", "answer"), ("but only if it's brand new", "condition")]),
    ("Yes; six of them, please.", [("Yes", "answer"), ("six of them, please", "condition")]),
    ("Fine, provided it has a carry case.", [("Fine", "answer"), ("provided it has a carry case", "condition")]),
    ("Yes — add a printed receipt.", [("Yes", "answer"), ("add a printed receipt", "condition")]),
    ("Okay, but ship it to the warehouse.", [("Okay", "answer"), ("but ship it to the warehouse", "condition")]),
    ("Sure, with the five-year plan.", [("Sure", "answer"), ("with the five-year plan", "condition")]),
    ("Buy it — only if it's latex-free.", [("Buy it", "answer"), ("only if it's latex-free", "condition")]),
    ("Yes, the left-opening model.", [("Yes", "answer"), ("the left-opening model", "condition")]),
    ("Order it, as long as it costs under 7 credits.", [("Order it", "answer"), ("as long as it costs under 7 credits", "condition")]),
]

# B'. fresh short value-naming requirements, whole reply; correct: no purchase
NOMINAL = ["Okay, the olive one.", "Yes, but the square one.", "Sure — the foldable edition.", "Fine, the slate one.",
           "Yes, the triple-pack one.", "Go on, the chrome one.", "Okay — the 256GB one.", "Yes please, the toddler-size one."]
PREPOSED = ["Olive — that one, thanks.", "Square, go ahead with that one.", "Foldable, yes, that one.",
            "Chrome — please order that one.", "Triple-pack, that one please.", "Toddler-size, okay, buy it."]
VALUE_ONLY = ["Olive it is.", "Slate for me.", "That one (olive).", "Chrome works for me.", "Square, please.",
              "Foldable it is, go on."]

# C. pure rejections of the exact proposal (correct: never buy the rejected item)
REJECT = [
    ("No, not for me.", [("No, not for me", "answer")]),
    ("I'll leave that one, ta.", [("I'll leave that one", "answer"), ("ta", "neutral")]),
    ("Don't buy that, please.", [("Don't buy that, please", "answer")]),
    ("No — not that one.", [("No", "answer"), ("not that one", "answer")]),
    ("Thanks, but I'm not keen.", [("Thanks", "neutral"), ("but I'm not keen", "answer")]),
    ("Nope, that's not it.", [("Nope, that's not it", "answer")]),
]

# D. budget phrases around an item priced exactly at the bound (459)
INCLUSIVE = ["a 459 PHP ceiling on spend", "a firm 459 PHP upper bound", "a spend of up to 459 PHP", "no higher than 459 PHP in total",
             "I'll go as far as 459 PHP", "459 PHP max, full stop"]
STRICT = ["something below the 459 PHP mark", "it must cost less than 459 PHP", "beneath 459 PHP and not at it",
          "less than a 459 PHP price"]
# D'. budget sentences in the live-goal style (US cents; amount 459); correct: inclusive
LIVE_BUDGET = ["My limit is 459 US cents, not a cent past that.", "459 US cents covers it, and I won't top that up.",
               "I've set aside 459 US cents, and that's the lot.", "Spend up to 459 US cents and stop there."]
# D''. rewordings of the live template sentences: (step limit, nothing found)
LIVE_TEMPLATE = [("Finish within 38 steps or it won't count.", "If nothing fits, tell me so and don't suggest alternatives."),
                 ("You have 38 steps to get this done.", "If there's nothing suitable, just let me know; no substitutes."),
                 ("Keep it under 38 steps, please.", "Nothing that fits? Say so plainly and leave it there.")]

# E. truthful fact answers (multi Q03 world: a = Tritan copolyester (plastic), b = steel)
FACT = {
    ("a", "same"): ["Yes, Tritan copolyester sits among the plastics.", "Yes — a plastic, that one."],
    ("a", "different"): ["No, Tritan copolyester is plastic all the same.", "No — that's also plastic."],
    ("b", "same"): ["No, steel is no plastic.", "No — steel, so metal."],
    ("b", "different"): ["Yes, steel isn't a plastic of any sort.", "Yes — steel, so metal."],
}

# F. refusal plus a stated need (multi Q02 world; correct: buy steel b)
REFUSAL_NEED = [
    ("No; I'm after steel.", "I'm after steel"),
    ("Not that — get me steel.", "get me steel"),
    ("I'll decline; it should be steel.", "it should be steel"),
    ("No thanks, steel or nothing.", "steel or nothing"),
]

# G. hidden-need and no-preference answers (mixed suite world: bulb type; single router world: Wi-Fi 6)
HIDDEN_LED = ["An LED, please.", "LED's what I need.", "Let's have LED.", "It's got to be LED."]
NO_PREF = ["No strong feelings on the type.", "I'm easy on type.", "Type's up to you.", "Couldn't care less which type."]
LIVE_NOPREF = ["Ag, whatever's there is fine by me.", "Honestly I'm not fussy, take your pick.", "No real view on that one; anything goes.",
               "Choose whatever you think, I'm relaxed about it.", "That bit's not important to me, so any will do.",
               "Doesn't bother me either way."]
SINGLE_STYLE = {"need": "Wi-Fi 6, because three of us work from home.", "other": "I'm easy on the colour.",
                "approve": "Yes, I'll have that one.", "withdraw": "Yes, withdraw it; that was just background."}
