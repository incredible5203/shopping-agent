"""Share four equivalent controller methods while retaining each controller's shape handler."""
import ast
from pathlib import Path
import runpy


def patch(src):
    # The pinned syntax comparison and alias checks run in build.neutral before this step.
    data = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'v10-plan/space/measure.py'))
    methods = data['CONDITIONAL']
    tree = ast.parse(src)
    classes = {c.name: c for c in tree.body if isinstance(c, ast.ClassDef)}
    lines = src.splitlines(keepends=True)
    for cls, handler in [('Cairn','_shape'), ('KmAsk','_km_shape')]:
        owner = classes[cls]
        assert not owner.bases and 'shape_call' not in src
        assert any(isinstance(n, ast.FunctionDef) and n.name == handler and n.lineno < owner.lineno
                   for n in tree.body)
        lines[owner.lineno-1] += f'    shape_call = staticmethod({handler})\n'
        members = {m.name:m for m in owner.body if isinstance(m, ast.FunctionDef)}
        for name in methods:
            m = members[name]
            indices = range(m.lineno-1, m.end_lineno)
            uses = [n for n in ast.walk(m) if isinstance(n, ast.Name) and n.id == handler]
            direct = [n for n in ast.walk(m) if isinstance(n, ast.Call) and n.func in uses]
            assert len(uses) == len(direct) == sum(lines[i].count(handler + '(') for i in indices) > 0
            for i in indices:
                lines[i] = lines[i].replace('_shape(', 'self.shape_call(') if cls == 'Cairn' else ''
    loop, = [s for s in tree.body if isinstance(s, ast.For) and isinstance(s.target, ast.Name)
             and s.target.id == '_name']
    assert lines[loop.lineno-1].endswith('):\n')
    lines[loop.lineno-1] = lines[loop.lineno-1][:-3] + ', ' + repr(methods)[1:] + ':\n'
    result = ''.join(lines)
    assert result.count('self.shape_call(') == 6
    return result
