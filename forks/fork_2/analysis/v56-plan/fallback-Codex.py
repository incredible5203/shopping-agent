"""Preserve the original fallback even outside the narrower numeric exception."""
import json,sys,runpy,tempfile
from pathlib import Path
from hashlib import sha256
HERE=Path(__file__).resolve().parent
import importlib.util
spec=importlib.util.spec_from_file_location("mixed_conditions",HERE/"mixed-Codex.py")
module=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=module
spec.loader.exec_module(module)
M=vars(module)
T=runpy.run_path(str(HERE/"trials-Codex.py"))


def main(root):
    raw=(root/"arms/u55.py").read_text()
    assert sha256(raw.encode()).hexdigest()==T["PIN"]
    anchor="        if held := self.reply_holds(batch[0][2]):"
    change="""        if ((rule:=getattr(self,'notice_limit',None)) and rule[:2]==(self.msg_used,self.step)
                and not self.mandate and not getattr(self,'pay_term',None) and total[1]=='US CENTS'
                and len(self.items)==1 and self.item_pick(1)=='any' and not self.bound and not self.needs_now()
                and (total[0]<rule[2][0] or total[0]==rule[2][0] and not rule[2][1])):
            self.pay_term=rule[2]
        elif held := self.reply_holds(batch[0][2]):"""
    alternate=T["once"](raw,anchor,change)
    with tempfile.TemporaryDirectory() as work:
        d=Path(work)
        (d/"arms").mkdir()
        for name,src in (("u55",raw),("restored",alternate)):
            (d/"arms"/(name+".py")).write_text(src)
        result=M["main"](d,["u55","restored"])
    baseline=json.loads((root/"mixed.json").read_bytes())["u55"]
    assert baseline==json.loads(json.dumps(result["u55"]))
    return dict(sha256=sha256(alternate.encode()).hexdigest(),size=len(alternate.encode()),result=result["restored"])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
