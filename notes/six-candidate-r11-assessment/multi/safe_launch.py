"""Reject network connections before running an inspected, offline review script."""
import runpy
import socket
import sys
from pathlib import Path

def forbidden(*args, **kwargs):
    raise RuntimeError('Network is forbidden in this read-only assessment')

socket.socket.connect = forbidden
socket.socket.connect_ex = forbidden
socket.create_connection = forbidden
target = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(target.parent))
sys.argv = [str(target)]
runpy.run_path(str(target), run_name='__main__')
