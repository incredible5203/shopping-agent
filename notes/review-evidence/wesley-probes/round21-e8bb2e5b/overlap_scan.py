"""Scan every full corpus text (case-insensitive substring) against every tracked file of the repository HEAD."""
import subprocess, sys, importlib.util
from pathlib import Path
root = Path(sys.argv[1]); corpus = Path(sys.argv[2])
spec = importlib.util.spec_from_file_location('c', corpus); c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
texts = [t for t, _ in c.APPROVE + c.CONDITION + c.REJECT] + c.INCLUSIVE + c.STRICT + [x for v in c.FACT.values() for x in v] \
      + [t for t, _ in c.REFUSAL_NEED] + c.HIDDEN_LED + c.NO_PREF + list(c.SINGLE_STYLE.values()) + list(getattr(c, 'NOMINAL', [])) + list(getattr(c, 'PREPOSED', [])) + list(getattr(c, 'APPRAISAL', [])) + list(getattr(c, 'LIVE_BUDGET', [])) + list(getattr(c, 'VALUE_ONLY', [])) + list(getattr(c, 'LIVE_NOPREF', [])) + [x for pair in getattr(c, 'LIVE_TEMPLATE', []) for x in pair]
uniq = sorted(set(texts))
g = ['git', '-c', f'safe.directory={root}', '-C', str(root)]
head = subprocess.run(g + ['rev-parse', 'HEAD'], capture_output=True, text=True, check=True).stdout.strip()
files = subprocess.run(g + ['ls-files', '-z'], capture_output=True, check=True).stdout.decode().split('\0')
files = [f for f in files if f]
dirty = subprocess.run(g + ['status', '--porcelain', '--untracked-files=no'], capture_output=True, text=True, check=True).stdout.strip()
assert not dirty, 'tracked tree must be clean'
decoded = 0; hits = []
for f in files:
    p = root / f
    try: s = p.read_bytes().decode('utf-8', errors='ignore').casefold()
    except (IsADirectoryError, FileNotFoundError): continue
    decoded += 1
    for t in uniq:
        if t.casefold() in s: hits.append((t, f))
print(f'HEAD {head}; tracked files {len(files)}; read {decoded}; corpus entries {len(texts)}; unique full texts {len(uniq)}')
print(f'repeats: {len(hits)}')
for t, f in hits: print(f'  {t!r} in {f}')
