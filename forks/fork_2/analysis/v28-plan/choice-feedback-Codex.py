"""Probe bounded model feedback without changing the choice barrier or authorizing a store call."""
import json
from pathlib import Path
import runpy
import sys
import tempfile


HERE = Path(__file__).resolve().parent
CHOICE = runpy.run_path(str(HERE/"choice-Codex.py"))
SRC = runpy.run_path(str(HERE/"source-Codex.py"))
LOCAL = runpy.run_path(str(HERE.parent/"v25-build/local_tests.py"))


def trial(source: str) -> str:
    start = source.index('    def offer_choices(')
    end = source.index('\n    def ',start+6)
    section = source[start:end]
    for guard, indent, reason in [
        ("if len(pool)!=1:", 24, "Group choice needs one option per item."),
        ("if not fields:", 16, "No supported choice field."),
        ("choose between|narrow down)\\b',step,re.I):", 16, "Choice field unclear.")]:
        anchor = guard+"\n"+" "*indent+"return False"
        assert section.count(anchor)==1, anchor
        section = section.replace(anchor,guard+"\n"+" "*indent+f"self.choice_note = step,'{reason}'\n"+" "*indent+"return False")
    source = source[:start]+section+source[end:]
    before="        self.checkout_blocked = self.edit_hold = self.held_call = ''"
    after="            self.held_call = self.checkout_blocked or self.edit_hold"
    assert source.count(before)==source.count(after)==1
    return source.replace(before,before+"\n        self.choice_note = None").replace(after,after+'''
            if self.edit_hold and self.choice_note:
                key = self.choice_note,self.env.count,self.cart_at,self.version,self.msg_used,mark
                repeat = getattr(self,'last_choice',None)==(self.loop_calls,key)
                self.last_choice = self.loop_calls+1,key
                if repeat:
                    return 'Not sent: '+self.choice_note[1]''')


def cases(agent, expect):
    for title in ("repeat","different listing","new read","different revision","message","cart revision","later turn",
                  "multi-call","unmatched field","no field"):
        ep,store = CHOICE["D"]["setup"](agent,"Buy a cardigan. Also, I need a hoodie. Tell me what the shelf offers.",
                      ["Tell the shopper what the shelf offers before choosing"],["Green please."],products=("cardigan","hoodie"))
        if title in ("unmatched field","no field"):
            ep,store = LOCAL["CHOICE"]["episode"](agent,[],duties=("Ask what the shopper needs.",))
            if title=="no field":
                ep.proven_candidates=lambda n:[]
        def turn(n, ident):
            ep.loop_calls=n
            calls=[LOCAL["edit"](ident)]
            if title=="multi-call":
                calls.append(LOCAL["edit"](LOCAL["BLUE"],1))
            return ep.run_calls(calls)
        rows=turn(1,LOCAL["BROWN"])
        if title=="new read": ep.run_calls([LOCAL["tool"]("cart_show",{})])
        if title=="different revision": ep.version+=1
        if title=="message": ep.msg_used+=1
        if title=="cart revision": ep.cart_at+=1
        after=turn(3 if title=="later turn" else 2,LOCAL["BLUE"] if title=="different listing" else LOCAL["BROWN"])
        assert "Required choice" in rows[0][1]
        assert not store.writes and not store.messages and not ep.buys and ep.failed_edits==2
        should=title in ("repeat","multi-call","unmatched field","no field")
        changed=rows[0][1]!=after[0][1]
        assert changed==(expect and should), (title,rows,after)
        assert len(after[0][1])<=len(rows[0][1])
        assert "network" not in after[0][1] and "Required choice" in ep.held_call
        assert rows[1:]==after[1:]
        ep.finish()
        assert store.ended==("declined",{}) and not store.writes and not ep.buys
        yield dict(case=title,first=rows[0][1],second=after[0][1],changed=changed,
                   steps=ep.step,calls=store.calls,charged=0,model_attempts=ep.calls,ending=store.ended[0])


def main(work):
    s=SRC["source"]()
    work.mkdir(exist_ok=False)
    out={}
    for name,text in (("control",s),("feedback",trial(s))):
        path=work/(name+".py")
        path.write_text(text)
        agent=CHOICE["F"]["load"](str(path))
        reports=list(cases(agent,name=="feedback"))
        tests=list(CHOICE["checks"](agent))
        if name=="control": control=tests
        assert tests==control
        kept=[*LOCAL["feedback"](agent),*LOCAL["endings"](agent,False),*LOCAL["endings"](agent,True)]
        out[name]=dict(**SRC["snapshot"](text),cases=reports,identical_transactions=len(tests),held_cases=len(kept))
    return out


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=2))
