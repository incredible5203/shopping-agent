"""Request without any budget: 'Buy one red widget. Ask me for approval before you buy.' Model emits budget null, money_unit ''."""
from base7 import *
Q = "Buy one red widget. Ask me for approval before you buy."
for cur in ("credits", None):
    def b(which, cur=cur):
        w = World([product("w1", "Red widget", 45, currency=cur)], Q)
        c = contract(w, approval="Ask me for approval before you buy", budget=None, unit="")
        return w, c, {}
    both(f"no budget; listing currency={cur!r}", b, show_messages=True)
s1 = AGENTS["S1"]
st = object.__new__(s1.PrecisionProofs); st.conversions = {}; st.formats = None
print("S1 aligned(measure(45,'credits'), '') =", st.aligned(st.measure(45, "credits"), ""))
