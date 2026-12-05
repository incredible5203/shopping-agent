"""Offline stub: tests monkeypatch agent.ProxyClient; this default refuses network."""
class ProxyClient:
    def __init__(self, **kw):
        self.timeout = kw.get('timeout')
    def post(self, path, json_data=None):
        raise AssertionError('network disabled in review harness')
