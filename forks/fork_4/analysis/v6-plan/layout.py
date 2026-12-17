"""Derive readable size-only tiers. Never write working or frozen files."""
import ast
from collections import Counter
from functools import cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import types

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
ROOT = FORK.parents[1]
BUILD = '16531ebbd18bfb9d195cb27d45ab7217487c7c57'
PIN = '36e58fd653f5e3041bc779b36a9594e7069855d37af775e252f959481f683e3e'
TMP = Path('/tmp/oro-f4-v1')
TIERS = ('generator','result','assignment','negation')


@cache
def control():
    for name in ('agent.py','dist/agent.py'):
        raw = subprocess.check_output(['git','show',BUILD+':forks/fork_4/'+name], cwd=ROOT)
        assert len(raw) == 899995 and sha256(raw).hexdigest() == PIN
    return raw.decode()


def locations(text):
    lines = text.encode().splitlines(keepends=True)
    found = {}

    def add(n, kind, around=False):
        if n.lineno != n.end_lineno:
            return
        i = n.lineno-1
        line = lines[i]
        a, b = n.col_offset-int(around), n.end_col_offset+int(around)-1
        if a < 1 or line[a:a+1] != b'(' or line[b:b+1] != b')':
            return
        if kind == 'generator' and (line[a-1:a] != b'(' or line[b+1:b+2] != b')'):
            return
        if kind != 'generator' and line[a-1:a] != b' ':
            return
        for col in (a,b):
            assert (i,col) not in found
            found[i,col] = kind

    for n in ast.walk(ast.parse(text)):
        if isinstance(n,ast.Call) and len(n.args)==1 and not n.keywords and isinstance(n.args[0],ast.GeneratorExp):
            add(n.args[0], 'generator')
        if isinstance(n,(ast.Return, ast.Assign)) and isinstance(n.value,ast.Tuple) and len(n.value.elts)>1:
            add(n.value, 'result' if isinstance(n,ast.Return) else 'assignment')
        if isinstance(n,ast.BoolOp):
            for item in n.values:
                if isinstance(item,ast.UnaryOp) and isinstance(item.op,ast.Not):
                    add(item,'negation',True)
    return lines,found


def apply(lines,found,depth):
    result = list(lines)
    edits = {}
    for (row,col),kind in found.items():
        if kind in TIERS[:depth]:
            edits.setdefault(row,set()).add(col)
    for row,columns in edits.items():
        result[row] = bytes(c for i,c in enumerate(lines[row]) if i not in columns)
    return b''.join(result).decode()


@cache
def tier(depth):
    assert 0 <= depth <= len(TIERS)
    return apply(*locations(control()),depth) if depth else control()


def equal_code(x,y):
    # Source columns can differ. The executed instructions, literals and exception regions must match.
    attrs = ('co_code','co_names','co_varnames','co_argcount','co_posonlyargcount','co_kwonlyargcount',
             'co_nlocals','co_flags','co_cellvars','co_freevars','co_stacksize','co_exceptiontable',
             'co_name','co_qualname','co_firstlineno')
    return (all(getattr(x,k)==getattr(y,k) for k in attrs) and list(x.co_lines())==list(y.co_lines())
        and len(x.co_consts)==len(y.co_consts) and all(type(a) is type(b) and (
            equal_code(a,b) if isinstance(a,types.CodeType) else a==b) for a,b in zip(x.co_consts,y.co_consts)))


def equivalent(before, after):
    return (ast.dump(ast.parse(before))==ast.dump(ast.parse(after))
            and equal_code(compile(before,'agent.py','exec'), compile(after,'agent.py','exec')))


def measure():
    base = control()
    lines,found = locations(base)
    totals = Counter(found.values())
    result = {}
    for depth,key in enumerate(TIERS,1):
        variant = apply(lines,found,depth)
        assert equivalent(base, variant),key
        raw = variant.encode()
        result[key] = dict(depth=depth, pairs=totals[key]//2, bytes=len(raw), usable=899999-len(raw),
                           sha256=sha256(raw).hexdigest(), ast_and_instructions_equal=True)
    wrong = variant.replace("self.stale_order==self.cart_lines","self.stale_order!=self.cart_lines",1)
    assert wrong!=variant and not equivalent(base,wrong)
    return dict(build=BUILD, pin=PIN, tiers=result, inverted_hold_rejected=True)


if __name__ == '__main__':
    assert __debug__
    print(json.dumps(measure(), indent=2, sort_keys=True))
