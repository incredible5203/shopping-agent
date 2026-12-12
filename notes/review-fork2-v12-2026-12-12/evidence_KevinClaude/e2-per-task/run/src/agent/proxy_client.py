class ProxyClient:
    """Offline stub: construction is allowed, every use is refused (no model or network call)."""
    def __init__(self, *a, **k):
        pass
    def __getattr__(self, name):
        def refuse(*a, **k):
            raise RuntimeError('offline stub: model/network call refused: ' + name)
        return refuse
