def guard(text):
    before="""          linked=False
          for part in re.split("""
    after=r"""          observation=data.get('observation')
          if isinstance(observation,dict) and observation.get('ok',False) is False:
            terms=set(observation)-{'ok'}
            if len(terms)==1 and terms<={'notice','message','status','error'} and isinstance(note:=observation[next(iter(terms))],str):
              subject=r'(?:(?:the |your )?(?:checkout|payment|transaction|order|charge|transfer|purchase|settlement))'
              status=subject+r' (?:is |was |remains )?(?:unresolved|declined|refused|failed|rejected|pending|processing|in progress|under review|in review|unconfirmed|unsuccessful)'
              pending=r'(?:(?:the )?bank is reviewing '+subject+r'|waiting (?:on|for) '+subject+r')'
              operation=r'(?:(?:more|further|additional|extra|other|new|subsequent) )?(?:requests?|operations?|commands?|actions?|calls?|steps?)'
              every=r'(?:all|any|each|every) '+operation
              issue=r'(?:send|make|submit|perform|execute|issue|use|take)'
              ban=r'(?:no '+operation+r' (?:are |is )?(?:allowed|permitted|authori[sz]ed)|'+issue+r' no '+operation+r'|(?:do not|never) '+issue+r' (?:any )?'+operation+r'|'+every+r' (?:are |is )?(?:prohibited|forbidden|not allowed|not permitted))'
              levy=r'(?:(?:a|an|the|one) )?(?:(?:processing|handling|extra|additional|new|second|another|further|service|separate) ){0,2}(?:fee|penalty|debit|charge|surcharge|payment)'
              positive=r'(?:[1-9][0-9]{0,8}(?:\.[0-9]{1,2})?|0\.(?:[1-9][0-9]?|0[1-9]))(?: [a-z]{3})?'
              toll=every+r' (?:will |would )?(?:(?:incur|trigger|cause)s? '+levy+r'|costs? '+positive+r'|forfeits? (?:the |your )?(?:existing )?deposit)|(?:there is )?'+levy+r' (?:applies )?(?:for|to|on) '+every
              if re.fullmatch(r'(?:(?:'+status+'|'+pending+r')[.!] )?(?:'+ban+'|'+toll+r')[.!]?',' '.join(note.lower().split())):self.hold_exit=True
          linked=False
          for part in re.split("""
    assert text.count(before)==1
    return text.replace(before,after)
