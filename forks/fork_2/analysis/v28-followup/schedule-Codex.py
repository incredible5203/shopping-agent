"""Diagnose initial request ordering without relaxing the transcript equality check."""
from pathlib import Path
from collections import Counter
import json,sys,runpy,threading,ast
from hashlib import sha256

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE.parent/"v28-plan/replay-Codex.py"))
R,I=M["R"],M["I"]
digest=R["digest"]
pin=lambda p:sha256(p.read_bytes()).hexdigest()
READ=("forbid","brief")


def ordered(path,ep,disk,rows,states,priority):
    lib=I["LIB"]
    orig=lib["replay"]
    sequence=[]
    signal=threading.Event()
    complete=threading.Event()
    def before(helper,version,records,episode):
        mod=helper["run"].__globals__["module_for"](version)
        cls=mod._ModelLane
        carry=cls.carry
        def submit(self,ticket,client):
            if ticket.kind not in READ or complete.is_set():
                return carry(self,ticket,client)
            if ticket.kind!=priority:
                assert signal.wait(5)
            sequence.append(ticket.kind)
            try:
                return carry(self,ticket,client)
            finally:
                if ticket.kind==priority:signal.set()
                else:complete.set()
        cls.carry=submit
        try:
            return orig(helper,version,records,episode)
        finally:
            assert complete.wait(5),sequence
            cls.carry=carry
    lib["replay"]=before
    try:
        result=I["trace"](path,ep,disk,rows,False,states)
    finally:
        lib["replay"]=orig
    result.pop("states",None)
    assert sequence==[priority,next(n for n in READ if n!=priority)],sequence
    return dict(order=sequence,result=result)


def main(root,paid):
    first=json.loads((HERE/"replay-Codex.json").read_bytes())
    # Examine the one changed win from the retained parallel pass, with no case identifier in the agent.
    issue,=[row for cell in first["results"].values() for row in cell["exceptions"] if row["changes"] and row["win"]]
    change=issue["changes"]["scr"]
    assert change["reason"]=="model request" and change["matched"]==change["prefix"]==0
    native,ep,disk,rows=next(r for r in R["records"]("v25",paid,issue["cell"]) if r[1]["task"]==issue["task"])
    rows.sort(key=lambda r:r["call"])
    assert digest(rows[0]["request"])==change["expected"] and digest(rows[1]["request"])==change["unserved"]
    assert rows[0]["request"]["messages"][0]["content"].startswith("Read the shopper's request")
    assert rows[1]["request"]["messages"][0]["content"].startswith("You prepare a shopping task")
    original=R["replay"](native,ep,disk,rows,False)
    assert original["summary"]["exact"] and ep["verdict"]["correct"]
    result={}
    for name in ("base","s","c","r","cr","scr"):
        path=root/(name+".py")
        assert pin(path)==first["trials"][name]
        tree=ast.parse(path.read_bytes())
        sources={n.name:ast.dump(n) for n in ast.walk(tree) if isinstance(n,ast.FunctionDef)
                 and n.name in ("ask_brief","start_forbid","brief_prompt","_request","think","read_forbidden")}
        lane,=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=="_ModelLane"]
        assert len(sources)==6
        sources[lane.name]=ast.dump(lane)
        if name=="base":reference=sources
        assert sources==reference
        plain=Counter()
        for _ in range(5):
            item=I["trace"](path,ep,disk,rows,False,original["states"])
            item.pop("states",None)
            assert item in [issue["control"],change],item
            plain["complete" if item["exact"] else "stopped_at_request_zero"]+=1
        forced={kind:ordered(path,ep,disk,rows,original["states"],kind) for kind in READ}
        assert forced["forbid"]["result"]==issue["control"]
        assert forced["brief"]["result"]==change
        result[name]=dict(sha256=pin(path),serial=plain,schedules=forced)
    return dict(version="v25",cell=issue["cell"],task=issue["task"],first_pass=change,
                native=issue["original"],identical_startup=sorted(reference),results=result,
                meaning="No reply was reused after divergence. The observed first-request mismatch also occurs in the unchanged control when the second worker runs first.")


if __name__=="__main__":
    print(json.dumps(main(*(Path(a).resolve() for a in sys.argv[1:])),indent=2))
