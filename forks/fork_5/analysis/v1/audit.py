"""Read-only comparison of the candidate, inherited public contents and local peers."""
import ast
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import tempfile

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
ROOT = FORK.parents[1]
sys.path[:0] = [str(ROOT/"forks"/line/"analysis/tools") for line in ("fork_1","fork_2")]
import team_check
from source_similarity import reachable
import candidate_structure as cs

def digest(data):
    return sha256(data).hexdigest()

def fingerprints(data):
    tree = ast.parse(data.decode("utf-8"))
    funcs, called, roots = reachable(tree)
    nodes = roots + [funcs[k] for k in sorted(called)]
    blocks, words, shapes = set(),set(),set()
    for node in ast.walk(tree):
        if isinstance(node,ast.Constant) and isinstance(node.value,str):
            for line in node.value.splitlines():
                line = ' '.join(line.casefold().split())
                if len(line) >= 80:
                    blocks.add(digest(line.encode()))
    for item in nodes:
        for node in ast.walk(item):
            if isinstance(node,ast.Constant) and isinstance(node.value,str) and len(node.value)>=200:
                words.update(cs.shingles(re.findall(r'\w+',node.value.casefold()),7))
    names = [(k,func) for k,func in funcs.items() if sum(1 for _ in ast.walk(func))>=25]
    cs.CanonicalStructure().visit(tree)
    functions = defaultdict(list)
    for k,node in names:
        functions[digest(ast.dump(node).encode())].append(k)
    for node in nodes:
        shapes.update(cs.shingles([type(n).__name__ for n in ast.walk(node)],12))
    def keys(shingles):
        return sorted(digest(' '.join(t).encode())[:24] for t in shingles)
    return dict(words=keys(words),shapes=keys(shapes),paragraphs=sorted(blocks),functions=functions,
                called=sorted(called),total=len(funcs))

def files():
    for label,rev,path in team_check.SUBMITTED:
        yield label,team_check.git_bytes(rev,path)
    paths={ROOT/f for f in team_check.CURRENT}
    for pattern in ("xfamily/*/agent_v*.py","miners/*/agent*.py","miners/*/controls/*/agent*.py",
                    "miners/*/baselines/*/agent*.py","implementations/*/*.py","release/*/agent.py",
                    "notes/submissions/*/agent*.py","winners/**/agent.py"):
        paths.update(ROOT.glob(pattern))
    for line in (ROOT/"forks").glob("fork_*"):
        if line != FORK:
            for pattern in ("agent*.py","dist/agent.py","control/agent*.py","candidates/*/agent.py",
                            "analysis/v*-build/agent_v*.py","analysis/v*-prep/*-trial/v*.py"):
                paths.update(line.glob(pattern))
    for path in sorted(paths):
        if path.is_file():
            yield str(path.relative_to(ROOT)), path.read_bytes()

def make_entry(pair):
    target, raw = pair
    try:
        index = fingerprints(raw)
    except (SyntaxError, UnicodeDecodeError, ValueError) as exc:
        index = dict(error=type(exc).__name__)
    with tempfile.NamedTemporaryFile('w',dir=target.parent,delete=False) as t:
        json.dump(index,t)
    Path(t.name).replace(target)

def inspect():
    raw=(FORK/"agent.py").read_bytes()
    base=(FORK/"agent_v0.py").read_bytes()
    assert len(raw)<900000 and digest(base)=="ef21166ac98cdd9c8e69317156940a14f0170ae1789848bb7cdfb3f1b8fafa49"
    mine,old=fingerprints(raw),fingerprints(base)
    def methods(src):
        nodes,_,_=reachable(ast.parse(src))
        return {k:digest(ast.dump(v).encode()) for k,v in nodes.items()}
    new,prior=methods(raw),methods(base)
    changed={k for k in new if new[k]!=prior.get(k)}
    cache_key=digest(Path(__file__).read_bytes()+Path(cs.__file__).read_bytes()+Path(sys.modules['source_similarity'].__file__).read_bytes())
    cache=Path(tempfile.gettempdir())/("cart-comparisons-"+cache_key[:18])
    cache.mkdir(exist_ok=True,mode=0o700)
    paths=defaultdict(list)
    pending={}
    for label, content in files():
        h=digest(content)
        paths[h].append(label)
        if not (cache/h).exists():
            pending[cache/h]=content
    if pending:
        with ProcessPoolExecutor(max_workers=5) as pool:
            list(pool.map(make_entry,pending.items()))
    rows=[]
    new_fns=set(mine['functions'])-set(old['functions'])
    new_prompts=set(mine['paragraphs'])-set(old['paragraphs'])
    def ratio(a,b):
        return round(a/b,6) if b else None
    def counts(index):
        return Counter({h:len(set(names)&set(index["called"])) for h,names in index["functions"].items()})
    own=counts(mine)
    for h,labels in sorted(paths.items()):
        peer=json.loads((cache/h).read_bytes())
        row=dict(paths=sorted(labels),sha256=h)
        rows.append(row)
        if "error" in peer:
            row.update(peer)
            continue
        for field in ('shapes','words'):
            left,right=set(mine[field]),set(peer[field])
            n=len(left&right)
            row[field]=dict(jaccard=ratio(n,len(left|right)),candidate_contained=ratio(n,len(left)),peer_contained=ratio(n,len(right)))
        theirs=counts(peer)
        row.update(identical_functions=sum(k*theirs[t] for t,k in own.items()),
                   new_function_matches=sorted(n for x in new_fns.intersection(peer["functions"]) for n in mine["functions"][x]),
                   new_paragraph_matches=sorted(new_prompts.intersection(peer["paragraphs"])))
    return dict(bytes=len(raw),sha256=digest(raw),reference=digest(base),changed=sorted(changed),
                newly_dead=sorted((set(old['called']) & new.keys())-set(mine['called'])),
                changes_unreachable=sorted(changed-set(mine['called'])),removed=sorted(prior.keys()-new.keys()),
                reachable=len(mine['called']),total=mine['total'],paths=sum(map(len,paths.values())),
                peers=len(rows),unparsed=[r["paths"] for r in rows if "error" in r],
                new_matches=[r["paths"] for r in rows if r.get("new_function_matches") or r.get("new_paragraph_matches")],
                comparisons=rows)

if __name__=="__main__":
    result=inspect()
    print(json.dumps(result,indent=1,sort_keys=True))
    assert not result['changes_unreachable'] and not result['newly_dead']
    assert not any(not path.startswith('winners/') for row in result['new_matches']+result['unparsed'] for path in row)
