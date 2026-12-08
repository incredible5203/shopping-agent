import time, lib30 as X
for slot in ("S0","S1"):
    for unit in ("team","prices","none"):
        for search in ("live16","complete"):
            w=X.K16World("t-9bcd8e8a37", unit=unit)
            if search=="complete":
                for t in w.tools:
                    if t["function"]["name"]=="find_goods": t["function"]["description"]=X.L.SEARCH_DESCRIPTIONS["complete"]+(" "+w._unit_sentence if w._unit_sentence else "")
            r=X.run(slot,w,X.k16_responder(w))
            print(slot, unit, search, r["verdict"], r["steps"], r["inference"], r["stage"], X.short(r["calls"]), r["blocked"], r["details"][:1])
