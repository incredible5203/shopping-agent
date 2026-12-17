"""Reproduce the numeric reserve and challenge its store order, constants, code and CPU cost."""
import ast
from collections import Counter
import dis
import json
from pathlib import Path
import runpy
from statistics import median
import sys
import tempfile
from time import process_time_ns
from types import CodeType


HERE = Path(__file__).resolve().parent
R = runpy.run_path(str(HERE/"reserve-Codex.py"))
F = runpy.run_path(str(HERE.parent/"v27-build/independent-Codex.py"))["F"]
STEPS = (-5, -1, 0, *range(1,151), 255, 256, 511, 2048, 10**8)
SHORT = R["START"]


def code_units(s):
    def visit(c):
        yield c
        for const in c.co_consts:
            if isinstance(const, CodeType):
                yield from visit(const)
    return list(visit(compile(s,"<agent>","exec")))


def typed(v):
    if isinstance(v,CodeType):
        return "code",v.co_qualname
    return type(v).__name__,repr(v)


def normalize(c,base,sites,after):
    instructions = list(dis.get_instructions(c))
    fields = {r["after" if after else "before"]+base:r for r in sites}
    output, destinations, branches = [], {}, []
    i = 0
    while i < len(instructions):
        op = instructions[i]
        destinations[op.offset] = len(output)
        line = op.positions.lineno
        if op.opname == "LOAD_CONST" and line in fields:
            item = fields.pop(line)
            names,values = item["names"],item["values"]
            checks = []
            if after:
                checks.extend([("LOAD_CONST",typed(tuple(values))),("UNPACK_SEQUENCE",len(values))])
            for name,value in zip(names,values,strict=True):
                if not after:
                    checks.append(("LOAD_CONST",typed(value)))
                checks.extend([("LOAD_FAST","self"),("STORE_ATTR",name)])
            segment = instructions[i:i+len(checks)]
            assert not any(x.is_jump_target for x in segment[1:])
            assert [(x.opname,typed(x.argval) if x.opname=="LOAD_CONST" else x.argval) for x in segment] == checks
            assert len(checks) <= 3*len(names)
            output.append(("STORES",[(k,typed(v)) for k,v in zip(names,values,strict=True)]))
            i += len(checks)
            continue
        if op.opcode in dis.hasjabs or op.opcode in dis.hasjrel:
            branches.append((len(output),op.argval))
            output.append((op.opname,None))
        elif op.opcode in dis.hasconst:
            output.append((op.opname,typed(c.co_consts[op.arg])))
        else:
            output.append((op.opname,op.arg))
        i += 1
    assert not fields
    return output, [(start,destinations[end]) for start,end in branches]


def check_code(s,t,sites):
    before,after = code_units(s),code_units(t)
    base = s[:s.index(SHORT)].count("\n")
    methods = {}
    unchanged = 0
    for x,y in zip(before,after,strict=True):
        for attr in ("co_qualname","co_flags","co_argcount","co_posonlyargcount","co_kwonlyargcount",
                     "co_nlocals","co_names","co_varnames","co_freevars","co_cellvars","co_exceptiontable"):
            assert getattr(x,attr)==getattr(y,attr),(x.co_qualname,attr)
        if x.co_code==y.co_code:
            assert x.co_stacksize==y.co_stacksize and list(map(typed,x.co_consts))==list(map(typed,y.co_consts))
            unchanged += 1
            continue
        assert y.co_qualname.startswith("_Limits.") and not x.co_exceptiontable
        scope = [r for r in sites if r["method"]==x.co_name]
        assert scope
        old,branches = normalize(x,base,scope,False)
        assert normalize(y,base,scope,True)==(old,branches)
        count = [len(list(dis.get_instructions(v))) for v in (x,y)]
        assert count[0]-count[1]==sum(len(row["names"])-2 for row in scope)
        methods[x.co_name] = dict(groups=len(scope),stack=[x.co_stacksize,y.co_stacksize],
                                  branches=len(branches),instructions=count)
    assert sum(m["groups"] for m in methods.values())==len(sites)
    return dict(other_code_objects=unchanged,methods=methods,
                removed_instructions=sum(r["instructions"][0]-r["instructions"][1] for r in methods.values()))


def probe(cls,steps,stop=-1,reset=False):
    written = []
    class Halt(Exception):
        pass
    class Watch(cls):
        def __setattr__(self,key,value):
            written.append((key,typed(value)))
            if len(written)==stop:
                raise Halt
            super().__setattr__(key,value)
    obj = Watch.__new__(Watch)
    try:
        cls.__init__(obj,steps)
        if reset:
            obj.set_times(steps+1)
            obj.set_routine_steps()
            obj.set_keeps(steps+1)
            obj.set_sweep_limits()
            cls.__init__(obj,steps-1)
        assert stop<0
    except Halt:
        assert stop>0 and len(written)==stop
    state = [(k,typed(v)) for k,v in vars(obj).items()]
    return written,state


def cpu(classes):
    repeats = 1000
    def measure(cls):
        begin = process_time_ns()
        for i in range(repeats):
            cls(i%101)
        return round((process_time_ns()-begin)/repeats,3)
    for cls in classes:
        measure(cls)
    records = []
    for j in range(60):
        pair = [None,None]
        for k in (j%2,1-j%2):
            pair[k] = measure(classes[k])
        records.append(pair)
    return dict(unit="CPU nanoseconds per constructor",repeats_per_batch=repeats,
                median=[round(median(r[k] for r in records),3) for k in (0,1)],
                paired_delta=round(median(b-a for a,b in records),3),batches=records)


def check_runtime(paths):
    modules = [F["load"](str(p))[0] for p in paths]
    a,b,w = [m._Limits for m in modules]
    def strings(m):
        return {k:v for k,v in vars(m).items() if k.isupper() and isinstance(v,str)}
    assert strings(modules[0])==strings(modules[1])
    counts = Counter()
    for step in STEPS:
        for reset in (False,True):
            expected = probe(a,step,reset=reset)
            assert probe(b,step,reset=reset)==expected
            counts["initial_or_reset"] += 1
            counts["matched_store_events"] += len(expected[0])
            counts["swapped_detected"] += probe(w,step,reset=reset)!=expected
    for step in (0,59,60,61):
        for stop in range(1,len(probe(a,step)[0])+1):
            assert probe(a,step,stop)==probe(b,step,stop)
            counts["interrupted_stores"] += 1
    assert counts["swapped_detected"]==counts["initial_or_reset"]
    return dict(fields=len(probe(a,60)[1]),matched_runtime_strings=len(strings(modules[0])),
                **counts,timing=cpu((a,b)))


def main(source):
    assert R["digest"](source)==R["PIN"]
    candidate,sites = R["reduce_limits"](source)
    assert candidate==R["change"](source)
    assert len(source.encode())==899974 and len(candidate.encode())==899310
    end = R["END"]
    split = lambda s:s[s.index(SHORT):s.index(end)]
    assert source.replace(split(source),split(candidate),1)==candidate
    first = sites[0]
    lines = split(candidate).splitlines(keepends=True)
    pos = first["after"]-1
    left,values = lines[pos].rstrip().split(" = ")
    sequence = values.split(", ")
    sequence[0],sequence[1] = sequence[1],sequence[0]
    lines[pos] = left+" = "+", ".join(sequence)+"\n"
    bad = candidate.replace(split(candidate),"".join(lines),1)
    assert bad!=candidate
    try:
        R["verify_ast"](split(source),split(bad),sites)
    except AssertionError:
        pass
    else:
        raise AssertionError("inverse missed swapped stores")
    code = check_code(source,candidate,sites)
    try:
        check_code(source,bad,sites)
    except AssertionError:
        pass
    else:
        raise AssertionError("instruction test missed swapped stores")
    with tempfile.TemporaryDirectory() as tmp:
        paths = []
        for label,text in (("current",source),("trial",candidate),("swapped",bad)):
            path = Path(tmp)/(label+".py")
            path.write_text(text)
            paths.append(path)
        runtime = check_runtime(paths)
    return dict(control=R["PIN"],candidate=R["digest"](candidate),bytes=len(candidate.encode()),
                saved=len(source.encode())-len(candidate.encode()),room=899999-len(candidate.encode()),
                source_and_ast_inverse=True,python=sys.version.split()[0],code=code,runtime=runtime,
                groups=len(sites),store_count=sum(len(r["names"]) for r in sites),sites=sites)


if __name__=="__main__":
    path = Path(sys.argv[1]) if len(sys.argv)>1 else R["FORK"]/"agent.py"
    print(json.dumps(main(path.read_text()),indent=2))
