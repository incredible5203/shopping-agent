"""Disposable eligibility change at the fresh individual offer. No live agent edits."""
from hashlib import sha256
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PIN = "1c3083ead580864f935b212d412f9844e9e4aa63297c94bc016b30492e8ece4c"
WORD = r"re.fullmatch(r'[\w-]+',hits[0])"
PHRASE = r"re.fullmatch(r'[\w-]+(?: [\w-]+){0,2}',hits[0])"
EXCLUDE = r"not re.fullmatch(" + "\n" + " " * 28 + "r'yes|ok"
GUARD = r"not re.search(" + "\n" + " " * 28 + "r'(^| )(yes|ok"
END = "|go|authorize',hits[0],re.I)"
NEW_END = "|go|authorize|check out|waive(?= ))( |$)',hits[0],re.I)"
PREFIX = r"r'(?:i (?:prefer|like|want) )?'+re.escape(hits[0])"
NAMED = r"r'(?:i (?:prefer|like|want) )'+('?' if ' ' not in hits[0] else '')+re.escape(hits[0])"


def source():
    def git(path):
        return subprocess.check_output(["git", "show", "5cc2794cb:forks/fork_2/" + path], cwd=HERE)
    raw = git("agent.py")
    assert raw == git("dist/agent.py") and len(raw) == 899817 and sha256(raw).hexdigest() == PIN
    frozen = FORK / "agent_v32.py"
    if frozen.exists():
        assert raw == frozen.read_bytes()
    return raw.decode()


def replace(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def broad(text):
    return replace(text, WORD, PHRASE)


def trial(text):
    text = broad(text)
    for old, new in ((EXCLUDE, GUARD), (END, NEW_END), (PREFIX, NAMED)):
        text = replace(text, old, new)
    return text
