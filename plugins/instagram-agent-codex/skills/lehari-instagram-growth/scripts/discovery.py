"""Read-only Business Discovery. One validated handle per request."""
import re
from datetime import datetime, timezone
import insights_panel as panel
from instagram_growth import GrowthError, private_db
import live, json

def handle(value):
    h=value.lower().lstrip('@')
    if not re.fullmatch(r'[a-z0-9_.]{1,30}',h):
        raise ValueError('Invalid username')
    return h

def collect(api, account, user):
    h=handle(user)
    fields='business_discovery.username('+h+'){username,media.limit(50){media_product_type,permalink,timestamp,caption,like_count,comments_count}}'
    found=api.request(account,{'fields':fields}).get('business_discovery') or {}
    if found.get('username','').lower()!=h:
        raise GrowthError('Unavailable')
    out=[]
    for r in found.get('media',{}).get('data',[]):
        if r.get('media_product_type')!='REELS':
            continue
        a,b=r.get('like_count'),r.get('comments_count')
        interactions=a+b if type(a)==type(b)==int and min(a,b)>=0 else None
        out.append(dict(author=h,url=r['permalink'],published=r['timestamp'],caption=r.get('caption','')[:600],
                        interactions=interactions,source='Meta Business Discovery'))
    return out

def refresh(root,user,handles,emit):
    path=root/'discovery.json'
    cache=json.loads(path.read_text()) if path.exists() else dict(username=user,profiles={})
    if cache['username']!=user:
        raise ValueError('Account mismatch')
    with private_db(root/'growth.sqlite3') as db:
        api,profile=panel.panel_client(db,user,False)
        if profile['username'].lower()!=user:
            raise ValueError('Account mismatch')
        failures=0
        for h in handles:
            p=cache['profiles'].setdefault(h,{})
            emit('@'+h,'running','Meta')
            try:
                rows=collect(api,profile['id'],h)
                p.update(rows=rows,at=datetime.now(timezone.utc).isoformat(),status='ok')
                emit('@'+h,'done',str(len(rows))+' Reels')
                failures=0
            except (GrowthError,KeyError,ValueError,TypeError) as exc:
                p.update(status='blocked')
                emit('@'+h,'blocked','Provjeri pristup ili profil')
                failures+=1
                if failures>=3 or getattr(exc,'code',None) in (4,17,32,190,613):
                    live.atomic(path,json.dumps(cache))
                    break
            live.atomic(path,json.dumps(cache))
    return cache
