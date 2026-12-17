"""Count whole-question and whole-reply opportunities on saved local archives."""
import ast
from collections import Counter
import json
from pathlib import Path
import re
import runpy
import sys


HERE = Path(__file__).resolve().parent
MOD = runpy.run_path(str(HERE/"authority-Codex.py"))
REPORT = json.loads((HERE.parent/"v27-paid/results-Codex.json").read_bytes())
PATTERNS = ast.parse("if True:\n"+MOD["RULE"])
QUESTION, REPLY = [t.args[0].value for t in ast.walk(PATTERNS)
                   if isinstance(t,ast.Call) and getattr(t.func,"attr","")=="fullmatch"]


def inspect(root, version):
    counts = Counter(episodes=0, contacts=0, whole_question=0, whole_reply=0, together=0)
    for cell, versions in REPORT["cells"].items():
        folder = root / (cell+"-"+version+"-s0")
        for file in ("episodes.jsonl","calls.jsonl","plan.json"):
            assert MOD["sha256"]((folder/file).read_bytes()).hexdigest()==versions[version]["records_sha256"][file]
        episodes = list(map(json.loads, (folder/"episodes.jsonl").read_text().splitlines()))
        assert len(episodes)==versions[version]["episodes"]
        for episode in episodes:
            rec = json.loads((folder/"worlds"/("X0-"+episode["task"]+".json")).read_bytes())
            assert rec["task"]==episode["task"] and rec["orders"]==episode["orders"]
            contacts = [(c["args"]["note_text"],o) for c,o in zip(
                rec["canonical_calls"],rec["canonical_observations"],strict=True) if c["name"]=="contact_customer"]
            counts["episodes"]+=1
            for (note,body), question, reply in zip(contacts,rec["messages"],rec["replies"],strict=True):
                assert note==question and body=={"value":reply}
                asked = bool(re.fullmatch(QUESTION,question.strip(),re.I))
                denied = bool(re.fullmatch(REPLY,reply.strip(),re.I))
                counts["contacts"]+=1
                counts["whole_question"]+=asked
                counts["whole_reply"]+=denied
                counts["together"]+=asked and denied
    assert counts["episodes"]==74
    return counts


if __name__=="__main__":
    print(json.dumps({v:inspect(d,v) for v,d in zip(("v24","v25","v26","v27"),map(Path,sys.argv[1:]),strict=True)},indent=2))
