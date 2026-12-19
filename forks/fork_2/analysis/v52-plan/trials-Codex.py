"""Reconstruct the control and each disposable trial, without installing a miner."""
from pathlib import Path
import ast, io, json, runpy, subprocess, sys, tokenize
from hashlib import sha256

F = Path("forks/fork_2")
A = F / "analysis"
OLD = runpy.run_path(str(A / "v51-plan/trials-Codex.py"))
REV = "bac329ba09d9388bf88878895cb34bf149e3c121"
PIN = "6dfcc3a1f077599c52de5c507dc943d00d4fae856b317bc1d18c7c940a2bffa4"
H = lambda x: sha256(x).hexdigest()
once = OLD["once"]


def layout(original):
    lines = original.splitlines(keepends=True)
    sites = {}
    for tok in tokenize.generate_tokens(io.StringIO(original).readline):
        row, c = tok.start
        if row in sites or tok.type != tokenize.OP or tok.string not in ("==", "!=", "<=", ">=", "<", ">", "=", "+", "-"):
            continue
        x, op = lines[row-1], tok.string
        if x[:c].strip() and x[c-1:c+len(op)+1] == " " + op + " ":
            sites[row] = (c, op)
            lines[row-1] = x[:c-1] + op + x[c+len(op)+1:]
        if len(sites) == 1400:
            break
    text = "".join(lines)
    assert len(sites) == 1400
    assert OLD["L"]["tokens"](original) == OLD["L"]["tokens"](text)
    assert ast.dump(ast.parse(text)) == ast.dump(ast.parse(original))
    def code(x):
        return OLD["L"]["code"](compile(x, "agent.py", "exec", dont_inherit=True))
    assert code(original) == code(text)
    for row, (c, op) in sites.items():
        x = lines[row-1]
        assert x[c-1:c-1+len(op)] == op
        lines[row-1] = x[:c-1] + " " + op + " " + x[c-1+len(op):]
    assert "".join(lines) == original
    return text, dict(count=len(sites), saved=len(original.encode())-len(text.encode()),
                      positions=H(json.dumps(sites).encode()))


def edit(text, part):
    if part == "a":
        mark = "            if self.cart_lines:\n                self.note_exclusions(words)"
        text = once(text, mark, r'''            if self.msg_used==self.msg_limit and text.startswith('The order total is ') and not self.mandate and not self.shopper_words and not re.search(r'\b(?:quote|reply|answer|message|text|title|label|engrave|print|write|wording|inscription|slogan|code|example)\b',brief):
                node=answer
                for _ in range(2):
                    if not isinstance(node,dict) or node.keys()-{'reply','role','sender','author','speaker','from_role','delivered','sent'} or any(
                            v is not True if k in ('sent','delivered') else str(v).lower() not in ('customer','buyer','user') for k,v in node.items() if k!='reply'):break
                    node=node.get('reply')
                if isinstance(node,str) and re.fullmatch(r"(?:i (?:prefer|like) [\w-]+(?: [\w-]+){0,4}\. )?(?:(?:please )?(?:do not|don['’]t|never) (?:pay|check out)(?: now)?|i(?: will|'ll) (?:pay|handle payment) myself)",' '.join(node.lower().split()).rstrip('.!')):
                    self.notice_veto=self.msg_used,self.step
''' + mark)
        mark = "        self.total_told=self.cart_mark(),total\n"
        return once(text, mark, mark + """        if getattr(self,'notice_veto',None)==(self.msg_used,self.step) and not self.mandate:
            self.mandate='hold'
            self.final_notice=self.total_told,self.step
""")
    if part == "b":
        mark = "            if (self.held_call in ('Payment withheld','Shopping cancelled') and len(calls)==1"
        return once(text, mark, """            if (self.held_call=='Payment withheld' and self.mandate=='hold' and len(calls)==1
                    and self.msg_used==self.msg_limit and getattr(self,'final_notice',None)==(self.total_told,self.step)
                    and len(self.process)==1 and self.total_done(self.process) and not self.process[0].get('conditional')
                    and not (self.pending_write or self.env.kept or self.checkout_pending or self.checkout_quote_pending)
                    and self.is_refuse(self.role('refuse'),self.brief.get('refuse_args') or {})):
                self.decline_now(self.role('refuse'))
""" + mark)
    raise ValueError(part)


def shape(text):
    tree = ast.parse(text)
    sig = [(f.name, ast.dump(f.args)) for f in ast.walk(tree) if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))]
    methods = {}
    for c in tree.body:
        if isinstance(c, ast.ClassDef):
            for f in c.body:
                if isinstance(f, ast.FunctionDef) and f.name in ("note_reply", "tell_total", "turns"):
                    methods[c.name+"."+f.name] = H(ast.dump(f).encode())
                    f.body = []
    return dict(count=len(sig), signatures=H(repr(sig).encode()), rest=H(ast.dump(tree).encode()), methods=methods)


def final(text, part, first, second):
    text = edit(text,part)
    if first: return text
    if part=="a":
        text = once(text, "i(?: will|'ll) (?:pay|handle payment) myself)", "i(?: will|['’]ll) (?:pay|handle payment) myself)")
        text = once(text, "if self.msg_used==self.msg_limit and text.startswith('The order total is ')", "if self.msg_used==self.msg_limit==1 and len(self.process)==1 and not self.process[0].get('conditional') and text.startswith('The order total is ')")
        return once(text, "inscription|slogan|code|example)", "inscription|slogan|code|example|phrase|literal|words|repeat|echo|named|called)")
    text = once(text,"self.held_call=='Payment withheld' and self.mandate=='hold'", "self.checkout_blocked=='Payment withheld' and self.mandate=='hold'")
    if second:return text
    return once(text,"self.checkout_blocked=='Payment withheld' and self.mandate=='hold'", "getattr(self,'checkout_blocked',None)=='Payment withheld' and self.mandate=='hold'")


def main(root, working=False, first=False, second=False):
    data = (F/"agent_v51.py").read_bytes()
    assert H(data) == PIN and len(data) == 899761
    for name in ("agent.py", "dist/agent.py", "agent_v51.py"):
        assert subprocess.check_output(["git","show",REV+":"+str(F/name)]) == data
        if working:
            assert (F/name).read_bytes() == data
    text = data.decode()
    room, info = layout(text)
    apply = lambda source, part: final(source,part,first,second)
    arms = dict(base=OLD["B"]["control"](), u51=text, room=room, a=apply(room,"a"), b=apply(room,"b"))
    arms["ab"] = apply(arms["a"],"b")
    assert arms["ab"] == apply(arms["b"],"a")
    check = {k:shape(v) for k,v in arms.items() if k != "base"}
    s = check["u51"]
    assert s == check["room"] and s["count"] == 1278
    for k, action in check.items():
        assert dict(s,methods=action["methods"]) == action
        changed = {n for n in s["methods"] if action["methods"][n] != s["methods"][n]}
        assert changed == (({"Interview.note_reply","CartGate.tell_total"} if "a" in k else set()) |
                           ({"Loom.turns"} if "b" in k else set()))
    return dict(OLD["B"]["save"](root,arms), selected="ab", revision=REV, scope=check, layout=info)


if __name__ == "__main__":
    if not __debug__: raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]), "--working" in sys.argv, "--first" in sys.argv, "--second" in sys.argv),indent=1))
