"""Preserve the historical observation and forward the new ownership-only call."""
from hashlib import sha256
from pathlib import Path
import sys

reader = Path(__file__).resolve().parents[1] / 'v10-build/trace.py'
raw = reader.read_bytes()
assert __debug__ and sha256(raw).hexdigest()=='87d6bf8e7e18fa4b8a3b3a1e8e1fddd56b6eda77afd373fc8776741a895e31e6'
before = "    scope = dict(__file__=str(SCRIPT), __name__='v10_history', same_decline=same_decline)"
signature = '    def detailed(agent):'
forward = """    def detailed(agent, allocation=False):
        if allocation:
            return original(agent,allocation)"""
after = f"""    assert code.count({signature!r})==1
    code = code.replace({signature!r},{forward!r})
""" + before
assert raw.decode().count(before)==1
namespace = dict(__name__='v11_trace',__file__=str(reader))
exec(compile(raw.decode().replace(before,after),str(reader),'exec'),namespace)
namespace['main']()
