"""Read-only Instagram snapshot. No publishing calls. Optional observed retention and sales."""
import argparse
import json
import os
from pathlib import Path
import sys
import sqlite3

import instagram_growth as ig
import live


class UnifiedInsights(ig.Meta):
    graph_host = 'https://graph.facebook.com'

    def request(self, path, params=None, body=None, versioned=True):
        if body is not None or not versioned:
            raise ig.GrowthError('Read only')
        return super().request(path, params)

    def profile(self):
        account = self.account
        row = self.request(account, {'fields':'id,username,followers_count,media_count'})
        if str(row.get('id')) != account or row.get('username','').lower() != self.handle:
            raise ig.GrowthError('Unexpected Instagram account')
        return row


def panel_client(db, name, connect):
    configured = os.environ.get('IG_UNIFIED_ID')
    if not configured and ig.setting(db,'panel_mode') != 'unified':
        if connect:
            ig.connect(db,name,bool(os.environ.get('IG_ACCESS_TOKEN')))
        return ig.read_client(db)
    account = ig.media_id(configured or ig.setting(db,'account'))
    if ig.setting(db,'account',account) != account:
        raise ig.GrowthError('Workspace belongs to another account')
    path = ig.credential(account).with_suffix('.insights-token')
    token = os.environ.get('IG_ACCESS_TOKEN')
    if not token:
        if connect:
            if not sys.stdin.isatty():
                raise ig.GrowthError('Use the local Terminal for authorization')
            token = ig.getpass(f'Meta token za @{name} (skriven unos): ').strip()
        else:
            token = path.read_text(encoding='utf-8').strip()
    api = UnifiedInsights(token)
    api.account, api.handle = account, name
    profile = api.profile()
    if connect and not os.environ.get('IG_ACCESS_TOKEN'):
        ig.save_token(path,token)
    with db:
        ig.set_setting(db,'account',account)
        ig.set_setting(db,'panel_mode','unified')
        ig.save_profile(db,profile)
    return api,profile


def observed(path, handle):
    if not path:
        return {}
    data = json.loads(path.read_text(encoding='utf-8'))
    if data['username'] != handle:
        raise ig.GrowthError('Observation account mismatch')
    out = {}
    for item in data['reels']:
        key = ig.media_id(item['id'])
        if key in out or not str(item.get('source') or '').strip():
            raise ig.GrowthError('Use one attributed record per media ID with a source')
        values = {'source':str(item['source'])[:90]}
        for field in ('clicks','leads','sales'):
            v = item.get(field)
            if v is not None and (type(v) is not int or v < 0):
                raise ig.GrowthError('Conversion counts must be nonnegative integers')
            values[field] = v
        last = -1
        values['retention'] = []
        for point in item.get('retention', []):
            x,y = ig.number(point['second']),ig.number(point['percent'])
            if x is None or y is None or x < 0 or x <= last or not 0 <= y <= 100:
                raise ig.GrowthError('Invalid observed retention')
            values['retention'].append({'second':x,'percent':y})
            last=x
        out[key]=values
    return out


def snapshot(api, profile, handle, extras, emit):
    if profile['username'].casefold() != handle.casefold():
        raise ig.GrowthError('Unexpected account')
    emit('Katalog','running','Meta')
    media = api.catalog(ig.media_id(profile['id']))
    emit('Katalog','done',str(len(media))+' Reels')
    items=[]
    for item in media:
        key=ig.media_id(item['id'])
        emit('Insights','running',f'{len(items)} / {len(media)}')
        m=api.insights(key)
        if not any(v is not None for v in m.values()):
            raise ig.GrowthError('Meta returned no metrics. Check Insights permissions.')
        watch=m.get('ig_reels_avg_watch_time')
        items.append(dict(id=key, published=item.get('timestamp'), permalink=item.get('permalink'),
            views=m.get('views'),reach=m.get('reach'),shares=m.get('shares'),saved=m.get('saved'),
            watch_s=watch/1000 if watch is not None else None,skip_rate=m.get('reels_skip_rate'),
            **extras.get(key,{})))
    if not items:
        raise ig.GrowthError('No Reels in the latest 25 media items')
    emit('Insights','done',str(len(items))+' Reels')
    return dict(username=handle,captured=ig.iso(ig.now()),source='Instagram API',
                followers=profile.get('followers_count'),reels=items,
                unmatched=sorted(set(extras)-{r['id'] for r in items}))


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--username',required=True)
    p.add_argument('--observations',type=Path)
    p.add_argument('--workspace',type=Path,default=Path('instagram-workspace/.growth'))
    p.add_argument('--output',type=Path)
    p.add_argument('--connect',action='store_true')
    p.add_argument('--session',type=Path)
    args=p.parse_args()
    os.umask(0o077)
    name=args.username.lstrip('@').lower()
    root=args.workspace
    root.mkdir(mode=0o700,parents=True,exist_ok=True)
    session=args.session or live.start(root.parent/'live','Instagram Insights',False)
    def event(task,state,note):
        live.record(session,task,state,note,'Instagram','process')
        print(task,state,note,flush=True)

    try:
        with ig.runner_lock(root), ig.private_db(root/'growth.sqlite3') as db:
            ig.initialize(db)
            event('Profil','running','Meta')
            api,profile=panel_client(db,name,args.connect)
            if profile['username'].lower()!=name:
                raise ig.GrowthError('Unexpected account')
            event('Profil','done','@'+name)
            report=snapshot(api,profile,name,observed(args.observations,name),event)
            dest=args.output or root/'insights.json'
            report['events']=json.loads((session/'events.json').read_text())
            live.atomic(dest,json.dumps(report,ensure_ascii=False,indent=2))
            print(dest.resolve())
            live.record(session,'Instagram Insights','done','Izvještaj sačuvan',kind='session')
    
    except (OSError,sqlite3.Error,ValueError,KeyError,TypeError,AttributeError,ig.GrowthError) as exc:
        note=str(exc) if isinstance(exc,ig.GrowthError) else 'Check inputs and output path'
        active=json.loads((session/'events.json').read_text())[-1]
        if active['state']=='running':
            event(active['task'],'blocked',note)
        live.record(session,'Instagram Insights','blocked',note,kind='session')

        print(note,file=sys.stderr)
        return 1
    return 0


if __name__=='__main__':
    sys.exit(main())
