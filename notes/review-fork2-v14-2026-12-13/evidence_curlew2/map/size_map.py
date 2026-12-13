"""Static size map of an agent source (parsed with ast, never executed): bytes and lines per top-level node,
classes with method counts, comment and docstring volume, and string constants longer than 400 characters.

Usage: python3 -I size_map.py AGENT.py [--top N]
"""
import ast
import io
import sys
import tokenize


def main():
    path = sys.argv[1]
    top = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[2] == '--top' else 40
    raw = open(path, 'rb').read()
    src = raw.decode('utf-8')
    lines = src.splitlines(keepends=True)
    tree = ast.parse(src)
    comment_bytes = comment_lines = 0
    for tok in tokenize.generate_tokens(io.StringIO(src).readline):
        if tok.type == tokenize.COMMENT:
            comment_bytes += len(tok.string.encode('utf-8'))
            comment_lines += 1
    doc_bytes = doc_count = 0
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef, ast.Module)):
            d = ast.get_docstring(node, clean=False)
            if d:
                doc_bytes += len(d.encode('utf-8'))
                doc_count += 1
    print(f'file {path}: {len(raw)} bytes, {len(lines)} lines')
    print(f'comments: {comment_lines} lines, {comment_bytes} bytes; docstrings: {doc_count}, {doc_bytes} bytes')
    rows = []
    long_strings = []
    for node in tree.body:
        a, b = node.lineno, node.end_lineno
        size = sum(len(l.encode('utf-8')) for l in lines[a - 1:b])
        if isinstance(node, ast.ClassDef):
            methods = sum(isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef)) for x in node.body)
            rows.append((size, f'class {node.name}', a, b, methods))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            rows.append((size, f'def {node.name}', a, b, 0))
        elif isinstance(node, ast.Assign):
            names = ','.join(t.id for t in node.targets if isinstance(t, ast.Name))
            rows.append((size, f'assign {names}', a, b, 0))
            for sub in ast.walk(node.value):
                if isinstance(sub, ast.Constant) and isinstance(sub.value, str) and len(sub.value) > 400:
                    long_strings.append((len(sub.value), names, a))
    classes = [r for r in rows if r[1].startswith('class ')]
    funcs = [r for r in rows if r[1].startswith('def ')]
    assigns = [r for r in rows if r[1].startswith('assign ')]
    print(f'top level: {len(classes)} classes ({sum(r[0] for r in classes)} bytes, {sum(r[4] for r in classes)} methods), '
          f'{len(funcs)} functions ({sum(r[0] for r in funcs)} bytes), {len(assigns)} assignments ({sum(r[0] for r in assigns)} bytes)')
    print('largest classes:')
    for size, name, a, b, m in sorted(classes, reverse=True)[:top]:
        print(f'  {name:28s} lines {a}-{b} ({b - a + 1}), {size} bytes, {m} methods')
    print(f'string constants over 400 chars: {len(long_strings)}, {sum(n for n, _, _ in long_strings)} chars')
    for n, name, a in sorted(long_strings, reverse=True):
        print(f'  {name:28s} line {a}: {n} chars')


if __name__ == '__main__':
    main()
