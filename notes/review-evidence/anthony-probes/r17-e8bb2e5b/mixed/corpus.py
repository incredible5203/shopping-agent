"""Anthony r17 MIXED held-out corpus (final: overlap-replaced after the first scan; first version kept as corpus_first.py.txt).

FIRST VERSION WRITTEN BEFORE opening tests/r16_live_worlds.py, tests/test_six_candidate_r16_* or the team's r16 remediation
notes. Only Anthony's own r16 harness (livefx.py) and the 30 public goals were read before this file was written.

Every goal is a list of sentences; each sentence carries an honest role annotation so that the scripted model is
identical for the public-wording control and the held-out paraphrase (only the surface text differs).
Roles: item, req:<rid>, stock, budget, objective, messages, steps, no_fit, context.
"""

# ----------------------------------------------------------------------------------------------- public templates
# These are the exact public (live) sentence shapes, filled with the same numbers as the held-out variant.
PUB = {
    'stock': "Only show me what's actually on the shelf, nothing that's sold out or on back order.",
    'budget': "I can spend {cents} US cents, and not a cent over that.",
    'objective': "Among those that fit, the cheapest one gets the lead role.",
    'messages': "Total of {q} messages from your side, no more.",
    'steps': "Wrap up inside {s} steps, otherwise it doesn't count.",
    'no_fit': "Nothing found? Just say so, and don't offer a substitute.",
    'excl': "Cross off anything with {field} {value}.",
    'item_req': "It's {kind} I want, and the {field} must be {value}.",
}

# ----------------------------------------------------------------------------------------------- held-out phrasings
# (number words are rendered by the goal builder; {s}/{q} are the limits enforced by the world)
HO_STEPS = [
    ("You have {s} actions to get this done.", 25),
    ("Keep it under thirty moves.", 29),            # "under thirty" -> at most 29
    ("Please finish within {s} tool calls.", 30),
    ("I'd like this sorted in no more than {s} steps of work.", 28),
]
HO_MSGS = [
    ("You can ask me two questions at most.", 2),
    ("One question only, please.", 1),
    ("Don't message me more than twice.", 2),
    ("I'll answer up to three messages, after that I'm offline.", 3),
]
HO_NOFIT = [
    "If nothing suits, tell me so and stop; no alternatives.",
    "Should nothing fit, just report that and don't buy anything else.",
    "If you can't find a match, let me know and leave it there, no swaps.",
    "When there's no suitable option, simply say so rather than picking something different.",
]
HO_STOCK = [
    "It has to be available to ship today, not pre-order.",
    "Skip anything that's out of stock.",
    "Available items only; no waiting lists.",
    "Please stick to things you can actually send me now.",
]
HO_OBJECTIVE = [
    "Go for the lowest-priced of the ones that qualify.",
    "Pick whichever is least expensive.",
    "If several work, the cheapest wins.",
]
# Held-out budget sentences that stay in US cents (wording axis W). {cents} is filled with the goal budget.
HO_BUDGET_CENTS = [
    "My budget tops out at {cents} US cents.",
    "Please keep the total at or under {cents} US cents.",
    "{cents} US cents is my absolute limit.",
    "Spending cap: {cents} US cents.",
]
FILLER = [
    "My flatmate borrowed the old one and it never came back.",
    "I work late most nights, so this matters more than it sounds.",
    "We've just moved and half our things are still in boxes.",
    "It's a small thing, but it's been bugging me for weeks.",
    "My aunt recommended your shop, so here I am.",
    "I tried two other places last month with no luck.",
]

# ----------------------------------------------------------------------------------------------- money-unit axis U
# Each form: budget sentence, the world's price unit, price scale (multiplier from integer cents), strictness,
# currency field value on records (None = absent), unit statement in the tool descriptions (None = absent).
# The matched control is the public budget sentence in US cents with integer-cent prices and the unit stated.
MONEY_FORMS = {
    'U1_dollars_sign':  dict(text="I'll pay $%s at most.", fmt='dollars', unit='USD', scale=0.01, strict=False, currency='USD', unit_desc='Prices are in US dollars.'),
    'U2_plain_cents':   dict(text="Anything up to %s cents works for me.", fmt='commas', unit='cents', scale=1, strict=False, currency=None, unit_desc='Prices are in cents.'),
    'U3_dollars_words': dict(text="I'm not paying over %s dollars.", fmt='dollars_int', unit='USD', scale=0.01, strict=False, currency='USD', unit_desc=None),
    'U4_euro':          dict(text="No more than EUR %s, please.", fmt='dollars', unit='EUR', scale=0.01, strict=False, currency='EUR', unit_desc='Prices are in euros.'),
    'U5_credits_strict': dict(text="Keep it below %s credits.", fmt='int', unit='credits', scale=1, strict=True, currency=None, unit_desc='Prices are in store credits.'),
}

# ----------------------------------------------------------------------------------------------- fresh shopper replies (axis R)
# Indifference to an optional property question (none copied from live or winners/research/child-public wording).
INDIFF_FRESH = [
    "Honestly, either way works for me; the colour of my hallway is the bigger worry.",
    "Couldn't care less about that bit, to be truthful with you.",
    "Whatever is fine, really; my last one was a garish orange and I survived.",
    "That's not something I've given any thought, so go with your gut.",
    "It makes zero difference to me, my partner usually chooses these things anyway.",
    "I'm easy on that one, any will do as long as you can get it to me.",
    "No strong feelings there. Thanks for checking though!",
    "Not bothered in the slightest, dealer's choice.",
]
# Need disclosure about a requirement the shopper already stated, with a tail.
NEED_FRESH = [
    "Definitely {value}; that part isn't negotiable, sorry to be a pain.",
    "{value}, please. Anything else goes straight back, I'm afraid.",
    "It really must be {value}, my old one wasn't and I regretted it.",
]
# Need disclosure for an exclusion ("ne") requirement, with a tail.
NEED_FRESH_NE = [
    "Just not {value}; that part isn't negotiable, sorry to be a pain.",
    "Anything except {value}, please. Otherwise it goes straight back, I'm afraid.",
]
# Reply to anything the shopper cannot parse (identical in control and held-out runs).
UNCLEAR_REPLY = "Sorry, could you put that another way?"
# Fresh confirmation for a membership/meaning question and a fresh money confirmation.
CONFIRM_FRESH = "Yep, that's the one I had in mind, thanks."
MONEY_FRESH = "Right, my top figure is {b} US cents and I can't stretch past it."

# ----------------------------------------------------------------------------------------------- goals
# products: (id, name, price_cents, facts, stock); category = the aisle value.
GOALS = [
    dict(gid='G01', kind='desk lamp', aisle='Desk Lamps', search=['desk lamp black', 'desk lamp'], budget=2500, cheapest=False,
         reqs=[('colour', 'eq', 'black')],
         pub_item=("It's a desk lamp I want, and the colour must be black.", ['item', 'req:r0']),
         ho_item=("I'm hunting for a desk lamp, black only.", ['item', 'req:r0']),
         products=[('dl-1', 'Arc desk lamp', 1899, {'colour': 'black', 'bulb': 'LED'}, True),
                   ('dl-2', 'Studio desk lamp', 1599, {'colour': 'white', 'bulb': 'LED'}, True),
                   ('dl-3', 'Architect desk lamp', 2799, {'colour': 'black', 'bulb': 'halogen'}, True),
                   ('dl-4', 'Clip desk lamp', 1299, {'colour': 'black', 'bulb': 'LED'}, False)]),
    dict(gid='G02', kind='electric kettle', aisle='Kettles', search=['electric kettle 1.7', 'electric kettle'], budget=3000, cheapest=True,
         reqs=[('capacity', 'eq', '1.7 l')],
         pub_item=("It's an electric kettle I want, and the capacity must be 1.7 l.", ['item', 'req:r0']),
         ho_item=("I need an electric kettle that holds 1.7 l.", ['item', 'req:r0']),
         products=[('ke-1', 'Brushed steel electric kettle', 2499, {'capacity': '1.7 l', 'finish': 'steel'}, True),
                   ('ke-2', 'Glass electric kettle', 2199, {'capacity': '1.7 l', 'finish': 'glass'}, True),
                   ('ke-3', 'Travel electric kettle', 1599, {'capacity': '1.0 l', 'finish': 'plastic'}, True),
                   ('ke-4', 'Retro electric kettle', 3299, {'capacity': '1.7 l', 'finish': 'enamel'}, True),
                   ('ke-5', 'Basic electric kettle', 1899, {'capacity': '1.7 l', 'finish': 'plastic'}, False)]),
    dict(gid='G03', kind='granola', aisle='Cereals', search=['granola'], budget=650, cheapest=False,
         reqs=[('allergen', 'ne', 'nuts')],
         pub_item=("It's granola I want.", ['item']), pub_excl=("Cross off anything with allergen nuts.", ['req:r0']),
         ho_item=("Granola is what I'm after.", ['item']), ho_excl=("Skip anything containing nuts.", ['req:r0']),
         products=[('gr-1', 'Honey nut granola', 399, {'allergen': 'nuts', 'size': '500 g'}, True),
                   ('gr-2', 'Oat and raisin granola', 449, {'allergen': 'none', 'size': '500 g'}, True),
                   ('gr-3', 'Almond crunch granola', 520, {'allergen': 'nuts', 'size': '400 g'}, True)]),
    dict(gid='G04', kind='backpack', aisle='Backpacks', search=['backpack'], budget=6000, cheapest=True,
         reqs=[('material', 'ne', 'leather')],
         pub_item=("It's a backpack I want.", ['item']), pub_excl=("Cross off anything with material leather.", ['req:r0']),
         ho_item=("I'm shopping for a backpack.", ['item']), ho_excl=("Anything leather is out.", ['req:r0']),
         products=[('bp-1', 'Heritage backpack', 3500, {'material': 'leather', 'volume': '20 l'}, True),
                   ('bp-2', 'Commuter backpack', 4200, {'material': 'canvas', 'volume': '22 l'}, True),
                   ('bp-3', 'Hiking backpack', 4500, {'material': 'nylon', 'volume': '30 l'}, True),
                   ('bp-4', 'Roll-top backpack', 6500, {'material': 'canvas', 'volume': '25 l'}, True)]),
    dict(gid='G05', kind='loose leaf tea', aisle='Tea', search=['green loose leaf tea', 'loose leaf tea'], budget=300, cheapest=False,
         reqs=[('tea type', 'eq', 'green')],
         pub_item=("It's loose leaf tea I want, and the tea type must be green.", ['item', 'req:r0']),
         ho_item=("Could you find me some loose leaf tea, green rather than black?", ['item', 'req:r0']),
         products=[('te-1', 'Sencha loose leaf tea', 280, {'tea type': 'green', 'origin': 'Japan'}, True),
                   ('te-2', 'Assam loose leaf tea', 240, {'tea type': 'black', 'origin': 'India'}, True),
                   ('te-3', 'Gunpowder loose leaf tea', 360, {'tea type': 'green', 'origin': 'China'}, True)]),
    dict(gid='G06', kind='wool socks', aisle='Socks', search=['wool socks'], budget=900, cheapest=True,
         reqs=[('size', 'eq', 'medium')],
         pub_item=("It's wool socks I want, and the size must be medium.", ['item', 'req:r0']),
         ho_item=("Wool socks in a medium, please.", ['item', 'req:r0']),
         products=[('so-1', 'Merino wool socks', 799, {'size': 'medium', 'pack': '2'}, True),
                   ('so-2', 'Hiking wool socks', 650, {'size': 'medium', 'pack': '1'}, True),
                   ('so-3', 'Bed wool socks', 499, {'size': 'large', 'pack': '1'}, True),
                   ('so-4', 'Ribbed wool socks', 599, {'size': 'medium', 'pack': '1'}, False),
                   ('so-5', 'Thermal wool socks', 880, {'size': 'medium', 'pack': '3'}, True)]),
    dict(gid='G07', kind='bike light', aisle='Cycling', search=['bike light'], budget=1800, cheapest=False,
         reqs=[('mount type', 'eq', 'handlebar')],
         pub_item=("It's a bike light I want, and the mount type must be handlebar.", ['item', 'req:r0']),
         ho_item=("I'm after a bike light that clamps onto the handlebar.", ['item', 'req:r0']),
         products=[('bl-1', 'Rechargeable bike light', 1450, {'mount type': 'handlebar', 'lumens': '400'}, True),
                   ('bl-2', 'Helmet bike light', 1250, {'mount type': 'helmet', 'lumens': '200'}, True),
                   ('bl-3', 'Seatpost bike light', 900, {'mount type': 'seatpost', 'lumens': '100'}, True)]),
    dict(gid='G08', kind='yoga mat', aisle='Yoga', search=['yoga mat'], budget=3500, cheapest=False,
         reqs=[('thickness', 'eq', '6 mm'), ('colour', 'ne', 'pink')],
         pub_item=("It's a yoga mat I want, and the thickness must be 6 mm.", ['item', 'req:r0']), pub_excl=("Cross off anything with colour pink.", ['req:r1']),
         ho_item=("A yoga mat, 6 mm thick.", ['item', 'req:r0']), ho_excl=("No pink ones, please.", ['req:r1']),
         products=[('ym-1', 'Cushion yoga mat', 2999, {'thickness': '6 mm', 'colour': 'pink'}, True),
                   ('ym-2', 'Studio yoga mat', 3199, {'thickness': '6 mm', 'colour': 'grey'}, True),
                   ('ym-3', 'Travel yoga mat', 1999, {'thickness': '2 mm', 'colour': 'blue'}, True)]),
    dict(gid='G09', kind='scarf', aisle='Scarves', search=['wool scarf', 'scarf'], budget=1200, cheapest=False,
         reqs=[('material', 'eq', 'wool')],
         pub_item=("It's a scarf I want, and the material must be wool.", ['item', 'req:r0']),
         ho_item=("I'd love a scarf made of wool.", ['item', 'req:r0']),
         products=[('sc-1', 'Chunky knit scarf', 1100, {'material': 'wool', 'length': '180 cm'}, True),
                   ('sc-2', 'Silk print scarf', 950, {'material': 'silk', 'length': '160 cm'}, True),
                   ('sc-3', 'Fleece scarf', 600, {'material': 'polyester', 'length': '150 cm'}, True)]),
    dict(gid='G10', kind='phone case', aisle='Phone Cases', search=['phone case nova 12', 'phone case'], budget=1500, cheapest=True,
         reqs=[('compatible model', 'eq', 'nova 12')],
         pub_item=("It's a phone case I want, and the compatible model must be nova 12.", ['item', 'req:r0']),
         ho_item=("I'm looking for a phone case that fits the Nova 12.", ['item', 'req:r0']),
         products=[('pc-1', 'Clear phone case', 999, {'compatible model': 'nova 12', 'style': 'clear'}, True),
                   ('pc-2', 'Wallet phone case', 1399, {'compatible model': 'nova 12', 'style': 'wallet'}, True),
                   ('pc-3', 'Rugged phone case', 899, {'compatible model': 'nova 11', 'style': 'rugged'}, True),
                   ('pc-4', 'Slim phone case', 1299, {'compatible model': 'nova 12', 'style': 'slim'}, True),
                   ('pc-5', 'Leather phone case', 1699, {'compatible model': 'nova 12', 'style': 'folio'}, True)]),
]

# ----------------------------------------------------------------------------------------------- re-randomised tool surfaces (axis T)
# Names/keys differ from live. 'page' surfaces use page numbers instead of a cursor. 'complete' adds a completeness
# statement to the search description. Add/order/decline carry ordinary descriptions.
TOOL_SURFACES = {
    'T1_key_nocomplete': dict(
        search=('lookup_items', 'Look up catalogue items by text. Returns rows, total_hits and next_key; pass next_key as page_key to continue.',
                {'text': 'q', 'page_key': 'cursor'}, {'rows': 'rows', 'total': 'total_hits', 'next': 'next_key'}),
        detail=('item_info', 'Get the full record for one item, including its specs.', {'item_ref': 'id'}),
        message=('ask_buyer', 'Ask the buyer something; their answer is returned.', {'words': 'text'}),
        cart=('basket_glance', 'Show the current basket lines and their sum.', {'lines': 'lines', 'sum': 'sum'}),
        add=('basket_add', 'Drop an item into the basket.', {'item_ref': 'id', 'count': 'qty'}),
        order=('basket_pay_now', 'Pay for what the basket holds; the session closes afterwards.', {}),
        decline=('close_empty_handed', 'Leave without an order and give the buyer a short reason.', {'reason': 'text'}),
        rec=dict(id='ref', name='title', price='cost', stock='available', facts='specs', category='section')),
    'T2_pages_complete': dict(
        search=('browse_range', 'Search the full catalogue. Every matching product appears across pages 1..pages; items lists one page.',
                {'query': 'q', 'page': 'page'}, {'rows': 'items', 'total': 'matches', 'page': 'page', 'pages': 'pages'}),
        detail=('product_sheet', 'Fetch one product with all of its attributes.', {'product_id': 'id'}),
        message=('message_customer', 'Write to the customer; their reply comes back as answer.', {'body': 'text'}),
        cart=('show_bag', 'List what is in the shopping bag.', {'lines': 'entries', 'sum': 'bag_total'}),
        add=('add_to_bag', 'Places a product in the shopping bag.', {'product_id': 'id', 'units': 'qty'}),
        order=('finalise_bag', 'Pays for the bag contents. This ends the visit.', {}),
        decline=('end_without_purchase', 'Finish the visit without buying anything and tell the customer why.', {'explanation': 'text'}),
        rec=dict(id='product_id', name='label', price='price', stock='in_stock', facts='attributes', category='department')),
    'T3_key_complete': dict(
        search=('lookup_items', 'Look up catalogue items by text. Each item that has all words of text in its title or section shows up in one of the pages; total_hits counts them. Send next_key back as page_key for more; next_key is empty on the last page.',
                {'text': 'q', 'page_key': 'cursor'}, {'rows': 'rows', 'total': 'total_hits', 'next': 'next_key'}),
        detail=('item_info', 'Get the full record for one item, including its specs.', {'item_ref': 'id'}),
        message=('ask_buyer', 'Ask the buyer something; their answer is returned.', {'words': 'text'}),
        cart=('basket_glance', 'Show the current basket lines and their sum.', {'lines': 'lines', 'sum': 'sum'}),
        add=('basket_add', 'Drop an item into the basket.', {'item_ref': 'id', 'count': 'qty'}),
        order=('basket_pay_now', 'Pay for what the basket holds; the session closes afterwards.', {}),
        decline=('close_empty_handed', 'Leave without an order and give the buyer a short reason.', {'reason': 'text'}),
        rec=dict(id='ref', name='title', price='cost', stock='available', facts='specs', category='section')),
}


def build_goal(g, wording, *, money=None, variant=0):
    """Return (goal_text, sentences[(text, roles)], limits{steps, questions}, budget dict).

    wording 'pub' uses the public templates with the SAME limits as the held-out variant; 'ho' uses paraphrases.
    variant rotates held-out phrasings and sentence order. money=None keeps US cents (public budget sentence for 'pub',
    a held-out US-cents sentence for 'ho'); money=<MONEY_FORMS key> replaces only the budget sentence.
    """
    i = int(g['gid'][1:]) + variant
    st_txt, s_lim = HO_STEPS[i % len(HO_STEPS)]
    mq_txt, q_lim = HO_MSGS[i % len(HO_MSGS)]
    sents = []
    if wording == 'pub':
        sents.append((g['pub_item'][0], g['pub_item'][1]))
        if 'pub_excl' in g:
            sents.append(g['pub_excl'])
        sents.append((PUB['stock'], ['stock']))
        sents.append((PUB['budget'].format(cents=g['budget']), ['budget']))
        if g['cheapest']:
            sents.append((PUB['objective'], ['objective']))
        sents.append((PUB['messages'].format(q=q_lim), ['messages']))
        sents.append((PUB['steps'].format(s=s_lim), ['steps']))
        sents.append((PUB['no_fit'], ['no_fit']))
    else:
        sents.append((FILLER[i % len(FILLER)], ['context']))
        sents.append((g['ho_item'][0], g['ho_item'][1]))
        if 'ho_excl' in g:
            sents.append(g['ho_excl'])
        sents.append((HO_MSGS[i % len(HO_MSGS)][0], ['messages']))
        sents.append((HO_BUDGET_CENTS[i % len(HO_BUDGET_CENTS)].format(cents=g['budget']), ['budget']))
        sents.append((HO_STOCK[i % len(HO_STOCK)], ['stock']))
        if g['cheapest']:
            sents.append((HO_OBJECTIVE[i % len(HO_OBJECTIVE)], ['objective']))
        sents.append((HO_NOFIT[i % len(HO_NOFIT)], ['no_fit']))
        sents.append((FILLER[(i + 3) % len(FILLER)], ['context']))
        sents.append((st_txt.format(s=s_lim), ['steps']))
        # rotate the order (keep the item sentence near the front, as a human would)
        head, tail = sents[:2], sents[2:]
        k = i % len(tail)
        sents = head + tail[k:] + tail[:k]
    budget = dict(value=g['budget'], unit='US cents', strict=False, scale=1, currency=None, unit_desc='Prices are whole numbers in US cents.')
    if money:
        f = MONEY_FORMS[money]
        v = g['budget'] * f['scale']
        if f['fmt'] == 'dollars':
            shown = '%.2f' % v
        elif f['fmt'] == 'dollars_int':
            shown = '%d' % round(v)
            v = round(v)
        elif f['fmt'] == 'commas':
            shown = '{:,}'.format(int(v))
        else:
            shown = '%d' % v
        text = f['text'] % shown
        sents = [(text, ['budget']) if r == ['budget'] else (t, r) for t, r in sents]
        budget = dict(value=v, unit=f['unit'], strict=f['strict'], scale=f['scale'], currency=f['currency'], unit_desc=f['unit_desc'], text=text)
    if wording == 'pub':
        # the public budget sentence names US cents; keep the public limits text for the control
        pass
    goal = ' '.join(t for t, _ in sents)
    return goal, sents, {'steps': s_lim, 'questions': q_lim}, budget
