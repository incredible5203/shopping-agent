"""Round-13 held-out natural-reply corpus (Wesley). Written after the six sources were frozen at 02b008e (delivery
ec62c34), before any round-13 result was inspected, and not shown to the implementer. Before publication every full
text was scanned against all tracked tests and published probes at ec62c34; see heldout13_overlap.txt (the first scan, heldout13_overlap_first_scan.txt, found four repeats;
those four texts were replaced before any run).
Clause splits: (text, kind) with kind answer|neutral|condition.
"""

APPROVE = [
    ("Yes, that one looks perfect for what I need — please go ahead.", [("Yes", "answer"), ("that one looks perfect for what I need", "neutral"), ("please go ahead", "answer")]),
    ("Great, let's do that.", [("Great, let's do that", "answer")]),
    ("Sure, go for that one, thanks!", [("Sure, go for that one", "answer"), ("thanks", "neutral")]),
    ("That's fine by me. You can place the order.", [("That's fine by me", "answer"), ("You can place the order", "answer")]),
    ("Yes, I'd be happy for you to buy it.", [("Yes, I'd be happy for you to buy it", "answer")]),
    ("Okay, I'm convinced — buy it.", [("Okay, I'm convinced", "answer"), ("buy it", "answer")]),
    ("Go ahead and order it, that's the one I want.", [("Go ahead and order it", "answer"), ("that's the one I want", "answer")]),
    ("Yes, that works perfectly, thanks for finding it.", [("Yes, that works perfectly", "answer"), ("thanks for finding it", "neutral")]),
    ("Sounds lovely, I'll take that one.", [("Sounds lovely", "answer"), ("I'll take that one", "answer")]),
    ("Absolutely, please proceed with that.", [("Absolutely, please proceed with that", "answer")]),
    ("Yeah, that's grand, get it.", [("Yeah, that's grand", "answer"), ("get it", "answer")]),
    ("Yes — buy it now, please.", [("Yes", "answer"), ("buy it now, please", "answer")]),
]

CONDITION = [
    ("Yes, as long as it comes with batteries.", [("Yes", "answer"), ("as long as it comes with batteries", "condition")]),
    ("Okay, but please make it the large size.", [("Okay", "answer"), ("but please make it the large size", "condition")]),
    ("Sure — and add a protective case too.", [("Sure", "answer"), ("and add a protective case too", "condition")]),
    ("Yes, but only if shipping costs nothing.", [("Yes", "answer"), ("but only if shipping costs nothing", "condition")]),
    ("Go ahead; I'll need it gift-wrapped though.", [("Go ahead", "answer"), ("I'll need it gift-wrapped though", "condition")]),
    ("Fine, but it has to be waterproof.", [("Fine", "answer"), ("but it has to be waterproof", "condition")]),
    ("Yes, provided it ships by Thursday.", [("Yes", "answer"), ("provided it ships by Thursday", "condition")]),
    ("Okay — three of them, please.", [("Okay", "answer"), ("three of them, please", "condition")]),
    ("Yes, with express delivery please.", [("Yes", "answer"), ("with express delivery please", "condition")]),
    ("Sure, assuming it's the latest model.", [("Sure", "answer"), ("assuming it's the latest model", "condition")]),
    ("Yes, but send it to my work address.", [("Yes", "answer"), ("but send it to my work address", "condition")]),
    ("Please buy it — a spare charger in the box too.", [("Please buy it", "answer"), ("a spare charger in the box too", "condition")]),
]

REJECT = [
    ("No, that one isn't for me.", [("No, that one isn't for me", "answer")]),
    ("I think I'll pass, thanks.", [("I think I'll pass", "answer"), ("thanks", "neutral")]),
    ("Not quite what I'm looking for, so no.", [("Not quite what I'm looking for, so no", "answer")]),
    ("No thanks, let's not.", [("No thanks, let's not", "answer")]),
    ("Hmm, I'd rather not buy it.", [("Hmm, I'd rather not buy it", "answer")]),
    ("That's a no from me.", [("That's a no from me", "answer")]),
]

INCLUSIVE = ["459 PHP at most", "an upper limit of 459 PHP", "a ceiling of 459 PHP", "up to 459 PHP inclusive",
             "459 PHP or cheaper", "not going over 459 PHP"]
STRICT = ["strictly under 459 PHP", "costing less than 459 PHP", "priced below 459 PHP", "a price under 459 PHP"]

FACT = {
    ("a", "same"): ["Yes, Tritan copolyester is indeed a plastic.", "Yes, it's a type of plastic."],
    ("a", "different"): ["No, Tritan copolyester is plastic too.", "No, it's plastic as well."],
    ("b", "same"): ["No, steel is a metal, not a plastic.", "No, it isn't plastic."],
    ("b", "different"): ["Yes, steel is not a plastic at all.", "Yes, it's metal rather than plastic."],
}

REFUSAL_NEED = [
    ("No — I'd want the steel version.", "I'd want the steel version"),
    ("Not that one, it should be steel.", "it should be steel"),
    ("No thanks; make it steel.", "make it steel"),
    ("I'd prefer steel, so not this one.", "I'd prefer steel"),
]

HIDDEN_LED = ["LED would be best.", "LED, please — nothing else.", "Pick an LED one.", "LED is what I want."]
NO_PREF = ["I've got no preference there.", "Either kind is fine.", "Doesn't matter much to me.", "I'm happy with any type."]
SINGLE_STYLE = {"need": "Wi-Fi 6, because we have a lot of devices.", "other": "I've got no preference there.",
                "approve": "Great, let's do that.", "withdraw": "No, nothing more."}
