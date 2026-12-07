"""Scratch (R17 rounds 4+): candidate-file SHA-256 map between two paired runs, derived from their manifests.
For every candidate file whose bytes differ between OLD and NEW current commits, both full hashes and both 8-hex prefixes map
to one placeholder per candidate, so a record that differs only in the repaired candidate's file hash is identity-only."""
import hashlib, json, re, subprocess
ROOT = '/work/_tensor/oro/private/oro'
FILES = {'S0': 'implementations/single_precision/agent.py', 'S1': 'implementations/single_precision/alternate.py',
         'M0': 'implementations/multi_optimizer/agent.py', 'M1': 'implementations/multi_optimizer/alternate.py',
         'X0': 'implementations/mixed_adaptive/agent.py', 'X1': 'implementations/mixed_adaptive/alternate.py'}


def commit(run):
    return json.load(open(run.rstrip('/') + '/manifest.json'))['current_commit']


def blob_sha(rev, path):
    return hashlib.sha256(subprocess.run(['git', '-C', ROOT, 'show', f'{rev}:{path}'], capture_output=True, check=True).stdout).hexdigest()


def changed(old_run, new_run):
    a, b = commit(old_run), commit(new_run)
    out = {}
    for slot, path in FILES.items():
        x, y = blob_sha(a, path), blob_sha(b, path)
        if x != y:
            out[slot] = (x, y)
    return a, b, out


def hash_map(old_run, new_run):
    _, _, ch = changed(old_run, new_run)
    m = {}
    for slot, (x, y) in ch.items():
        for h in (x, y):
            m[h] = f'{slot}-CANDIDATE-SHA256'
            m[h[:8]] = f'{slot}-SHA8'
    return m


def normalizer(old_run, new_run):
    m = hash_map(old_run, new_run)
    ver = re.compile(r'\b(verification_fsm|obligation_graph|constraint_table|basket_frontier|orchestrator|transaction_workflow)\.v\d+')
    vat = re.compile(r'\bv\d+@[0-9a-f]{8}\b')
    rx = re.compile('|'.join(sorted(map(re.escape, m), key=len, reverse=True))) if m else None

    def norm(s):
        s = ver.sub(r'\1.vX', s)
        s = vat.sub('vX@HASH8', s)
        return rx.sub(lambda k: m[k.group(0)], s) if rx else s
    return norm


if __name__ == '__main__':
    import sys
    print(changed(sys.argv[1], sys.argv[2]))
