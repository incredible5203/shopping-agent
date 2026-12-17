"""Reclaim non-runtime local type declarations and eight shared string literals."""
import ast
from collections import Counter
import types


def code_facts(code):
    return (code.co_name, code.co_code, code.co_names, code.co_varnames,
            code.co_cellvars, code.co_freevars, code.co_flags, code.co_argcount,
            code.co_kwonlyargcount, code.co_posonlyargcount,
            getattr(code, 'co_exceptiontable', None),
            tuple(code_facts(x) if isinstance(x, types.CodeType) else x for x in code.co_consts))


def patch(src):
    tree = ast.parse(src)
    lines = src.encode().splitlines(keepends=True)
    # Function-local value annotations have no runtime representation.
    count = 0
    for node in ast.walk(tree):
        if not isinstance(node, ast.AnnAssign) or node.col_offset == 0:
            continue
        assert node.value is not None and node.target.end_lineno == node.annotation.end_lineno
        i = node.target.end_lineno - 1
        a, b = node.target.end_col_offset, node.annotation.end_col_offset
        assert lines[i][a:b].startswith(b': ')
        lines[i] = lines[i][:a] + lines[i][b:]
        count += 1
    assert count == 436 - sum(isinstance(n, ast.AnnAssign) for n in tree.body)
    plain = b''.join(lines).decode()
    assert code_facts(compile(plain, '', 'exec')) == code_facts(compile(src, '', 'exec'))
    stores = Counter(n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)))
    constants = {n.targets[0].id: n for n in tree.body if isinstance(n, ast.Assign)
                 and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
                 and isinstance(n.value, ast.Constant) and type(n.value.value) is str
                 and len(n.value.value) > 50 and n.lineno == n.end_lineno}
    for key, node in constants.items():
        name = 'KM_' + key
        later = constants.get(name)
        if later and later.value.value == node.value.value:
            assert stores[key] == stores[name] == 1 and node.lineno < later.lineno
            lines[later.lineno-1] = f'{name} = {key}\n'.encode()
    result = b''.join(lines)
    assert len(plain.encode()) - len(result) == 849
    return result.decode()
