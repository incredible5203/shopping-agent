import lib13
from lib13 import A
P = lib13.load_prev()
for new, old, attr in (("S0", "S0p", "PROTOCOLS"), ("S1", "S1p", "BOUNDARY")):
    a, b = getattr(A[new], attr, None), getattr(P[old], attr, None)
    if a is None:
        print(new, "no", attr, [k for k in dir(A[new]) if k.isupper()][:30]); continue
    for k in sorted(set(a) | set(b)):
        la, lb = len(a.get(k, "")), len(b.get(k, ""))
        print(f"{new} {k:20} v_prev={lb:6} v_new={la:6} delta={la-lb:+6} ({(la-lb)/max(lb,1):+.1%})")
