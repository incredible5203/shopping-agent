"""Bounded local structural comparisons; never a server originality verdict."""
from __future__ import annotations

import argparse
import ast
import copy
import hashlib
import itertools
import json
from pathlib import Path
import re


class CanonicalStructure(ast.NodeTransformer):
    def visit_Name(self, node):
        node.id = "_"
        return node

    def visit_arg(self, node):
        node.arg, node.annotation = "_", None
        return node

    def visit_Attribute(self, node):
        self.generic_visit(node)
        node.attr = "_"
        return node

    def visit_Constant(self, node):
        node.value = "<" + type(node.value).__name__ + ">"
        return node

    def visit_FunctionDef(self, node):
        self.generic_visit(node)
        node.name, node.returns, node.decorator_list = "_", None, []
        if node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant):
            node.body = node.body[1:]
        return node

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node):
        self.generic_visit(node)
        node.name, node.decorator_list = "_", []
        return node

    def visit_keyword(self, node):
        self.generic_visit(node)
        node.arg = "_" if node.arg else None
        return node

    def visit_alias(self, node):
        # Keep the actual imported module/symbol; normalize its local binding.
        node.asname = "_"
        return node

    def visit_ExceptHandler(self, node):
        self.generic_visit(node)
        node.name = "_" if node.name else None
        return node

    def visit_Global(self, node):
        node.names = ["_" for _ in node.names]
        return node

    visit_Nonlocal = visit_Global

    def visit_MatchAs(self, node):
        self.generic_visit(node)
        node.name = "_" if node.name else None
        return node

    visit_MatchStar = visit_MatchAs

    def visit_MatchMapping(self, node):
        self.generic_visit(node)
        node.rest = "_" if node.rest else None
        return node


def canonical(source: bytes) -> ast.AST:
    return CanonicalStructure().visit(ast.parse(source.decode("utf-8", errors="strict")))


def architecture_hash(source: bytes) -> str:
    return hashlib.sha256(ast.dump(canonical(source), include_attributes=False).encode()).hexdigest()


def shingles(values, width):
    return {tuple(values[index:index+width]) for index in range(max(0, len(values)-width+1))}


def audit(rows, root: Path) -> dict:
    details, internal = {}, {}
    for row in rows:
        payload = (root / row["artifact"]).read_bytes()
        tree = ast.parse(payload.decode("utf-8", errors="strict"))
        normalized = canonical(payload)
        structures = shingles([type(node).__name__ for node in ast.walk(normalized)], 12)
        functions = {}
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and sum(1 for _ in ast.walk(node)) >= 25:
                normalized_function = CanonicalStructure().visit(copy.deepcopy(node))
                digest = hashlib.sha256(ast.dump(normalized_function, include_attributes=False).encode()).hexdigest()
                functions.setdefault(digest, []).append(node.name)
        prompts = "\n".join(node.value for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str) and len(node.value) >= 200)
        prompt_words = re.findall(r"\w+", prompts.casefold())
        key = row["family"] + "." + row["slot"]
        details[key] = {"artifact": row["artifact"], "family": row["family"], "slot": row["slot"], "bytes": len(payload),
                        "sha256": hashlib.sha256(payload).hexdigest(), "normalized_ast_sha256": architecture_hash(payload),
                        "ast_nodes": sum(1 for _ in ast.walk(tree)), "functions_considered": sum(map(len, functions.values())),
                        "prompt_characters": len(prompts)}
        internal[key] = (structures, functions, shingles(prompt_words, 7))
    pairs = []
    for left, right in itertools.combinations(details, 2):
        a, fa, pa = internal[left]
        b, fb, pb = internal[right]
        shared = set(fa) & set(fb)
        pairs.append({"left": left, "right": right, "within_family": details[left]["family"] == details[right]["family"],
                      "structural_containment_left": round(len(a & b)/len(a), 6) if a else None,
                      "structural_containment_right": round(len(a & b)/len(b), 6) if b else None,
                      "structural_jaccard": round(len(a & b)/len(a | b), 6) if a | b else None,
                      "identical_normalized_function_pairs": sum(len(fa[key])*len(fb[key]) for key in shared),
                      "identical_function_examples": [{"left": fa[key], "right": fb[key]} for key in sorted(shared)[:10]],
                      "prompt_word_shingle_jaccard": round(len(pa & pb)/len(pa | pb), 6) if pa | pb else None})
    hashes = [row["normalized_ast_sha256"] for row in details.values()]
    return {"scope": "All local candidate pairs; identifier/literal normalization and code/prompt fingerprints only. Does not reproduce ORO's detector or prove originality, reachability, performance or acceptance.",
            "structural_shingle_width": 12, "prompt_word_shingle_width": 7, "minimum_function_nodes": 25,
            "whole_file_includes_unreachable_code": True, "server_threshold_known": False,
            "distinct_normalized_architectures": len(set(hashes)), "candidate_count": len(rows),
            "pair_count": len(pairs), "files": details, "pairs": pairs}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default="miners/six-candidates.json")
    parser.add_argument("--output", help="Write the local evidence JSON; otherwise print it.")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    rows = json.loads((root / args.manifest).read_bytes())["candidates"]
    encoded = json.dumps(audit(rows, root), indent=2) + "\n"
    if args.output:
        (root / args.output).write_text(encoded)
    else:
        print(encoded)
