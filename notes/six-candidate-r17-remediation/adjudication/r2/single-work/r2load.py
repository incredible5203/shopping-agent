import gzip, json, os, re, sys
RUN = '/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired/release-tests-4'
def load(nodes):
    out = {}
    for side in ('control', 'current'):
        for name in sorted(os.listdir(os.path.join(RUN, side))):
            if re.match(r'shard-\d+\.jsonl\.gz$', name):
                for line in gzip.open(os.path.join(RUN, side, name), 'rt'):
                    if not any(n in line for n in nodes):
                        continue
                    row = json.loads(line)
                    if row.get('kind') == 'node' and row['node'] in nodes:
                        out[(side, row['node'])] = row
    return out
