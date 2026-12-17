"""Restrict *new* end notices to irreversible inference exhaustion."""
from pathlib import Path
import runpy

draft=runpy.run_path(str(Path(__file__).with_name('trial.py')))
receipt=draft['receipt']


def notice(src):
    candidate=draft['notice'](src)
    guard='self.plain_stop and not self.forbidden and '
    return draft['replace'](candidate,guard,
        guard+'(not self.can_model() or _micros(self.cost)>=48855) and ')


def change(src):
    return receipt(notice(src))
