"""Generate an isolated fork_3 v10 experiment. Never overwrite an existing file."""
import argparse
import ast
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
from pathlib import Path
import runpy
import sys
import tempfile

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / 'v9-build'
SPACE = HERE.parent / 'v10-plan/space'
V9 = '163faba1ddac5d1b1654c0127e3e40e82e32755df6ec2ed439d79a9894285e10'
STAGES = {'N': (), 'A': ('terminal',), 'B1': ('limits',), 'B2': ('limits','receipt','consent'),
          'AB': ('terminal','limits','receipt','consent')}


STAGES.update({name: ('room',) + modules for name, modules in STAGES.items() if name != 'N'})
STAGES['N2'] = ('room',)
STAGES.update({
    'evidence': STAGES['AB'] + ('evidence',),
    'schedule': STAGES['AB'] + ('schedule',),
    'integrated': STAGES['AB'] + ('evidence','schedule'),
    'checkout': STAGES['AB'] + ('evidence','schedule','amounts','currency'),
    'validated': STAGES['AB'] + ('evidence','schedule') + ('amounts',),
    'reviewed': STAGES['AB'] + ('evidence','schedule','review'),
})


def report(name, src):
    data = src.encode('utf-8')
    print(name, len(data), sha256(data).hexdigest(), flush=True)
    assert len(data) < 900000
    compile(src, name, 'exec')


def baseline():
    build = runpy.run_path(str(OLD / 'build.py'))
    src = build['neutral'](build['SOURCE'].read_text())
    for module in build['STAGES']['final']:
        src = runpy.run_path(str(OLD / (module + '.py')))['patch'](src)
    assert sha256(src.encode()).hexdigest() == V9
    return src


def neutral(src):
    measurement = runpy.run_path(str(SPACE / 'measure.py'))
    record = StringIO()
    with tempfile.TemporaryDirectory() as work, redirect_stdout(record):
        path = Path(work) / 'agent.py'
        path.write_text(src)
        measurement['main'](path)
    assert record.getvalue() == (SPACE / 'measurement.txt').read_text()
    shared = measurement['SHARE']
    tree = ast.parse(src)
    lines = src.splitlines(keepends=True)
    km, = [c for c in tree.body if isinstance(c, ast.ClassDef) and c.name == 'KmAsk']
    loop, = [s for s in tree.body if isinstance(s, ast.For) and isinstance(s.target, ast.Name)
             and s.target.id == '_name']
    assert loop.lineno > km.end_lineno
    assert lines[loop.lineno - 1].endswith('):\n')
    lines[loop.lineno - 1] = lines[loop.lineno - 1][:-3] + ', ' + repr(shared)[1:] + ':\n'
    for m in km.body:
        if isinstance(m, ast.FunctionDef) and m.name in shared:
            for index in range(m.lineno-1, m.end_lineno):
                lines[index] = ''
    report('methods', ''.join(lines))
    assert len(''.join(lines).encode()) == 894952
    refs = measurement['loads'](ast.parse(''.join(lines)))
    removed = set()
    for row in record.getvalue().splitlines():
        if not row.startswith(('B0 ', 'B1 ')) or not row.split()[1].isdigit():
            continue
        _, line, size, *names = row.split()
        i = int(line)-1
        assert len(lines[i].encode()) == int(size) and all(not refs[n] for n in names)
        assert not any(n in removed for n in names)
        lines[i] = ''
        removed.update(names)
    result = ''.join(lines)
    assert len(result.encode()) == 893586
    return result


def build(stage):
    src = baseline()
    report('v9', src)
    src = neutral(src)
    report('N', src)
    for module in STAGES[stage]:
        src = runpy.run_path(str(HERE / (module + '.py')))['patch'](src)
        report(module, src)
    return src


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Enable assertions')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--stage', required=True, choices=STAGES)
    args = parser.parse_args()
    output = args.output.resolve()
    assert not output.is_relative_to(HERE.parents[1])
    source = build(args.stage)
    with output.open('xb') as stream:
        stream.write(source.encode())
