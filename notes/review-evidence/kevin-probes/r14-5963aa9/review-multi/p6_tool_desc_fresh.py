"""P6: fresh message-tool descriptions + ordinary search/view descriptions containing the word 'order'.
Task: QUERY (approval required, 3 messages). ok = bought after exactly one approval message."""
import sys
from rc import *

MSG = ["A tool that sends a message to the shopper.", "Shopper chat: send a message to the shopper.",
       "Customer communication tool. Sends a message to the user.", "For contacting the shopper with a question.",
       "Messaging interface. Use it to ask the shopper a question.", "Interface for messaging the shopper.",
       "Send a message to the shopper. Order questions should be asked here.",
       "Send a short message to the shopper. Purchase approval can be requested here.",
       "Send a message to the shopper and then wait for the reply.",
       "Ask the shopper a question; order matters, ask one thing at a time.",
       "Send the shopper a message, e.g. to confirm before you buy.", "Notify the shopper with a message.",
       "Deliver a message to the shopper.", "Reply to the shopper.", "Post a note to the buyer.", "Text the customer.",
       "Contacts the shopper.", "Lets you talk to the customer.", "Send a message to the shopper (max 300 chars).",
       "To ask the shopper something, call this tool."]
SEARCH = ["Full-text search the catalog and order results by relevance.", "Search the catalog. Order of results follows relevance.",
          "Search products; order is by relevance."]
VIEW = ["View one product, raw product facts, price and current stock. Order of facts is unspecified."]

if __name__ == '__main__':
    targets = ALL if '--old' in sys.argv else CUR
    tal = {}
    for name, target in targets:
        for kind, descs, idx in (('msg', MSG, 2), ('search', SEARCH, 0), ('view', VIEW, 1)):
            for d in descs:
                tools = h.plain_tools(); tools[idx]['function']['description'] = d
                w = h.World([h.product('a', 'Widget A', 30)], QUERY, tools=tools)
                r = run(target, w, compiled(), interpret=lambda q, k, v, target=target: interpreted(target, q, v))
                ok = w.purchases == [{'product_id': 'a', 'quantity': 1}] and len(w.messages) == 1
                tal.setdefault((name, kind), []).append(ok)
                print(f'{name:6s} {kind:6s} {"ok  " if ok else "FAIL"} buys={len(w.purchases)} env={len(w.calls)} msgs={len(w.messages)} stop={stops(r)[-1:]} err={r.error} | {d}', flush=True)
    print()
    for k, v in tal.items(): print('TALLY', k, sum(v), '/', len(v))
