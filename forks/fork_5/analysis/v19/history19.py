"""Recompute source-bound historical digests and relocate unchanged trace lines."""
from difflib import SequenceMatcher
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build19 as b
from build19 import trial, reference
from trial import sha, patch, encode
import exercise10 as archived, preserve7

def strict(key,digest):
    old = archived.plan.prior.digest
    with patch.object(archived.build,'SHA',digest):
        if key=='additional':
            result = dict(archived.plan.read('../v10/additional.json'),sha256=digest)
        else:
            result = archived.expected(key)
            if key in archived.CURRENT:
                result = dict(sha256=digest,matched=len(result),digest=old(result))
        return old(result)

def previous(digest):
    public = preserve7.o.read('../v5/raw.json')
    public['client']['candidate'] = digest
    raw = preserve7.o.read('preserved.json')['previous']
    raw.update(sha256=digest,public_digest=archived.plan.prior.digest(public))
    return archived.plan.prior.digest(raw)

def snapshot(code):
    origin = trial.SOURCE.decode().splitlines()
    current = code.splitlines()
    digest = sha(code.encode())
    # Earlier suites place the source SHA in seven result envelopes,
    # one nested copy and the earlier public trace. The call traces retain
    # absolute lines. Require every relocated line to be identical.
    prior = reference('history')
    data = trial.prior.lab.saved('history')
    matched = {key:strict(key,digest) for key in prior['matched']}
    for key,value in matched.items():
        assert data[key]['matched']
        data[key]['digest'] = value
    data['legacy']['UHZVCADLJNMRB']['additional'] = data['additional']
    data['tail']['digests']['previous'] = previous(digest)
    lines = {i+n+1:j+n+1 for i,j,length in SequenceMatcher(None,origin,current).get_matching_blocks()
             for n in range(length)}
    for record in data['traces']['UHZVCADLJNMRB'].values():
        for event in record['trace']:
            event['line'] = lines[event['line']]
    return dict(checks=prior['checks'],count=len(data),full=sha(encode(data).encode()),matched=matched)
