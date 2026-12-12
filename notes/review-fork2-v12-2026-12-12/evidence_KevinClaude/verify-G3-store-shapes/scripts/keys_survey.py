"""Enumerate every field key (with value types) in every observation of races 49-51, by race and tool.
Dict observations are walked recursively; 'key: value | key: value' strings are parsed too."""
import collections, json, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/scripts')
from load import *

ROWKV = re.compile(r'(?:^|\| )([A-Za-z_][A-Za-z0-9_ ]{0,40}): ')

def vtype(v):
    if isinstance(v, bool): return 'bool'
    if isinstance(v, int): return 'int'
    if isinstance(v, float): return 'float'
    if v is None: return 'null'
    if isinstance(v, str): return 'str'
    if isinstance(v, list): return 'list'
    if isinstance(v, dict): return 'dict'
    return type(v).__name__

def strtype(s):
    s = s.strip()
    if s in ('True', 'False'): return 'bool-str'
    if re.fullmatch(r'-?\d+', s): return 'int-str'
    if re.fullmatch(r'-?\d+\.\d+', s): return 'float-str'
    if s == 'None': return 'null-str'
    return 'str'

def walk(o, path, out, tool):
    if isinstance(o, dict):
        for k, v in o.items():
            out[(tool, path + '.' + k)][vtype(v)] += 1
            walk(v, path + '.' + k, out, tool)
    elif isinstance(o, list):
        for x in o:
            walk(x, path + '[]', out, tool)
    elif isinstance(o, str) and re.match(r'^(id|pid_ref|catalog_pid|sku|pid)[a-z_]*: ', o):
        # row text: split on ' | ' and parse 'key: value'
        parts = o.split(' | ')
        for p in parts:
            m = re.match(r'([A-Za-z_][A-Za-z0-9_ ]{0,40}): (.*)$', p, re.S)
            if m:
                out[(tool, path + '{row}.' + m.group(1))][strtype(m.group(2)[:40])] += 1

for race in ['49', '50', '51']:
    out = collections.defaultdict(collections.Counter)
    for a, gi, it, b in episodes(race):
        if b is None: continue
        for s in b.get('interaction') or []:
            for c in s.get('calls') or []:
                walk(c.get('observation'), '', out, c.get('tool_name'))
    pickle.dump(dict(out), open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/out/keys_{race}.pkl', 'wb'))
    print('== race', race, 'distinct (tool,key)', len(out))
