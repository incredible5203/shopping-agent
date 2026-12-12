class ProxyClient:
    """Offline stub: every model call is refused (no network, no paid API)."""
    def __init__(self, *a, **k):
        pass
    def __getattr__(self, name):
        def refuse(*a, **k):
            raise RuntimeError('offline stub: model call refused')
        return refuse
