"""Run the repository's synthetic mode checks with each final diagnostic.

Usage: python3 -I -B public_role_controls.py MODES_CHECK.py FINAL_VARIANTS OUTPUT.json
These checks use the repository's constructed samples and its local stub only.
All sample pairs give different values for a common decision key.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summarize(rows, reversed_brief):
    subset = [r for r in rows if ('/reversed/' in r['case']) == reversed_brief]
    assert len(subset) == 40
    return dict(cases=len(subset), passed=sum(not r['errors'] for r in subset),
                intended_decline_but_ordered=sum(bool(r['orders']) and r['case'].endswith('/decline') for r in subset),
                intended_order_but_declined=sum(bool(r['declines']) and r['case'].endswith('/order') for r in subset),
                completed=sum(r['finished'] for r in subset))


def main():
    checker, directory, output = map(Path, sys.argv[1:])
    assert digest(checker) == '2b13921fb2bb6922368501e60c14e8d5f0b38d6f230fb14760c75a4892f05eff'
    manifest = directory / 'variants.json'
    assert digest(manifest) == 'b45f5dd81281e161e22f2841b2673b9220445b505a40ff5facf73d59aadce744'
    records = json.loads(manifest.read_text())
    out = {'checker_sha256':digest(checker), 'wrapper_sha256':digest(Path(__file__)),
           'scope':'The synthetic suite covers correctly labeled and reversed pairs of fixed arguments. Distinct values for a shared key do not establish which value authorizes a purchase.',
           'versions':{}}
    with tempfile.TemporaryDirectory() as work:
        for tag in ('final', 'selection_only', 'construction_only'):
            path = directory / (tag+'.py')
            sha = records[tag]['sha256']
            assert digest(path) == sha
            temp = Path(work) / (tag+'.json')
            p = subprocess.run([sys.executable,'-I','-B',str(checker),str(path),sha,str(temp)],check=False)
            report = json.loads(temp.read_text())
            assert p.returncode == int(bool(report['failed']))
            assert report['count'] == 80 and report['sha256'] == sha and report['checker'] == out['checker_sha256']
            out['versions'][tag] = dict(sha256=sha, fixture_sha256=report['fixture'], loader_sha256=report['v3_loader'],
                                         direct=summarize(report['tests'],False), reversed=summarize(report['tests'],True))
    with output.open('x') as f:
        f.write(json.dumps(out,indent=2)+'\n')
    print(json.dumps(out,indent=2))


if __name__ == '__main__':
    main()
