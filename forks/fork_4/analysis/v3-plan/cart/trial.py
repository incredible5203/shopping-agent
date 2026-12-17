"""Import-safe source transforms for cart reconciliation and price probes."""


def transform(source: str) -> str:
    old = 'abs(self.cart_total()-self.payable)>1e-6'
    new = 'abs((self.cart_total() if lines else 0)-self.payable)>1e-6'
    if source.count(old) != 1:
        raise ValueError('Expected exactly one v2 cart reconciliation')
    return source.replace(old, new)


def protect_probes(source: str) -> str:
    """Rejected role filter. It also disables legitimate shared search modes."""
    header = '    def cap_keys(self, tool: str) -> Texts:\n'
    guard = "        if tool in map(self.roles.get,('cart','ask','buy','refuse')):\n            return []\n"
    if source.count(header) != 1 or "tool in map(self.roles.get,('cart','ask','buy','refuse'))" in source:
        raise ValueError('Expected exactly one unguarded v2 cap_keys')
    return source.replace(header, header + guard)


def protect_dedicated(source: str) -> str:
    """Preserve v2 handling of a shared search and mutation endpoint."""
    guard = "if tool in map(self.roles.get,('cart','ask','buy','refuse')):"
    edited = protect_probes(source)
    if edited.count(guard) != 1:
        raise ValueError('Expected a unique role filter')
    return edited.replace(guard, "if tool!=self.roles.get('search') and " + guard[3:])
