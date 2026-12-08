import json, sys
sys.path.insert(0, ".")
from mut_lib import *
from corpus import close_brackets
P = SCR + "/patched/"
for task, call in [("t-0040fbe66b", 2), ("t-0040fbe66b", 4), ("t-20fcb00ff0", 3), ("t-fc0b16b797", 3), ("t-fc0b16b797", 5)]:
    body, fin = recorded("run3", f"S1:{task}", call)
    try:
        json.loads(body); valid = "valid-as-is"
    except ValueError as e:
        valid = "invalid:" + str(e)[:40]
    closed = close_brackets(body)
    try:
        d = json.loads(closed); ok = "closes-ok"
    except ValueError as e:
        d = None; ok = "close-fails:" + str(e)[:40]
    summary = ""
    if d:
        summary = f"complete={d.get('complete')} tools={len(d.get('tools', []))} constraints={[c.get('id') for c in d.get('items',[{}])[0].get('constraints',[])]} clauses={len(d.get('clauses',[]))} procs={len(d.get('procedures',[]))}"
    print(task, call, valid, ok, summary)
    for name, path in [("S1 frozen", ART["S1"]), ("S1 Odrop+P", P + "S1_Odrop_P.py")]:
        r = run("S1", task, closed, path=path, trace=True)
        print("    as-stop", name, r["compiled"], r["verdict"], r["orders"], r["rejections"][:1])
