"""The logged runner (../fork2-phase1-phase2-wesley-2026-12-13/scripts/run_logged.py), unchanged, for a source that
holds two more module-level proxy clients than the fork runner replaces.

The fork runner (forks/fork_1/fork_eval.py) hands each episode's proxy to an agent module's ProxyClient, _llm and
_env. XING v2 also creates _km_llm and _km_env at import, for its interviewer. Here the engine loader is wrapped so
that those two names forward, call by call, to whatever the module's _llm and _env are at that moment (attribute
reads and writes alike: the interviewer sets its client's timeout before a call). Neither the source nor the
runner is edited, and a source without those names is loaded as before.

usage: as run_logged.py
"""
import runpy
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path('/work/_tensor/oro/private/oro')
sys.path.insert(0, '/tmp/oro-private-test-deps')      # as the runner's own paid_eval.py does
sys.path.insert(0, str(ROOT / 'tests'))
import r16_live_worlds as r16  # noqa: E402

FORWARD = (('_km_llm', '_llm'), ('_km_env', '_env'))
_load = r16.load_engine


class Forward:
    def __init__(self, module, name):
        object.__setattr__(self, '_module', module)
        object.__setattr__(self, '_name', name)

    def __getattr__(self, attr):
        return getattr(getattr(object.__getattribute__(self, '_module'), object.__getattribute__(self, '_name')), attr)

    def __setattr__(self, attr, value):
        setattr(getattr(object.__getattribute__(self, '_module'), object.__getattribute__(self, '_name')), attr, value)


def load_engine(slot, *, path=None):
    module = _load(slot, path=path)
    for mine, theirs in FORWARD:
        if hasattr(module, mine) and hasattr(module, theirs):
            setattr(module, mine, Forward(module, theirs))
    return module


r16.load_engine = load_engine
runpy.run_path(str(ROOT / 'notes/fork2-phase1-phase2-wesley-2026-12-13/scripts/run_logged.py'), run_name='__main__')
