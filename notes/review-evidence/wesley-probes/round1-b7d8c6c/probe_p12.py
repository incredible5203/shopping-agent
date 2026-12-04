import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from harness import *  # noqa
m = load('single_precision')
s = ready_cart(m); ask_approval(m, s)
for fields in (None, "@price"):
    t = copy.deepcopy(s)
    try:
        t.apply({"requirements_complete": True, "roles": ROLES, "cart_projection": projection(3), "completed_procedures": [completion()],
                 "changes": [{"source_id": "1", "quote": "red", "keys": [["a", ""]], "fields": fields}]}, 4)
        print(repr(fields), 'applied; completed =', dict(t.engine.completed), '; stale =', sorted(t.engine.candidates[("a","")].stale))
    except Exception as e:
        print(repr(fields), 'rejected whole patch:', type(e).__name__, '; completed =', dict(t.engine.completed))
