"""Apply F1 (the v14 plan) to the working source: `silent_on` also reads the facts block, value by value.

The script refuses to run unless the source holds v13's bytes and the target text occurs exactly once.

Usage: python3 -I forks/fork_2/analysis/v14-candidates/make_f1.py   (from the repository root)
"""
import hashlib
from pathlib import Path

SOURCE = Path('forks/fork_2/agent.py')
V13 = 'e40decee0d44fadcb00ab5f0950e017828760bdecbab67c815e601f4037a2975'
OLD = """        record = self.full.get(line) or self.rows.get(line) or {}
        text = ' '.join((str(v) for k, v in record.items() if isinstance(v, str)))
        return not _near_holds(value, text)
"""
NEW = """        record = self.full.get(line) or self.rows.get(line) or {}
        text = ' '.join((str(v) for k, v in record.items() if isinstance(v, str)))
        if _near_holds(value, text):
            return False
        return not any((_near_holds(value, str(v)) for v in (_fact_block(record) or {}).values()))
"""


def main():
    data = SOURCE.read_bytes()
    if hashlib.sha256(data).hexdigest() != V13:
        raise SystemExit('the working source is not v13')
    text = data.decode('utf-8')
    if text.count(OLD) != 1:
        raise SystemExit('the F1 target does not occur exactly once')
    out = text.replace(OLD, NEW).encode('utf-8')
    SOURCE.write_bytes(out)
    print(f'F1 applied: {len(out)} bytes, sha256 {hashlib.sha256(out).hexdigest()}')


if __name__ == '__main__':
    main()
