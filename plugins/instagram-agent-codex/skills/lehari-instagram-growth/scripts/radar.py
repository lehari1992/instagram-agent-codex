"""LeHari 1.7. Offline unless --discover is explicit. Python 3.10+."""
import argparse, json, os, re
from datetime import datetime, timezone, timedelta
from pathlib import Path
from statistics import median
from collections import defaultdict
import cycle, live, discovery, instagram_growth as ig

ASSETS=Path(__file__).resolve().parents[1]/'assets'
TAGS={'Cijena':['cijena','cena','price','cost','€','$','precio','koliko košta'],
      'Proizvodnja':['factory','manufactur','fabrik','fábrica','supplier','dobavlja'],
      'Kako uraditi':['how to','how do','kako ','steps','guide','vodič'],
      'Poređenje':[' vs ','versus','razlik','compare','comparison'],
      'Tehnologija':['robot','mašina','machine','smart','automat','tech'],
      'Brend':['brand','brend','private label','oem']}

def read(p,default):
    return json.loads(p.read_text(encoding='utf8')) if p.exists() else default

def timeof(t):
    d=datetime.fromisoformat(t.replace('Z','+00:00'))
    if not d.tzinfo:
        raise ValueError('Time zone required')
    return d.astimezone(timezone.utc)

def code(url):
    m=re.fullmatch(r'https://(?:www\.)?instagram\.com/(?:[\w.]+/)?(?:reel|p)/([\w-]+)/?',url.split('?')[0])
    if not m:
        raise ValueError('Use Instagram post URLs')
    return m[1]

def tags(text,topics):
    return [k for k,words in topics.items() if any(w.strip() and w.casefold() in text.casefold() for w in words)]

def scan(rows,now,topics):
    groups=defaultdict(dict)
    for r in rows:
        t=timeof(r['published'])
        if not now-timedelta(days=30)<=t<=now or r.get('status') in ('paid','pinned'):
            continue
        key=code(r['url'])
        groups[r['author']][key]=r
    hits=[]
    for author,items in groups.items():
        ordered=sorted(items.values(),key=lambda x:timeof(x['published']))
        for metric in ('views','interactions'):
            past=[]
            for r in ordered:
                v=r.get(metric)
                if not cycle.number(v): continue
                earlier=[q for q in past if timeof(q['published'])<timeof(r['published'])][-7:]
                past.append(r)
                if len(earlier)<7: continue
                mid=median(q[metric] for q in earlier)
                if not mid or v<3*mid: continue
                caption=r.get('caption','')
                hits.append(dict(author=author,url=r['url'],metric=metric,value=v,base=mid,
                    multiple=v/mid,caption=caption[:170],tags=tags(caption,topics),
                    published=r['published'],baseline=[q['url'] for q in earlier],
                    source=r.get('viewSource',r.get('source')) if metric=='views' else r.get('source')))
    return sorted(hits,key=lambda r:-r['multiple'])

def study(cfg,cache,now):
    handles=list(dict.fromkeys(map(discovery.handle,cfg.get('handles',[]))))
    if len(handles)>50: raise ValueError('Max 50')
    profiles=[]; rows=[]
    known={code(x['url']):x for x in cfg.get('counts',[])}
    for h in handles:
        p=cache.get('profiles',{}).get(h,{})
        stamp=p.get('at')
        state=p.get('status','pending')
        if stamp and now-timeof(stamp)>timedelta(hours=48): state='stale'
        valid=[]
        if state=='ok':
            for r in p.get('rows',[]):
                if discovery.handle(r['author'])!=h: raise ValueError('Wrong author')
                if not now-timedelta(days=30)<=timeof(r['published'])<=now: continue
                item=dict(r,author=h)
                obs=known.get(code(r['url']))
                if obs and obs.get('source') and timeof(r['published'])<=timeof(obs['at'])<=now:
                    item['status']=obs.get('status','unknown')
                    if now-timeof(obs['at'])<timedelta(hours=48):
                        item.update(views=obs.get('views'),viewSource=obs['source'])
                if item.get('status') not in ('paid','pinned'): valid.append(item)
        profiles.append(dict(author=h,at=stamp,status=state,n=len(valid)))
        rows.extend(valid)
    topics={**TAGS,**cfg.get('topics',{})}
    hits=scan(rows,now,topics)
    patterns=[]
    for name in topics:
        for metric in ('views','interactions'):
            authors={x['author'] for x in hits if name in x['tags'] and x['metric']==metric}
            if authors: patterns.append(dict(name=name,metric=metric,n=len(authors)))
    return profiles,rows,hits,sorted(patterns,key=lambda x:-x['n'])

def plan(cfg,rows,hits,history,now):
    ideas=[]
    for idea in cfg.get('ideas',[]):
        title=idea['title']
        words=idea['terms']
        def matches(r): return bool(tags(r.get('caption',''),{'match':words}))
        covered=[r for r in rows if matches(r)]
        examples=[x for x in hits if matches(x) or idea.get('pattern') in x['tags']]
        authors=len({x['author'] for x in examples})
        scores=[v['rate'] for v in history.values() if v['topic']==title and v['rate'] is not None]
        signal=median(scores) if scores else None
        gap=bool(rows and words and not covered)
        score=min(authors,3)+int(gap)+int(bool(idea.get('proof')))+min((signal or 0)/10,2)
        ideas.append(dict(title=title,coverage=len(covered),gap=gap,authors=authors,rate=signal,n=len(scores),
                          score=score,proof=idea.get('proof',''),script=idea.get('script',[]),
                          refs=[x['url'] for x in examples[:3]]))
    if not ideas: return []
    ideas.sort(key=lambda x:-x['score'])
    tied=[x for x in ideas if x['score']==ideas[0]['score']]
    best=tied[now.date().toordinal()%len(tied)]
    return [best]+[x for x in ideas if x is not best]

def build(root,cfg,user,now,emit):
    def load(file):
        data=read(root/file,{'username':user})
        if data['username']!=user: raise ValueError('Account mismatch')
        return data
    report=load('insights.json')
    cache=load('discovery.json')
    memory=load('learning.json')
    history=memory.setdefault('history',{})
    own=[]; seen=set()
    extra=discovery.panel.observed(root/'observations.json',user) if (root/'observations.json').exists() else {}
    for r in report.get('reels',[]):
        key=ig.media_id(r['id'])
        if key in seen: raise ValueError('Duplicate Reel')
        seen.add(key)
        data={k:r.get(k) for k in ('id','published','permalink','views','shares','reach','saved','watch_s','skip_rate','retention','clicks','leads','sales','source')}
        data.update(extra.get(key,{}))
        if data['permalink']: code(data['permalink'])
        rate=1000*r['shares']/r['reach'] if r.get('reach') and cycle.number(r.get('shares')) else None
        topic=cfg.get('labels',{}).get(key,'')
        data.update(rate=rate,topic=topic)
        own.append(data)
        if topic and report.get('captured'):
            history[key]=dict(topic=topic,rate=rate,captured=report['captured'])
    views=[x['views'] for x in own if cycle.number(x['views'])]
    emit('Insights','done' if own else 'blocked',str(len(own))+' Reels')
    profiles,rows,hits,patterns=study(cfg,cache,now)
    emit('Radar','done' if rows else 'blocked',f'{len(rows)} Reels · {len(hits)} signala')
    tests=load('trials.json')
    for row in tests.get('results',[]):
        if row['account']!=user: raise ValueError('Trial account mismatch')
        row['url']='https://www.instagram.com/reel/'+code(row['url'])+'/'
    trials=cycle.review(tests)
    ideas=plan(cfg,rows,hits,history,now)
    emit('Plan','done' if ideas else 'blocked',str(len(ideas))+' ideja')
    live.atomic(root/'learning.json',json.dumps(memory,allow_nan=False))
    return dict(username=user,asof=now.isoformat(),captured=report.get('captured'),own=own,
                median=median(views) if views else None,profiles=profiles,hits=hits,patterns=patterns,
                ideas=ideas,trials=trials,unmatched=sorted(set(extra)-seen))

def render(data):
    payload=json.dumps(data,ensure_ascii=True,allow_nan=False).replace('<',r'\u003c')
    return (ASSETS/'radar.html').read_text(encoding='utf8').replace('/*DATA*/{}',payload)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--username',required=True)
    p.add_argument('--workspace',type=Path,default=Path('instagram-workspace/.growth'))
    p.add_argument('--discover',action='store_true')
    p.add_argument('--session',type=Path)
    p.add_argument('--output',type=Path)
    a=p.parse_args()
    os.umask(0o077)
    root=a.workspace
    root.mkdir(parents=True,exist_ok=True)
    user=discovery.handle(a.username)
    cfg=read(root/'strategy.json',{'username':user})
    if cfg['username']!=user: raise ValueError('Strategy account mismatch')
    handles=list(dict.fromkeys(map(discovery.handle,cfg.get('handles',[]))))
    if len(handles)>50: raise ValueError('Max 50')
    session=a.session or live.start(root.parent/'live','LeHari IG 1.7',False)
    print(session.resolve()/'index.html',flush=True)
    def emit(task,state,note):
        live.record(session,task,state,note,'Studio','process')
    with ig.runner_lock(root):
        emit('Studio 1.7','running','Analiza')
        try:
            if a.discover:
                try:
                    discovery.refresh(root,user,handles,emit)
                except (ig.GrowthError,OSError):
                    emit('Discovery','blocked','Pristup nije dostupan. Provjeri datume u panelu.')
            data=build(root,cfg,user,datetime.now(timezone.utc),emit)
            path=a.output or root/'LeHari-IG.html'
            emit('Studio 1.7','done','Analiza završena')
            if not a.session:
                live.record(session,'LeHari IG 1.7','done','Pregled spreman',kind='session')
            data['events']=read(session/'events.json',[])
            live.atomic(path,render(data))
            live.atomic(root/'radar.json',json.dumps(data,ensure_ascii=False,allow_nan=False))
            print(path.resolve())
        except Exception:
            emit('Studio 1.7','failed','Provjeri povezivanje i ulazne podatke')
            raise

if __name__=='__main__':
    main()
