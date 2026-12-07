"""Traced in-process replacement for Kevin's blocked live/matrix.py utilities.

Usage (inside a paired tree): r17_live_matrix.py ROUND CHUNK CHUNKS
  ROUND = r16-497a90f0 (review-mixed/live) or r17-e8bb2e5b (review-mixed/live16).

matrix.py builds a literal configuration grid, then spawns `one.py <cfg-json>`
per configuration (child process: quarantine-blocked) and rewrites matrix.jsonl
in the archive. This entrypoint executes ONLY matrix.py's top-level statements
that precede `def go` (imports, constants and the literal `cfgs` loops; no
subprocess call, no write), then runs one.py's unmodified body in this process
for each configuration of the requested chunk via runpy with argv
[one.py, cfg-json], marking each configuration for the tracer. The extracted
statements' SHA-256 and the configuration list are printed.
"""
import ast
import hashlib
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import paired_tracer as tracer

FOLDERS = {"r16-497a90f0": "review-mixed/live", "r17-e8bb2e5b": "review-mixed/live16"}


def configurations(matrix: Path):
    tree = ast.parse(matrix.read_text())
    prefix = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            break
        prefix.append(node)
    for node in prefix:  # audited: only imports, assignments and the literal cfgs loops
        for call in ast.walk(node):
            if isinstance(call, ast.Attribute) and call.attr in ("run", "Popen", "write", "open", "system"):
                raise AssertionError("unexpected side effect in extracted matrix prefix")
    module = ast.Module(body=prefix, type_ignores=[])
    source = ast.unparse(module)
    scope = {"__file__": str(matrix), "__name__": "extracted_matrix_prefix"}
    exec(compile(module, str(matrix), "exec"), scope)
    return scope["cfgs"], hashlib.sha256(source.encode()).hexdigest()


def main():
    round_name, chunk, chunks = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    folder = ROOT / "notes/review-evidence/kevin-probes" / round_name / FOLDERS[round_name]
    cfgs, digest = configurations(folder / "matrix.py")
    selected = [cfg for index, cfg in enumerate(cfgs) if index % chunks == chunk]
    print(json.dumps({"extracted_prefix_sha256": digest, "configurations": len(cfgs), "chunk": chunk, "chunks": chunks,
                      "selected": len(selected)}), flush=True)
    sys.path.insert(0, str(folder))
    os.chdir(folder)
    saved = list(sys.argv)
    for cfg in selected:
        sys.argv = [str(folder / "one.py"), json.dumps(cfg)]
        try:
            runpy.run_path(str(folder / "one.py"), run_name="__main__")
        except Exception as failure:  # keep going; the failure is part of the record
            print(json.dumps({"cfg": cfg, "error": type(failure).__name__ + ": " + str(failure)[:200]}), flush=True)
        tracer.mark(json.dumps(cfg, sort_keys=True))
    sys.argv = saved


if __name__ == "__main__":
    main()
