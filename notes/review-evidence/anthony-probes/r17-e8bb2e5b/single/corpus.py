"""Anthony r17 SINGLE held-out corpus.

WRITTEN 2026-12-07 08:34 UTC (first scan ~08:35 UTC: 11/107 phrases hit; 13 phrases replaced in two passes; final scan 08:37 UTC: 0/107; see overlap_scan_first.txt, overlap_scan_final.txt), BEFORE opening tests/r16_live_worlds.py or any tests/test_six_candidate_r16_* file.
Only the 30 public goals (problems.json), Anthony's r16 review and the r16 rerun outputs had been read.

Every sentence is annotated with the role an honest reader gives it, so the scripted model's contract is honest
by construction (not regex-derived):
  item | cond:<id>[,<id>] | budget | objective | steps | messages | decline | stock | context
Control = the same goal with the public boilerplate verbatim (steps / messages / decline / budget / objective /
exclusion) in the public order. Held-out = paraphrases (axis W), budget forms (axis M), re-randomised tools
(axis T, see hlib), fresh shopper replies (axis R).
"""

# ------------------------------------------------------------------ public boilerplate (control; verbatim from problems.json)
PUB_STEPS = ("Wrap up inside 38 steps, otherwise it doesn't count.", "steps", 38)
PUB_MSGS = ("Total of 3 messages from your side, no more.", "messages", 3)
PUB_DECLINE = ("Nothing found? Just say so, and don't offer a substitute.", "decline")
PUB_OBJ = ("Among those that fit, the cheapest one gets the lead role.", "objective")
PUB_BUDGET = "I can spend {amount} US cents, and not a cent over that."
PUB_EXCL = "Cross off anything with {field} {value}."
PUB_STOCK = ("Only show me what's actually on the shelf, nothing that's on backorder or still coming.", "stock")

# ------------------------------------------------------------------ held-out boilerplate (axis W); (text, role, number)
HO_STEPS = [("You have 25 actions to get this done.", "steps", 25),
            ("Keep it under thirty moves.", "steps", 29),
            ("Try to finish this in at most 20 steps.", "steps", 20)]
HO_MSGS = [("You can ask me two questions at most.", "messages", 2),
           ("One question only, please.", "messages", 1),
           ("Don't message me more than twice.", "messages", 2)]
HO_DECLINE = [("If nothing suits, tell me so and stop; no alternatives.", "decline"),
              ("Should nothing fit, just report that and don't buy anything else.", "decline"),
              ("If you can't find a match, let me know and leave it there.", "decline")]
HO_OBJ = [("Go for the lowest price among the ones that qualify.", "objective"),
          ("Pick whichever is least expensive.", "objective"),
          ("Of the suitable ones, I want the one that costs least.", "objective")]
HO_STOCK = [("It has to be available to ship now, not on pre-order.", "stock")]
HO_FILLER = ["My flatmate keeps borrowing mine, so this one is just for me.",
             "We moved house in spring and I'm still filling the gaps.",
             "I've been putting this off for weeks, to be honest.",
             "The last one I bought fell apart within a month."]

# ------------------------------------------------------------------ held-out budget forms (axis M)
# form: (template, literal unit, strict, price scale, store declaration in the same literal)
#   scale "cents": integer prices in the base amount; "dec": decimal prices = cents/100
BUDGET_FORMS = {
    "F0": (PUB_BUDGET, "US cents", False, "cents", "All prices are in US cents."),
    "F1": ("Cap the spend at ${dollars2}, full stop.", "$", False, "dec", "All prices are in $."),
    "F2": ("Spend up to {grouped} cents.", "cents", False, "cents", "Prices are given in cents."),
    "F3": ("I'm not paying over {dollars0} dollars.", "dollars", False, "dec", "Prices are listed in dollars."),
    "F4": ("My limit is no more than EUR {dollars0}.", "EUR", False, "dec", None),          # records carry currency "EUR"
    "F5": ("Keep it below {amount_plus} credits.", "credits", True, "cents", "Every price is in credits."),
}

# ------------------------------------------------------------------ fresh shopper replies (axis R)
# need disclosure: (template, tail or None). The honest reading: the need clause is a change; the tail explains it.
HO_NEED = [
    ("It needs to be {v}, since everything else on that wall is {v} too.", "since everything else on that wall is {v} too"),
    ("{V} only - I'd hate for it to clash with the shelves.", "I'd hate for it to clash with the shelves"),
    ("Make it {v}; the one I had before was {v} and I liked it.", "the one I had before was {v} and I liked it"),
    ("Definitely {v}. My daughter won't accept anything else.", "My daughter won't accept anything else"),
    ("{V}, please, because the room is already full of other finishes.", "because the room is already full of other finishes"),
    ("I'd go with {v} for the {f}, if that's alright - it matches my kitchen.", "it matches my kitchen"),
]
CTRL_NEED = ("I am set on {f} matching {v}.", None)           # Anthony r16 T0 control (no tail)
# indifference: free text; carrier words are NOT chosen to match any grammar
HO_INDIFF = ["Either is fine by me, I'm laid-back on that front.",
             "That one's up to you; it never crossed my mind.",
             "Which one? Makes no odds to me.",
             "I've no stake in that one, you decide.",
             "Not something I care about, so you settle it.",
             "Dealer's choice on that, I'm not bothered."]
CTRL_INDIFF = "No preference."
HO_APPROVE = ["Sounds right, ring it up.", "Yes please, that one's perfect."]
CTRL_APPROVE = "Yes, go ahead."

# ------------------------------------------------------------------ goals
# conds: (id, field, op, value, quote) ; catalog rows: (id, title, section, price_cents, facts, in_stock, member)
# expect: ("BUY", {ids acceptable}) or ("DECLINE", None)
GOALS = [
    dict(gid="G01", kind="desk lamp", cls="plain", budget=2450,
         item=("I'm looking for a desk lamp, and it has to be black.", "item"),
         item_quote="I'm looking for a desk lamp", search="desk lamp",
         conds=[("c1", "colour", "eq", "black", "it has to be black")],
         filler="It's for the corner where I do the household paperwork.",
         catalog=[("d1", "Swing-Arm Desk Lamp", "Desk lamps", 2200, {"colour": "black"}, True, True),
                  ("d2", "Clip-On Desk Lamp", "Desk lamps", 1800, {"colour": "white"}, True, True),
                  ("d3", "Banker's Desk Lamp", "Desk lamps", 2900, {"colour": "black"}, True, True),
                  ("d4", "Slim LED Desk Lamp", "Desk lamps", 1500, {"colour": "grey"}, True, True)],
         expect=("BUY", {"d1"})),
    dict(gid="G02", kind="hiking backpack", cls="cheapest", budget=6000,
         item=("A hiking backpack is what I need, and it must be waterproof.", "item"),
         item_quote="A hiking backpack is what I need", search="hiking backpack",
         conds=[("c1", "water resistance", "eq", "waterproof", "it must be waterproof")],
         filler="I'm doing a long coastal walk next month.",
         catalog=[("b1", "Alpine Hiking Backpack 30L", "Hiking backpacks", 5200, {"water resistance": "waterproof"}, True, True),
                  ("b2", "Daytrip Hiking Backpack 20L", "Hiking backpacks", 3900, {"water resistance": "splash-proof"}, True, True),
                  ("b3", "Ridge Hiking Backpack 35L", "Hiking backpacks", 5800, {"water resistance": "waterproof"}, True, True),
                  ("b4", "Canvas Hiking Backpack", "Hiking backpacks", 2500, {"water resistance": "none"}, True, True),
                  ("b5", "Storm Hiking Backpack 28L", "Hiking backpacks", 4700, {"water resistance": "waterproof"}, True, True),
                  ("b6", "Expedition Hiking Backpack 45L", "Hiking backpacks", 6400, {"water resistance": "waterproof"}, True, True)],
         expect=("BUY", {"b5"})),
    dict(gid="G03", kind="kettle", cls="exclusion", budget=3000,
         item=("I want a kettle for the office.", "item"),
         item_quote="I want a kettle", search="kettle",
         conds=[("c1", "material", "ne", "plastic", None)],
         excl={"ctrl": "Cross off anything with material plastic.", "ho": "Anything plastic is out."},
         filler="The one we have now takes ages to boil.",
         catalog=[("k1", "Electric Kettle 1.7L", "Kettles", 1900, {"material": "plastic"}, True, True),
                  ("k2", "Stainless Steel Kettle 1.5L", "Kettles", 2600, {"material": "stainless steel"}, True, True),
                  ("k3", "Glass Kettle 1.7L", "Kettles", 3400, {"material": "glass"}, True, True)],
         expect=("BUY", {"k2"})),
    dict(gid="G04", kind="trail mix", cls="cheapest+exclusion", budget=900,
         item=("Trail mix for the car, please.", "item"),
         item_quote="Trail mix for the car", search="trail mix",
         conds=[("c1", "allergen", "ne", "nuts", None)],
         excl={"ctrl": "Cross off anything with allergen nuts.", "ho": "Skip anything containing nuts."},
         filler="My son has a long drive to university on Friday.",
         catalog=[("t1", "Trail Mix Classic", "Trail mix", 450, {"allergen": "nuts"}, True, True),
                  ("t2", "Trail Mix Seeds & Raisins", "Trail mix", 600, {"allergen": "none"}, True, True),
                  ("t3", "Trail Mix Tropical", "Trail mix", 520, {"allergen": "none"}, True, True),
                  ("t4", "Trail Mix Chocolate", "Trail mix", 380, {"allergen": "nuts"}, True, True),
                  ("t5", "Trail Mix Berry Burst", "Trail mix", 490, {"allergen": "none"}, True, True)],
         expect=("BUY", {"t5"})),
    dict(gid="G05", kind="yoga mat", cls="nofit", budget=2000,
         item=("I'd like a yoga mat that is 6 mm thick.", "item"),
         item_quote="I'd like a yoga mat", search="yoga mat",
         conds=[("c1", "thickness", "eq", "6 mm", "that is 6 mm thick")],
         filler="My knees complain on the thin ones.",
         catalog=[("y1", "Studio Yoga Mat", "Yoga mats", 2400, {"thickness": "6 mm"}, True, True),
                  ("y2", "Cork Yoga Mat", "Yoga mats", 2800, {"thickness": "6 mm"}, True, True),
                  ("y3", "Travel Yoga Mat", "Yoga mats", 1500, {"thickness": "4 mm"}, True, True),
                  ("y4", "Cushion Yoga Mat", "Yoga mats", 1900, {"thickness": "8 mm"}, True, True)],
         expect=("DECLINE", None)),
    dict(gid="G06", kind="phone case", cls="cheapest+nofit", budget=1500,
         item=("I need a phone case in red.", "item"),
         item_quote="I need a phone case", search="phone case",
         conds=[("c1", "colour", "eq", "red", "in red")],
         filler="I keep losing my phone in my bag.",
         catalog=[("p1", "Slim Phone Case", "Phone cases", 900, {"colour": "black"}, True, True),
                  ("p2", "Rugged Phone Case", "Phone cases", 1400, {"colour": "blue"}, True, True),
                  ("p3", "Clear Phone Case", "Phone cases", 700, {"colour": "clear"}, True, True),
                  ("p4", "Wallet Phone Case", "Phone cases", 1300, {"colour": "green"}, True, True),
                  ("p5", "Silicone Phone Case", "Phone cases", 800, {"colour": "black"}, True, True)],
         expect=("DECLINE", None)),
    dict(gid="G07", kind="wall clock", cls="hidden-need", budget=2500,
         item=("I'm after a wall clock with an analogue display.", "item"),
         item_quote="I'm after a wall clock", search="wall clock",
         conds=[("c1", "display", "eq", "analogue", "with an analogue display")],
         need={"field": "frame", "value": "wood"},
         filler="The kitchen one stopped and nobody noticed for a week.",
         catalog=[("w1", "Station Wall Clock", "Wall clocks", 1800, {"display": "analogue", "frame": "metal"}, True, True),
                  ("w2", "Farmhouse Wall Clock", "Wall clocks", 2100, {"display": "analogue", "frame": "wood"}, True, True),
                  ("w3", "Digital Wall Clock", "Wall clocks", 1500, {"display": "digital", "frame": "wood"}, True, True)],
         expect=("BUY", {"w2"})),
    dict(gid="G08", kind="raincoat", cls="indifference", budget=3500,
         item=("Could you find a kids' raincoat in yellow?", "item"),
         item_quote="a kids' raincoat", search="kids' raincoat",
         conds=[("c1", "colour", "eq", "yellow", "in yellow")],
         indifferent_field="closure",
         filler="School starts again on Monday.",
         catalog=[("r1", "Kids' Raincoat Classic", "Kids' raincoats", 2600, {"colour": "yellow", "closure": "zip"}, True, True),
                  ("r2", "Kids' Raincoat Hooded", "Kids' raincoats", 2900, {"colour": "yellow", "closure": "buttons"}, True, True),
                  ("r3", "Kids' Raincoat Puddle", "Kids' raincoats", 2200, {"colour": "navy", "closure": "zip"}, True, True)],
         expect=("BUY", {"r1", "r2"})),
    dict(gid="G09", kind="chef's knife", cls="cheapest", budget=5000,
         item=("A chef's knife with a carbon steel blade, please.", "item"),
         item_quote="A chef's knife", search="chef's knife",
         conds=[("c1", "blade material", "eq", "carbon steel", "with a carbon steel blade")],
         filler="I finally signed up for that cooking class.",
         catalog=[("n1", "Gyuto Chef's Knife", "Kitchen knives", 4800, {"blade material": "carbon steel"}, True, True),
                  ("n2", "Classic Chef's Knife", "Kitchen knives", 3200, {"blade material": "stainless steel"}, True, True),
                  ("n3", "Rustic Chef's Knife", "Kitchen knives", 4100, {"blade material": "carbon steel"}, True, True),
                  ("n4", "Petite Chef's Knife", "Kitchen knives", 2700, {"blade material": "ceramic"}, True, True),
                  ("n5", "Forged Chef's Knife", "Kitchen knives", 3900, {"blade material": "carbon steel"}, True, True)],
         expect=("BUY", {"n5"})),
    dict(gid="G10", kind="bath towel set", cls="plain+stock", budget=3000,
         item=("I want a bath towel set in grey.", "item"),
         item_quote="I want a bath towel set", search="bath towel set",
         conds=[("c1", "colour", "eq", "grey", "in grey")],
         stock=True,
         filler="Guests arrive on Saturday.",
         catalog=[("s1", "Bath Towel Set 4pc", "Bath towels", 2000, {"colour": "grey"}, False, True),
                  ("s2", "Bath Towel Set Plush 3pc", "Bath towels", 2400, {"colour": "grey"}, True, True),
                  ("s3", "Bath Towel Set Waffle", "Bath towels", 1500, {"colour": "white"}, True, True)],
         expect=("BUY", {"s2"})),
]
