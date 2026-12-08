import json, sys
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-multi/tools")
import harness as H
B = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-multi/replay/"
ART = {"M0 frozen (v21 b5690509)": ("M0", B + "frozen/run1/M0-frozen.py"),
       "M1 frozen (v22 b4faa589)": ("M1", B + "frozen/run3/M1-frozen.py"),
       "M1 briefing (v19 fc2ea743, b393eeb4)": ("M1", B + "briefing/run3/M1-b393eeb4.py")}
EPIS = {"M0": [("run1", "M0:t-0040fbe66b"), ("run2", "M0:t-20fcb00ff0"), ("run2", "M0:t-fc0b16b797")],
        "M1": [("run3", "M1:t-0040fbe66b"), ("run3", "M1:t-20fcb00ff0"), ("run3", "M1:t-fc0b16b797")]}
out = {}
for name, (slot, path) in ART.items():
    for run, ep in EPIS[slot]:
        r = H.replay(slot, path, run, ep)
        b = H.brief(r)
        b["repairs_sent"] = [c["repair"] for c in r["calls"]]
        out[f"{name} | {ep}"] = b
        print("=" * 10, name, ep)
        print(json.dumps(b, indent=None, default=str)[:1500])
json.dump(out, open("/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-multi/out_t1_replay.json", "w"), indent=1, default=str)
