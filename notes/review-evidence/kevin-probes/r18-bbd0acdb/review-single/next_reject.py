import json, sys
sys.path.insert(0, ".")
from mut_lib import *
P = SCR + "/patched/"
cases = [("S0", "run1", "t-0040fbe66b", 2), ("S0", "run2", "t-20fcb00ff0", 1), ("S0", "run2", "t-20fcb00ff0", 2), ("S0", "run2", "t-fc0b16b797", 1), ("S0", "run2", "t-fc0b16b797", 2),
         ("S1", "run3", "t-0040fbe66b", 1), ("S1", "run3", "t-20fcb00ff0", 2), ("S1", "run3", "t-20fcb00ff0", 4), ("S1", "run3", "t-fc0b16b797", 2), ("S1", "run3", "t-fc0b16b797", 4), ("S1", "run3", "t-fc0b16b797", 6)]
for slot, run_, task, call in cases:
    body, fin = recorded(run_, f"{slot}:{task}", call)
    for name, path in ([("frozen", ART[slot]), ("R1n", P+"S0_R1n.py")] if slot == "S0" else [("frozen", ART[slot]), ("Odrop+P", P+"S1_Odrop_P.py")]):
        r = run(slot, task, body, path=path, finish=fin, trace=True)
        src = open(path).read().splitlines()
        rej = [(x[0], x[1], x[2], src[x[2]-1].strip()[:110]) + tuple(x[3:]) for x in r["rejections"][:3]]
        cue = r["repair_cues"][-1] if r["repair_cues"] else None
        print(f"{slot} {task} c{call} {name}: compiled={r['compiled']} -> {r['verdict']}")
        for x in rej: print("    ", x)
        print("     cue:", json.dumps(cue)[:400])
