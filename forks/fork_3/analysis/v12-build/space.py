"""Remove internal signature metadata only. Retain the entry point, data records and decorated functions."""
import ast


def strip(tree):
    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef) or fn.decorator_list or fn.name == 'agent_main' or fn.name.startswith('__'):
            continue
        if fn.returns:
            yield fn.returns, b' -> '
            fn.returns = None
        for param in ast.walk(fn.args):
            if isinstance(param, ast.arg) and param.annotation:
                yield param.annotation, b': '
                param.annotation = None


def patch(source):
    tree = ast.parse(source)
    assert source.startswith('from __future__ import annotations')
    assert all(term not in source for term in ('__annotations__', 'get_type_hints', 'inspect.signature'))
    lines = source.encode().splitlines(keepends=True)
    # Byte offsets are UTF-8. Work right to left without restyling the source.
    edits = list(strip(tree))
    for node, prefix in sorted(edits, key=lambda x:(x[0].lineno, x[0].col_offset), reverse=True):
        assert node.lineno == node.end_lineno
        i = node.lineno - 1
        start = node.col_offset - len(prefix)
        assert lines[i][start:node.col_offset] == prefix
        lines[i] = lines[i][:start] + lines[i][node.end_col_offset:]
    result = b''.join(lines).decode()
    assert ast.dump(ast.parse(result)) == ast.dump(tree)
    return result
