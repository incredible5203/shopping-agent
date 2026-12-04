"""Prompt overlap between the six candidates: 7-word-shingle Jaccard over string constants of at least 200 characters.

Read-only. Repository root: ORO_PRIVATE_ROOT, or five levels above this file.
Usage: python3 prompts.py
"""
import ast, itertools, os, re
from pathlib import Path

ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
FILES = {'S0': '01_single_precision/agent.py', 'S1': '01_single_precision/agent_v1.py',
         'M0': '02_multi_optimizer/agent.py', 'M1': '02_multi_optimizer/agent_v1.py',
         'X0': '03_mixed_adaptive/agent.py', 'X1': '03_mixed_adaptive/agent_v1.py'}


def shingles(path, k=7, minimum=200):
    tree = ast.parse((ROOT / 'miners' / path).read_text(encoding='utf-8'))
    words = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and len(node.value) >= minimum:
            words.extend(re.findall(r"[a-z0-9@_]+", node.value.casefold()))
    return {' '.join(words[i:i + k]) for i in range(max(0, len(words) - k + 1))}


data = {label: shingles(path) for label, path in FILES.items()}
for a, b in itertools.combinations(FILES, 2):
    shared = data[a] & data[b]
    union = data[a] | data[b]
    print(f'{a}/{b}: prompt jaccard {len(shared) / len(union) if union else 0:.4f} shared {len(shared)}')
