def extend_cap(text):
    before = 'it|i authori[sz]e checkout),? (?:if|provided|as long as)'
    after = 'it|i authori[sz]e checkout|i (?:approve|authori[sz]e) (?:this|the) (?:order|purchase)),? (?:if|provided|as long as)'
    assert text.count(before)==1
    return text.replace(before,after)
