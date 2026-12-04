"""Structural-independence check (compliance review, read-only).

Identifiers, attribute names and literals are normalized away, so renaming or
reordering cannot hide copied logic. Reports (a) whole-file structural shingle
containment, (b) functions whose normalized body matches a function in another
file, and (c) long string-literal (prompt) overlap. Nothing is executed.
"""
import ast
import difflib
import hashlib
import json
import sys
from collections import defaultdict

FILES = dict(arg.split('=', 1) for arg in sys.argv[1:])
K = 12  # shingle length over statement-level structure tokens
MIN_NODES = 25  # ignore trivial helpers when matching whole functions


class Normalize(ast.NodeTransformer):
    def visit_Name(self, node):
        return ast.copy_location(ast.Name(id='_', ctx=node.ctx), node)

    def visit_arg(self, node):
        node.arg, node.annotation = '_', None
        return node

    def visit_Attribute(self, node):
        self.generic_visit(node)
        node.attr = '_'
        return node

    def visit_Constant(self, node):
        kind = 'S' if isinstance(node.value, str) else 'B' if isinstance(node.value, bool) else 'N' if isinstance(node.value, (int, float)) else 'O'
        return ast.copy_location(ast.Constant(value=kind), node)

    def visit_FunctionDef(self, node):
        self.generic_visit(node)
        node.name, node.returns, node.decorator_list = '_', None, []
        return node

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node):
        self.generic_visit(node)
        node.name, node.decorator_list = '_', []
        return node

    def visit_keyword(self, node):
        self.generic_visit(node)
        node.arg = '_' if node.arg else None
        return node


def tokens(tree):
    return [type(node).__name__ for node in ast.walk(tree)]


def shingles(seq):
    return {hashlib.blake2b(' '.join(seq[i:i + K]).encode(), digest_size=8).hexdigest() for i in range(max(0, len(seq) - K + 1))}


def functions(tree):
    out = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            size = sum(1 for _ in ast.walk(node))
            if size >= MIN_NODES:
                norm = ast.dump(Normalize().visit(ast.parse(ast.unparse(node))), include_attributes=False)
                out.append((node.name, size, hashlib.sha256(norm.encode()).hexdigest(), norm))
    return out


def long_strings(tree):
    texts = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and len(node.value) >= 200:
            texts.append(node.value)
    return '\n'.join(texts)


data = {}
for label, path in FILES.items():
    tree = ast.parse(open(path).read())
    normalized = Normalize().visit(ast.parse(ast.unparse(tree)))
    data[label] = {'shingles': shingles(tokens(normalized)), 'functions': functions(tree), 'prompts': long_strings(tree), 'nodes': sum(1 for _ in ast.walk(tree))}

labels = list(FILES)
report = {'k': K, 'min_function_nodes': MIN_NODES, 'files': {l: {'ast_nodes': data[l]['nodes'], 'functions_considered': len(data[l]['functions']), 'prompt_chars': len(data[l]['prompts'])} for l in labels}, 'pairs': {}}
for i, a in enumerate(labels):
    for b in labels[i + 1:]:
        sa, sb = data[a]['shingles'], data[b]['shingles']
        inter = len(sa & sb)
        hashes_b = defaultdict(list)
        for name, size, digest, _ in data[b]['functions']:
            hashes_b[digest].append(name)
        exact = [(name, size, hashes_b[digest]) for name, size, digest, _ in data[a]['functions'] if digest in hashes_b]
        near = []
        norms_b = [(name, norm) for name, _, _, norm in data[b]['functions']]
        for name, size, digest, norm in data[a]['functions']:
            if digest in hashes_b or size < 60:
                continue
            best = max(((difflib.SequenceMatcher(None, norm, other, autojunk=False).quick_ratio(), oname) for oname, other in norms_b), default=(0, ''))
            if best[0] >= 0.9:
                ratio = difflib.SequenceMatcher(None, norm, dict(norms_b)[best[1]], autojunk=False).ratio()
                if ratio >= 0.85:
                    near.append((name, size, best[1], round(ratio, 3)))
        pa, pb = data[a]['prompts'], data[b]['prompts']
        prompt_ratio = difflib.SequenceMatcher(None, pa, pb, autojunk=False).ratio() if pa and pb and len(pa) + len(pb) < 120000 else None
        report['pairs'][f'{a} vs {b}'] = {
            'structural_containment_a_in_b': round(inter / len(sa), 3) if sa else None,
            'structural_containment_b_in_a': round(inter / len(sb), 3) if sb else None,
            'structural_jaccard': round(inter / len(sa | sb), 3) if sa | sb else None,
            'identical_normalized_functions': len(exact),
            'identical_function_names_sample': [(n, s, m[:2]) for n, s, m in exact[:12]],
            'near_identical_functions(>=0.85)': near[:12],
            'prompt_text_similarity': None if prompt_ratio is None else round(prompt_ratio, 3),
        }
print(json.dumps(report, indent=1))
