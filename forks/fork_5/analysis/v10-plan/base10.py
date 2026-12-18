"""Offline fixture imports. Only isolated candidate strings receive simulated traffic."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import observe10 as obs
from base9 import *
import exercise9 as ex,extra9 as more,diagnose9 as diag,raw9 as raw,stores9 as stores,panel9 as panel,chains9 as seq

def pack(name):return lzma.decompress((obs.HERE/name).read_bytes()).decode()
def read(name):return obs.read(name)
def write(name,data):
    if not isinstance(data,str):data=obs.encode(data)
    if name.endswith('.xz'):(obs.HERE/name).write_bytes(lzma.compress(data.encode(),preset=5))
    else:(obs.HERE/name).write_text(data)
