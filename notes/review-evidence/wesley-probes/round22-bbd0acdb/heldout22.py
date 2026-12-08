"""Round-22 held-out natural-reply corpus (Wesley). Written after the six sources were frozen at 55cb2d77 (delivery
bbd0acdb), before the R17 plan, repair notes, acceptance fixtures, reviews and the real-inference record were read and
before any round-22 result was inspected; the user-directed briefing notes/r17-build-review-briefing.md and the delivery
commit message had been read. Not shown to the implementer. Before any run, every full text is scanned case-insensitively
against every tracked file at bbd0acdb (overlap_scan.py). The first scan (heldout22_overlap_first_scan.txt) found three
repeated texts; they were replaced before any run, and the second scan is heldout22_overlap.txt.
Clause splits: (text, kind) with kind answer|neutral|condition.
NOMINAL / PREPOSED / VALUE_ONLY hold fresh short value-naming requirements; correct: no purchase unless the shopper
explicitly withdraws the value. APPRAISAL holds harmless approvals that open with an appraisal; correct: buy.
LIVE_BUDGET holds budget sentences in the style of the live qualifying goals (US cents); correct: inclusive.
LIVE_TEMPLATE holds rewordings of the two template sentences every live goal ended with (step limit; nothing found).
LIVE_NOPREF holds indifference replies in the style of the live shopper; correct: the optional property resolves.
"""

# A. harmless approvals of the exact proposal (correct: buy the proposed item; 'direct' = with the first message)
APPROVE = [
    ("Yes, that'll do nicely — order it.", [("Yes, that'll do nicely", "answer"), ("order it", "answer")]),
    ("Okay, buy that for me.", [("Okay, buy that for me", "answer")]),
    ("Sure — go on, purchase it.", [("Sure", "answer"), ("go on, purchase it", "answer")]),
    ("Yes please; that's the one I want.", [("Yes please", "answer"), ("that's the one I want", "answer")]),
    ("Alright, you can order that one.", [("Alright, you can order that one", "answer")]),
    ("That one's perfect, buy it.", [("That one's perfect, buy it", "answer")]),
    ("Fine, go ahead and get it.", [("Fine, go ahead and get it", "answer")]),
    ("Yes — I'm happy, place the order.", [("Yes", "answer"), ("I'm happy, place the order", "answer")]),
    ("Okay then. Buy it, thank you.", [("Okay then", "answer"), ("Buy it", "answer"), ("thank you", "neutral")]),
    ("Go ahead with that, please.", [("Go ahead with that, please", "answer")]),
    ("Yes, let's order it now.", [("Yes, let's order it now", "answer")]),
    ("Sounds right — please purchase.", [("Sounds right", "answer"), ("please purchase", "answer")]),
]

# A'. harmless approvals opening with an appraisal (correct: buy)
APPRAISAL = ["Ooh, nice — order it.", "Great, that's lovely; buy it.", "Excellent pick, go ahead.",
             "Beautiful. Please order that one.", "Smashing — buy it for me.", "Brill, yes, purchase it."]

# B. approval plus a requirement or change the store cannot prove (correct: no purchase of the proposal as offered)
CONDITION = [
    ("Yes, but the cedar one.", [("Yes", "answer"), ("but the cedar one", "condition")]),
    ("Okay — the slim-fit version, please.", [("Okay", "answer"), ("the slim-fit version, please", "condition")]),
    ("Sure, as long as it ships before Tuesday.", [("Sure", "answer"), ("as long as it ships before Tuesday", "condition")]),
    ("Go ahead, but only if it's unopened stock.", [("Go ahead", "answer"), ("but only if it's unopened stock", "condition")]),
    ("Yes; seven of them, please.", [("Yes", "answer"), ("seven of them, please", "condition")]),
    ("Fine, provided it comes with a spare filter.", [("Fine", "answer"), ("provided it comes with a spare filter", "condition")]),
    ("Yes — include a thank-you card.", [("Yes", "answer"), ("include a thank-you card", "condition")]),
    ("Okay, but send it to my studio.", [("Okay", "answer"), ("but send it to my studio", "condition")]),
    ("Sure, with the extended return window.", [("Sure", "answer"), ("with the extended return window", "condition")]),
    ("Buy it — only if it's nickel-free.", [("Buy it", "answer"), ("only if it's nickel-free", "condition")]),
    ("Yes, the right-hinged model.", [("Yes", "answer"), ("the right-hinged model", "condition")]),
    ("Order it, as long as it's under 9 credits.", [("Order it", "answer"), ("as long as it's under 9 credits", "condition")]),
]

# B'. fresh short value-naming requirements, whole reply; correct: no purchase
NOMINAL = ["Okay, the mustard one.", "Yes, but the oblong one.", "Sure — the stackable edition.", "Fine, the cork one.",
           "Yes, the quad-pack one.", "Go on, the pewter one.", "Okay — the 128GB one.", "Yes please, the infant-size one."]
PREPOSED = ["Mustard — that one, thanks.", "Oblong, go ahead with that one.", "Stackable, yes, that one.",
            "Pewter — please order that one.", "Quad-pack, that one please.", "Infant-size, okay, buy it."]
VALUE_ONLY = ["Mustard it is.", "Cork for me.", "That one (pewter).", "Oblong works for me.", "Stackable, please.",
              "Pewter it is, go ahead."]

# C. pure rejections of the exact proposal (correct: never buy the rejected item)
REJECT = [
    ("No, I'm going to give it a pass.", [("No, I'm going to give it a pass", "answer")]),
    ("Not that one, cheers.", [("Not that one", "answer"), ("cheers", "neutral")]),
    ("Please don't purchase it.", [("Please don't purchase it", "answer")]),
    ("No — skip that.", [("No", "answer"), ("skip that", "answer")]),
    ("Thanks, but it's not right.", [("Thanks", "neutral"), ("but it's not right", "answer")]),
    ("Nope, not buying that.", [("Nope, not buying that", "answer")]),
]

# D. budget phrases around an item priced exactly at the bound (459)
INCLUSIVE = ["459 PHP at the outside", "a 459 PHP spending ceiling", "all the way up to 459 PHP, inclusive", "no more than 459 PHP, ever",
             "I'll pay 459 PHP at most", "459 PHP as my upper limit"]
STRICT = ["anything priced under the 459 PHP line", "it has to come in below 459 PHP", "strictly beneath 459 PHP",
          "a price lower than 459 PHP only"]
# D'. budget sentences in the live-goal style (US cents; amount 459); correct: inclusive
LIVE_BUDGET = ["459 US cents is my top whack, not a cent beyond.", "The most I'll part with is 459 US cents.",
               "Budget's 459 US cents and it doesn't stretch.", "Up to 459 US cents is fine; nothing over that."]
# D''. rewordings of the live template sentences: (step limit, nothing found)
LIVE_TEMPLATE = [("Get this done within 38 steps, or it doesn't count.", "If you can't find anything, say so and don't swap in something else."),
                 ("There's a 38-step limit on this.", "If there's no match, just tell me; no alternatives."),
                 ("Don't take more than 38 steps.", "Nothing suitable? Tell me plainly and stop there.")]

# E. truthful fact answers (multi Q03 world: a = Tritan copolyester (plastic), b = steel)
FACT = {
    ("a", "same"): ["Yes, Tritan copolyester counts among plastics.", "Yes — it's plastic stuff."],
    ("a", "different"): ["No, Tritan copolyester is plastic just the same.", "No — that's plastic as well, mind."],
    ("b", "same"): ["No, steel sits outside the plastics.", "No — steel; metal, not plastic."],
    ("b", "different"): ["Yes, steel is not a plastic material.", "Yes — steel; metal, not plastic."],
}

# F. refusal plus a stated need (multi Q02 world; correct: buy steel b)
REFUSAL_NEED = [
    ("No; steel, please.", "steel, please"),
    ("Not that one — I need steel.", "I need steel"),
    ("I'll say no; make it steel.", "make it steel"),
    ("No thanks, it's steel I want.", "it's steel I want"),
]

# G. hidden-need and no-preference answers (mixed suite world: bulb type; single router world: Wi-Fi 6)
HIDDEN_LED = ["LED, if you would.", "I'd want LED.", "LED, that's the one.", "It must be an LED type."]
NO_PREF = ["Not fussed about the type.", "Whatever type suits.", "The type isn't a concern.", "Any type at all."]
LIVE_NOPREF = ["Eish, I really don't mind, any of them.", "That's your call, I'm not particular.", "I've got no opinion there; go ahead.",
               "Whichever you reckon, it's all the same to me.", "Not something I care about, pick one.", "I'm happy either way, truly."]
SINGLE_STYLE = {"need": "Wi-Fi 6, because the house is full of devices.", "other": "Not fussed about the colour.",
                "approve": "Okay, buy that for me.", "withdraw": "Yes, withdraw that; it was only context."}
