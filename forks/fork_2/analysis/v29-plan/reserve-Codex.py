"""Trial that removes setup only when the original read reserve already forbids dispatch."""
ANCHOR="    def refresh_checkout(self):\n"
LIMIT="        if self.left()<=1 and (not self.process or self.msg_used>=self.msg_limit): return\n"


def change(source,unsafe=False):
    assert source.count(ANCHOR)==1
    rule=LIMIT.replace("<=1","<=2") if unsafe else LIMIT
    return source.replace(ANCHOR,ANCHOR+rule)
