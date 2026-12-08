"""Faithful page counts: pad each goal's catalogue to the live first-search count_count, price-ascending order (all 97 released pages are ascending)."""
import sys, os, json, collections, multiprocessing as mp
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lib30 as X
L = X.L
LIVE_COUNT = {"t-0040fbe66b": 750, "t-19e695ad40": 750, "t-32cbbe307e": 222, "t-38edeb49f9": 377, "t-a9bf915ffc": 222,
              "t-b47de9595e": 53, "t-fc0b16b797": 653, "t-108fbf1075": 192, "t-58da11237f": 750,
              "t-275498f5da": 46, "t-2f74bb051d": 208, "t-3254025544": 192, "t-9bcd8e8a37": 305, "t-cfa0144fb0": 63, "t-b834e3e526": 32, "t-56b3551396": 8}
def catalog(task, count, order):
    spec = L.GoalSpec.load(task); spec.hidden = None
    base = L.build_catalog(spec)
    pads = []
    i = 0
    while len(base) + len(pads) < count:
        i += 1
        price = int(spec.budget * (0.05 + (i % 37) / 20.0))
        pads.append(L.Product(id=L._pid(task, f"pad:{i}"), name=f"Qidor {spec.kind.title()} Accessory {i}", aisle_name=spec.aisle + " Accessories",
                              price=price, stock_ok=True, facts=L._facts({c["field"]: L.passing(c) for c in spec.constraints}), role=f"pad:{i}"))
    allp = base + pads
    if order == "price":
        allp.sort(key=lambda p: (p.price, p.id))
    return allp
def job(a):
    slot, task, order, search = a
    count = LIVE_COUNT.get(task, 44)
    w = X.make_world(task, unit="team", terminal="direct", search=search, catalog=catalog(task, count, order))
    r = X.run(slot, w)
    return dict(slot=slot, task=task, order=order, search=search, count=count, cheapest=w.spec.cheapest, verdict=r["verdict"], steps=r["steps"],
                inference=r["inference"], stage=r["stage"], pages=sum(1 for c in w.calls if c["name"] == "find_goods"), details=r["details"][:1], calls=X.short(r["calls"]))
if __name__ == "__main__":
    jobs = [(s, t, o, se) for t in LIVE_COUNT for s in ("S0", "S1") for o in (sys.argv[1] if len(sys.argv) > 1 else "price",) for se in ("complete",)]
    with mp.get_context("fork").Pool(10) as pool:
        res = pool.map(job, jobs)
    json.dump(res, open(HERE + "/padded_" + (sys.argv[1] if len(sys.argv) > 1 else "price") + ".json", "w"), indent=0)
    for r in sorted(res, key=lambda r: (not r["cheapest"], r["task"], r["slot"])):
        print(f"{r['slot']} {r['task']} cheapest={int(r['cheapest'])} count={r['count']:4} {r['verdict']:20} steps={r['steps']:2} inf={r['inference']:3} find={r['pages']:2} stage={r['stage']} {r['details']}")
