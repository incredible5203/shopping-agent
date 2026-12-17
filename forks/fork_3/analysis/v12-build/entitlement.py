"""Keep a failed monetary condition or an unconfirmed replacement bill distinct from a request to decline."""


def patch(src):
    marker = """        if refuse:
            faults = []
            args = _shape(self.quiet(refuse, self.ending_args('refuse')), self.schemas.get(refuse), 'args', faults)"""
    assert src.count(marker)==1
    return src.replace(marker, r"""        turn = self.__dict__.get('turn')
        if refuse and turn and holding and not self.incidents and self.approval_due() and self.msg_used>=self.msg_limit and not self.veto() and not self.gate_due('end'):
            approved = self.__dict__.get('approved_sig')
            changed = approved and self.missing_bill() and self.invoice.get('at',-1)>turn[0]
            limited = not approved and self.__dict__.get('amendments') and self.price_limit() and re.search(r'(?i)\b(?:if|provided|unless|below|at most|only|as long as)\b',turn[2])
            if changed or limited:
                instruction = self.request+' '+turn[2]
                if not re.search(r'(?i)\b(?:decline|cancel|stop|otherwise|if not|end the request|leave the store)\b',instruction) and not any(self.sold_out(i) for i in self.cart_ids()):
                    return 'The current purchase has no matching approval.'
""" + marker)
