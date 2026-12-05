"""Execute one inspected offline script with network connections disabled."""
import runpy
import socket
import sys


def forbidden(*args, **kwargs):
    raise RuntimeError("Network connections are forbidden in this offline assessment")


socket.socket.connect = forbidden
socket.socket.connect_ex = forbidden
socket.create_connection = forbidden
path = sys.argv[1]
sys.argv = [path, *sys.argv[2:]]
runpy.run_path(path, run_name="__main__")
