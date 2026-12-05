from common import *
res = {}
for mode in ["normal", "stockout"]:
    row = []
    for limit in range(6, 31):
        world = RecordedTF6World(mode)
        world.max_steps = limit
        oe = world.episode
        def episode(oe=oe, limit=limit):
            e = oe(); e["environment"]["policy_view"]["max_steps"] = limit; return e
        world.episode = episode
        w, proxy, events = run_tf6(mode, world=world)
        row.append(f"{limit}:{'B' if w.orders else '-'}")
    print(mode, " ".join(row))
print("(B = order placed with the team's own declared-complete TF6 fixture; - = unfinished)")
