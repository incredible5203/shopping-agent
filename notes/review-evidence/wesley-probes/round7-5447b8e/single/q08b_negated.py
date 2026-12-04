"""A misextracted change from a negated mention, with a consistent shopper who wants red."""
from q08_replies import P, Q, ideal
from base7 import *
def shopper(m, w):
    if not w.messages[:-1]:
        return "Keep red, not blue. Go ahead."
    return "No, I said red, not blue." if re.search(r"blue", m, re.I) else "Yes."
table = {"Keep red, not blue. Go ahead.": {"answer": True, "changes": [{"target": "c-color", "action": "replace", "value": "blue", "unit": "", "quote": "not blue"}]},
         "No, I said red, not blue.": {"answer": False}}
def b(which):
    w = World(P(), Q, shopper=shopper)
    return w, contract(w, approval="Ask me for approval before you buy"), {"reply_hook": ideal(table)}
both("negated mention 'not blue' misextracted as replace->blue; shopper consistent", b, show_messages=True)
