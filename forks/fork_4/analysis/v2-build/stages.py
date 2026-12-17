"""Reconstruct cumulative A, AB and ABC in a temporary directory, using the shipped D changes as the source."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import neutral
import paired


def segment(text, first, last):
    i = text.index(first)
    return text[i:text.index(last, i)]


def stages(final):
    a, _ = neutral.prepare(neutral.original())
    begin = '    def order_question('
    b = a.replace(segment(a, begin, '    def message_evidence('),
                  segment(final, begin, '    def amend('))
    b = b.replace(segment(b, '                yes = re.match(', '                    self.consent, self.denied_key'),
                  segment(final, '                if self.grants(words,text):', '                    self.consent, self.denied_key'))
    # Take all C logic from production. Restore the pre-D ending in its entirety.
    start, end = '    def plain_decline(', '    def end_episode('
    c = final.replace(segment(final, start, end), segment(a, start, end))
    return dict(A=a, AB=b, ABC=c, ABCD=final)


def run(artifact):
    report = {}
    neutral.WORK.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=neutral.WORK) as tmp:
        base = Path(tmp)/'before.py'
        base.write_text(neutral.original())
        before, controls = paired.fast_run(base)
        for label, src in stages(artifact.read_text()).items():
            current = Path(tmp)/(label+'.py')
            current.write_text(src)
            data = current.read_bytes()
            assert len(data) < 900000
            rows, outcomes = paired.fast_run(current)
            if label == 'A':
                assert (rows, outcomes) == (before, controls)
                errors = []
                checks = paired.guards(base, current, errors)
                assert not errors and checks['candidate'] == checks['v1']
            if label in ('ABC','ABCD'):
                assert not outcomes['failed_orders'] and not outcomes['failed_independent']
            scores = {name: paired.ca.compare(rows[name], prior, name) for name,prior in before.items()}
            report[label] = dict(sha256=sha256(data).hexdigest(), bytes=len(data), panels=scores,
                                 failed_order_controls=outcomes['failed_orders'],
                                 failed_independent=outcomes['failed_independent'])
            if label == 'A':
                report[label].update(exact_fast_rows=True, identical_suites=checks['suites'])
    return report


if __name__ == '__main__':
    assert __debug__
    print(json.dumps(run(Path(sys.argv[1])), indent=2))
