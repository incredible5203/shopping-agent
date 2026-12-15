"""C3's bars on Kevin's Cola listings (v5 review, exclusions-Codex.py): in-stock Cola listings by literal pack type, under
"not a multipack", "excluding multipacks" and "excluding multi-packs". Bars: 0 multipacks and 0 six-packs accepted; of
the singles whose pack size does not state several pieces, at least 24 of 26 accepted; the 3 singles stating 12 or 24
pieces reported apart (no accept required).

usage (from private/oro): python3 -I -B forks/fork_3/analysis/v6-build/checks/c3_cola_check.py AGENT [AGENT ...]
"""
import gzip
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from load_agent import load  # noqa: E402

with gzip.open('notes/qualifying-replica/data/catalogue.jsonl.gz', 'rt') as source:
    products = {p['id']: p for row in map(json.loads, source) if (p := row.get('detail')) and p.get('stock_ok')}
groups = {kind: sorted(i for i, d in products.items() if d['aisle_name'] == 'Cola' and d['facts'].get('pack type') == kind)
          for kind in ['multipack', '6-pack', 'single']}
conflict = [i for i in groups['single'] if re.search(r'\b(?:[2-9]|\d\d+)\s*pieces?\b', str(products[i]['facts'].get('pack size') or ''))]
groups['single (consistent)'] = [i for i in groups.pop('single') if i not in conflict]
groups['single stating several pieces'] = conflict
for n, path in enumerate(sys.argv[1:]):
    m = load(path, f'agent{n}')
    print(path)
    for value in ('not a multipack', 'excluding multipacks', 'excluding multi-packs'):
        need = 'pack type: ' + value
        counts = {kind: f'{sum(m._shuns_ok(m._fact_block(products[i]), need) is True for i in ids)} of {len(ids)}' for kind, ids in groups.items()}
        print(f'   {need}: accepted {counts}')
