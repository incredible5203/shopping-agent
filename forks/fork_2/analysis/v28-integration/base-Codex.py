"""Bounded source changes shared by the baseline and authority experiment."""
import ast, io, runpy, tokenize
from pathlib import Path

L = runpy.run_path(str(Path(__file__).with_name("base-literals-Codex.py")))
LOCAL = {("Loom","carry_out"):31, ("SearchQuery","value_search"):5}
KEEP_BREAKS = {
    "Request.money_reading", "SearchHunt.maker_misuse", "Interview.choice_due",
    "Interview.offer_choices", "CartGate.order_steps", "CartFit.listing_rules",
    "CartCheck.review_verdict", "CartCheck.review_problem", "CartCheck.review_requirement",
    "CartCheck.review_kind", "CartCheck.needs_named", "CartCheck.check_prompt",
    "CartCheck.verdict_listings", "Ending.ending_action", "Ending.assignments_fit",
    "Ending.quote_lines", "Ending.check_payment_scope",
}


def locations(tree):
    return {i for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef,ast.ClassDef))
            and n.name in L["AUTHORITY"] for i in range(n.lineno,n.end_lineno+1)}


def observation_names(source):
    tree = ast.parse(source)
    raw = source.encode()
    offsets = [0]
    for line in raw.splitlines(keepends=True):
        offsets.append(offsets[-1]+len(line))
    edits = []
    def add(n, old, new, skip=0):
        pos = offsets[n.lineno-1]+n.col_offset+skip
        assert raw[pos:pos+len(old)]==old
        edits.append((pos,old,new))
    for node in ast.walk(tree):
        if isinstance(node,ast.FunctionDef) and node.name=="_observation":
            add(node,b"_observation",b"_obs",4)
        if isinstance(node,ast.Name) and node.id=="_observation":
            add(node,b"_observation",b"_obs")
        if isinstance(node,ast.Name):
            assert node.id not in {"obs","_obs"}
    assert len(edits)==55
    for cls in tree.body:
        if isinstance(cls,ast.ClassDef):
            for fn in cls.body:
                pair = cls.name,getattr(fn,"name","")
                if pair in LOCAL:
                    names = [n for n in ast.walk(fn) if isinstance(n,ast.Name) and n.id=="observation"]
                    assert len(names)==LOCAL[pair]
                    for n in names:
                        add(n,b"observation",b"obs")
    assert len(edits)==55+sum(LOCAL.values())
    for pos,old,new in sorted(edits,reverse=True):
        raw = raw[:pos]+new+raw[pos+len(old):]
    return raw.decode()


def layout(source):
    tree = ast.parse(source)
    skip = locations(tree)
    lines = source.splitlines(keepends=True)
    stats = {}
    def join(i, merged, label, width):
        if i in skip or i+1 in skip or len(merged.rstrip())>width:
            return
        saved = len(lines[i-1])+len(lines[i])-len(merged)
        if saved<=0:
            return
        lines[i-1:i+1] = [merged,""]
        record = stats.setdefault(label,dict(sites=0,saved=0))
        record["sites"]+=1
        record["saved"]+=saved
    # Keep a guard and its simple exit together. Never join separate statements.
    for n in ast.walk(tree):
        if not isinstance(n,ast.If) or len(n.body)!=1 or n.orelse or n.end_lineno!=n.lineno+1:
            continue
        i = n.lineno
        a,b = lines[i-1:i+1]
        if not a.lstrip().startswith("if ") or not a.endswith(":\n") or n.body[0].lineno!=i+1:
            continue
        if b.strip() in {"continue","break","return"}:
            join(i,a[:-1]+" "+b.lstrip(),"exit",76)
        if b.strip() in {"return None","return True","return False","return ''","return []","return {}"}:
            join(i,a[:-1]+" "+b.lstrip(),"literal_exit",76)
    # Reflow only entire two-line logical statements, within the old width budget.
    # These line boundaries affect CPython jump targets and tracing instructions.
    for cls in tree.body:
        if isinstance(cls,ast.ClassDef):
            for fn in cls.body:
                if isinstance(fn,ast.FunctionDef) and cls.name+"."+fn.name in KEEP_BREAKS:
                    skip.update(range(fn.lineno,fn.end_lineno+1))
    start = None
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type in (tokenize.INDENT,tokenize.DEDENT,tokenize.NL):
            continue
        if start is None:
            start = token.start[0]
        if token.type!=tokenize.NEWLINE:
            continue
        i,start = start,None
        if token.start[0]!=i+1:
            continue
        a,b = lines[i-1:i+1]
        if not a.strip() or not b.strip() or a.rstrip().endswith("\\"):
            continue
        sep = "" if a.rstrip().endswith(("(","[","{")) or b.lstrip().startswith((")","]","}")) else " "
        join(i,a.rstrip()+sep+b.lstrip(),"continuation",165)
    result = "".join(lines)
    assert ast.dump(ast.parse(result))==ast.dump(tree)
    return result,stats


def reduce_source(source):
    shorter = L["change"](source)
    renamed = observation_names(shorter)
    result,stats = layout(renamed)
    stats.update(literals=dict(saved=len(source)-len(shorter)),observations=dict(sites=91,saved=len(shorter)-len(renamed)))
    assert len(result.encode())+sum(x["saved"] for x in stats.values())==len(source.encode())
    return result,stats
