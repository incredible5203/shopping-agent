"""Tool roles, read from tools.out (my own reading of args and observations per race)."""
ROLE = {}
for race, roles in {
    '49': {'cart': 'AddToCart StashItem stashToBasket', 'cartview': 'BagList ItemsBag summaryBag',
           'buy': 'BuySelection CheckoutNow orderNow', 'decline': 'PassOrder Refuse standDownNow',
           'message': 'MessageUser UserAsk shopperSay'},
    '50': {'cart': 'addToCart set_selection stashToCart', 'cartview': 'bagItems listBag my_items_summary',
           'buy': 'finalizeNow finalizeOrder finalize_order', 'decline': 'abstainOrder orderStandDown refuse',
           'message': 'message say userSay'},
    '51': {'cart': 'HoldSelection selectionAdd setToCart', 'cartview': 'MyItemsSummary bagList itemsBag',
           'buy': 'OrderItem buy buyItem', 'decline': 'RefuseNow passOrder refuseNow',
           'message': 'MessageBuyer buyerMessage sayBuyer'}}.items():
    for role, names in roles.items():
        for n in names.split():
            ROLE[(race, n)] = role

TRAIN = {'50': '06b1a93e-1129-7e5d-8000-8f587de472cd', '51': '06b1c18e-4993-77b8-8000-9f3b3fb20d6a'}
SASU = '06b18422-cab0-7988-8000-c61201e76116'
HOLD_REPLY = "^\\s*(?:(?:no|nope|nah)\\b(?=\\s*(?:[.,!;:\\u2014-]|$|thanks?\\b|thank you\\b|way\\b))|wait\\b|hold on\\b|stop\\b)|\\b(?:don'?t|do not|please don'?t) (?:order|buy|check out|go ahead|proceed|place)\\b|\\bnot yet\\b|\\binstead\\b|\\bchange (?:it|that|the|my)\\b"
