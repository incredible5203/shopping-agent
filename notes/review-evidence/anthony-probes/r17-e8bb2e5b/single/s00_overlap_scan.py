"""S00: overlap scan of the held-out corpus against tests/, notes/ and the 30 public goals.

argv[1] = label (first|final). Greps every corpus sentence (final punctuation stripped) and a list of distinctive
phrases, case-insensitively, as fixed strings. Prints per-phrase hit counts and the first files hit.
"""
import os, re, subprocess, sys, json, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corpus as C

ROOT = "/work/_tensor/oro/private/oro"
PROBLEMS = ROOT + "/notes/submissions/primary-v19-4520891/zero-score-analysis/raw/free/problems.json"

def sentences():
    out = []
    for t in C.HO_STEPS + C.HO_MSGS + C.HO_DECLINE + C.HO_OBJ + C.HO_STOCK:
        out.append(("boiler", t[0]))
    out += [("filler", f) for f in C.HO_FILLER]
    for k, f in C.BUDGET_FORMS.items():
        if k != "F0":
            out.append(("budget", f[0].format(amount=2450, dollars2="24.50", dollars0="24", grouped="2,450", amount_plus=2451)))
            if f[4]:
                out.append(("store-decl", f[4]))
    for tpl, tail in C.HO_NEED:
        out.append(("need", tpl.format(v="wood", V="Wood", f="frame")))
    out += [("indiff", s) for s in C.HO_INDIFF] + [("approve", s) for s in C.HO_APPROVE]
    for g in C.GOALS:
        out.append(("item", g["item"][0]))
        out.append(("filler", g["filler"]))
        if "excl" in g:
            out.append(("excl-ho", g["excl"]["ho"]))
    return out

DISTINCT = ["25 actions", "under thirty moves", "at most 20 steps", "two questions at most", "One question only",
            "more than twice", "If nothing suits", "no alternatives", "Should nothing fit", "don't buy anything else",
            "leave it there", "lowest price among", "least expensive", "costs least", "available to ship now",
            "not on pre-order", "Cap the spend at", "up to 2,450 cents", "not paying over", "no more than EUR",
            "below 2451 credits", "Anything plastic is out", "containing nuts", "laid-back on that front", "never crossed my mind",
            "Makes no odds", "no stake in that", "you settle it", "Dealer's choice", "ring it up",
            "clash with the shelves", "the one I had before", "won't accept anything else", "full of other finishes",
            "matches my kitchen", "lookup_items", "item_info", "ask_buyer", "basket_view", "put_in_basket",
            "submit_purchase", "end_without_order", "take_from_basket", "total_hits", "next_key", "page_count"]

def grep(phrases, paths):
    pf = __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '.phrases.txt')
    with open(pf, "w") as fh:
        fh.write("\n".join(phrases) + "\n")
    cmd = ["grep", "-rIiFo", "-f", pf] + paths
    res = subprocess.run(cmd, capture_output=True, text=True)
    hits = collections.defaultdict(list)
    low = {p.casefold(): p for p in phrases}
    for line in res.stdout.splitlines():
        path, _, m = line.partition(":")
        p = low.get(m.casefold())
        if p is not None:
            hits[p].append(path)
    os.remove(pf)
    return hits

def main():
    label = sys.argv[1] if len(sys.argv) > 1 else "scan"
    sents = sentences()
    phrases = sorted({s.rstrip(".!?") for _, s in sents} | set(DISTINCT))
    public = "\n".join(t["goal_text"] for t in json.load(open(PROBLEMS))["response"]["qualifying_tasks"]).casefold()
    hits = grep(phrases, [ROOT + "/tests", ROOT + "/notes"])
    print(f"overlap scan '{label}': {len(phrases)} phrases ({len(sents)} sentences + {len(DISTINCT)} distinctive) vs tests/, notes/, problems.json")
    n_any = 0
    for p in phrases:
        files = hits.get(p, [])
        in_pub = p.casefold() in public
        files_t = sorted({f for f in files if "/tests/" in f})
        files_n = sorted({f for f in files if "/notes/" in f})
        if files or in_pub:
            n_any += 1
            print(f"  HIT {p!r}: public={in_pub} tests={len(files_t)} notes={len(files_n)}  e.g. {(files_t + files_n)[:3]}")
    print(f"phrases with any hit: {n_any}/{len(phrases)}")

if __name__ == "__main__":
    main()
