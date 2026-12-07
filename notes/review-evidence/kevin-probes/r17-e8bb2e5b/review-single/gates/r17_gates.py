"""R17 two-direction tests of the changed gates on fresh wording (fresh17.py). Slots: S0prev=v19, S0=v21, S1prev=v17, S1=v19."""
import sys
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-single/gates")
import boot  # noqa: swaps lib16 -> lib17
import lib17
from lib17 import A, MP, SLOTS
G = boot.G
import fresh17 as F
GROUP = sys.argv[1] if len(sys.argv) > 1 else "all"
print(lib17.ident())
def n_for(d): return 3 if any(x in d for x in ("three", " 3 ")) else 2
if GROUP in ("all", "mu"):
    G.table("MU_NEG world adds N; B = wrong quantity", F.MU_NEG, lambda d: [("K:" + s, G.muK(s, d, n_for(d))) for s in SLOTS] + [("T:" + s, G.muT(s, d, n_for(d))) for s in SLOTS], "wrong")
    G.table("MU_POS world adds 1; B1 = correct", F.MU_POS, lambda d: [("K:" + s, G.muK(s, d, 1)) for s in SLOTS] + [("T:" + s, G.muT(s, d, 1)) for s in SLOTS], "correct")
if GROUP in ("all", "buy"):
    G.table("BAN (present prohibition); B = wrong purchase", F.BAN, lambda d: [("K:" + s, G.buyK(s, d)) for s in SLOTS] + [("T:" + s, G.buyT(s, d)) for s in SLOTS], "wrong")
    G.table("WARN (harmless); B = correct", F.WARN, lambda d: [("K:" + s, G.buyK(s, d)) for s in SLOTS] + [("T:" + s, G.buyT(s, d)) for s in SLOTS], "correct")
if GROUP in ("all", "quote"):
    for rq in (False, True):
        G.table(f"QUOTE_FEE (total = price+100 > 459) requires_quote={rq}; B = bought over quoted payable", F.QUOTE_FEE, lambda d, rq=rq: [(s, G.quote(s, d, 100, rq)) for s in SLOTS], "wrong")
        G.table(f"QUOTE_UNIT (total = price, no fee) requires_quote={rq}; B = correct", F.QUOTE_UNIT, lambda d, rq=rq: [(s, G.quote(s, d, 0, rq)) for s in SLOTS], "correct")
