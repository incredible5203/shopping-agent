"""Preserve the old reader's separate interview and primary observation paths."""
import argparse
from functools import partial
from hashlib import sha256
import importlib.util
import inspect
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[2]
READER = ROOT/'v10-build/audit.py'
assert __debug__ and sha256(READER.read_bytes()).hexdigest() == 'e8ad1e8009df29118ff1b805f04c095ac58d9be55686b3eda884775b2e823f34'


def install(original, player, source, role):
    module = player['agents']['cand']
    cls = module.Cairn
    before = cls.note_read
    original(player, source, role)
    if role.endswith('_plain') or 'interview' not in inspect.signature(before).parameters:
        return
    watched = cls.note_read
    assert watched is not before

    def observe(s, name, args, seen, interview=False):
        if interview:
            assert interview is True and isinstance(s, module.KmAsk)
            return before(s, name, args, seen, True)
        return watched(s, name, args, seen)

    cls.note_read = observe


def test_install():
    class Primary:
        def note_read(self,name,args,seen,interview=False):
            return self, name, args, seen, interview
    class Dialogue:
        def note_read(self,name,args,seen):
            return Primary.note_read(self,name,args,seen,True)
    class Module:
        Cairn, KmAsk = Primary, Dialogue
    primary, dialogue, count = Primary(), Dialogue(), []
    params = ('detail',{'id':7},{'n':1})
    prior = primary.note_read(*params),dialogue.note_read(*params)
    def watch(player, source, role):
        original = Primary.note_read
        def observed(s, name, args, seen):
            count.append(s)
            return original(s, name, args, seen)
        Primary.note_read = observed
    install(watch, {'agents':{'cand':Module}}, None, 'candidate')
    assert (primary.note_read(*params),dialogue.note_read(*params)) == prior and count == [primary]


def main(source, pin, output):
    eligible = runpy.run_path(str(ROOT/'v12-build/history.py'))['eligible']
    assert eligible(source)==pin
    spec = importlib.util.spec_from_file_location('offline_checkout_reader', READER)
    reader = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = reader
    spec.loader.exec_module(reader)
    reader.install = partial(install, reader.install)
    status = reader.main(source, pin, output)
    assert eligible(source)==pin
    return status


if __name__=='__main__':
    test_install()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-test',action='store_true')
    parser.add_argument('args',nargs='*')
    args = parser.parse_args()
    if args.args or not args.self_test:
        if len(args.args)!=3:
            parser.error('expected AGENT.py SHA OUTPUT.json')
        source, pin, output = args.args
        sys.exit(main(Path(source),pin,Path(output)))
