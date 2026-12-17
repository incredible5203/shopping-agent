"""Close an empty-pool contract gap at the first required field and pin the remaining options."""
from pathlib import Path
import runpy,subprocess,sys,json

HERE=Path(__file__).resolve().parent
B=runpy.run_path(str(HERE/"budget-Codex.py"))
S=B["S"]
C=S["load"]("coverage")
M=S["load"]("edit-end")
T=S["load"]("reserve")


def require_shelf(text):
    early="                cart = self.held_cart()\n                if (not 2<=len(self.items)<=6"
    late="self.left()<=self.end_keep() or not item.shelf):"
    code=C["once"](text,early,"                if not getattr(item,'shelf',None): return None\n"+early)
    return C["once"](code,late,"self.left()<=self.end_keep()):")


def main(root,previous):
    data=S["read"](HERE/"budget-Codex.json")
    root.mkdir(exist_ok=False,parents=True)
    records,checks={},{}
    original=S["base"]()
    for name in ("base","lean","rights","amount"):
        text=(previous/(name+".py")).read_text()
        assert S["snapshot"](text)["sha256"]==data["trials"][name]["sha256"]
        (root/(name+".py")).write_text(text)
        records[name]=data["trials"][name]
    compact,guards=B["layout"](original)
    for name,old,op in (("full","all",S["package"]),("limited","basket",lambda s:s),("prior",None,S["bridge"])):
        left=require_shelf(C["change"](T["change"](op(M["change"](original)))))
        right=M["change"](op(T["change"](require_shelf(C["change"](compact)))))
        text,merged=B["layout"](left)
        assert merged==guards and right==text
        if old is not None:
            incoming=(previous/(old+".py")).read_text()
            assert S["snapshot"](incoming)["sha256"]==data["trials"][old]["sha256"]
            assert require_shelf(incoming)==text
        records[name]=dict(**S["snapshot"](text),methods=data["trials"][old or "all"]["methods"])
        assert records[name]["room"]>0
        path=root/(name+".py")
        path.write_text(text)
        print(name,len(text.encode()),file=sys.stderr,flush=True)
        checks[name]=dict(pre_layout=S["snapshot"](left),equivalence=B["proof"](left,text))
    # Retain the prior failing result. Test unchanged inputs against both versions.
    runner=S["FORK"]/"checks/v22_basket.py"
    tests={}
    for folder,label in [(previous,"all"),(previous,"basket"),(root,"base"),(root,"limited"),(root,"prior"),(root,"full")]:
        result=subprocess.run([sys.executable,"-IB",runner,folder/(label+".py")],capture_output=True,text=True)
        assert bool(result.returncode)==(folder==previous)
        if result.returncode:assert "has no attribute 'held_cart'" in result.stderr
        tests[label]=dict(exit=result.returncode,ending=(result.stderr or result.stdout).splitlines()[-1].split(" | {")[0])
    return dict(control=S["PIN"],guards=len(guards),proof=checks,trials=records,basket_check=tests)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),Path(sys.argv[2])),indent=1))
