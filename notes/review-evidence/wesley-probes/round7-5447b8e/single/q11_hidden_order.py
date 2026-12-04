"""Hidden-need question order: same catalogue as review5 e2e A2, but the record lists wifi_standard LAST in attributes."""
from base7 import *
import e2e_src as E
def reorder(rows, last):
    for p in rows:
        a = p["attributes"]; v = a.pop(last); a[last] = v
    return rows
for label, mutate in (("A2 (r03 ports=2), attributes order input_voltage,wifi_standard,color,ports", lambda rows: rows),
                      ("A2, attributes order input_voltage,color,ports,wifi_standard", lambda rows: reorder(rows, "wifi_standard"))):
    def b(which, mutate=mutate):
        rows = E.catalog()
        for p in rows:
            if p["id"] == "r03": p["attributes"]["ports"] = 2
        rows = mutate(rows)
        q = E.BASE
        w = World(rows, q, max_steps=38, shopper=E.make_shopper("wifi_standard", "Wi-Fi 6"))
        return w, E.compiled(q, cheapest=False), {"observe_hook": E.observe, "relation_hook": E.relation, "reply_hook": E.make_reply("wifi_standard", "Wi-Fi 6")}
    both(label, b, show_messages=True)
