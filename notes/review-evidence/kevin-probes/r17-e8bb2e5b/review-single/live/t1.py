import time, lib30 as X
for slot in ("S0","S1"):
    for unit in ("team","prices","none"):
        t=time.time(); w=X.make_world("t-9bcd8e8a37", unit=unit, terminal="wesley"); r=X.run(slot,w)
        print(slot, unit, r["verdict"], r["steps"], r["inference"], r["stage"], X.short(r["calls"]), r["blocked"], round(time.time()-t,1))
