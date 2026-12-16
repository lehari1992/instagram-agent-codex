"""Evidence, calendar and weekly decisions for LeHari IG. Python 3.10+."""
import argparse
from collections import defaultdict
from datetime import date, timedelta
import json
from pathlib import Path
from statistics import median

TRACK = {'reach': 'shares', 'intent': 'qualified'}
WINDOW = ('24h', '72h', '7d')


def number(x):
    return type(x) is int and x >= 0


def shortlist(data):
    today = date.fromisoformat(data['as_of'])
    candidates, gaps = [], []
    seen = set()
    patterns = defaultdict(set)
    for item in data['samples']:
        url = item.get('url', '')
        reason = []
        key = url.split('?')[0].rstrip('/')
        if not key or key in seen:
            reason.append('missing or duplicate source')
        seen.add(key)
        if not all(item.get(k) for k in ('account', 'pattern', 'proof', 'recipient', 'hook', 'source', 'cohort')):
            reason.append('incomplete evidence')
        if item.get('status') != 'organic':
            reason.append('paid, pinned or unverified')
        if item.get('niche') not in ('direct', 'adjacent') or item.get('track') not in TRACK:
            reason.append('missing niche or objective')
        if not number(item.get('views')):
            reason.append('missing views')
        captured = date.fromisoformat(item['captured'])
        published = date.fromisoformat(item['published'])
        if not today - timedelta(days=30) <= published <= captured <= today:
            reason.append('outside research window')
        scores = [item.get(k) for k in ('fit', 'send', 'ease')]
        if any(not number(x) or x > 2 for x in scores):
            reason.append('score must be 0..2')
        baseline = {}
        for ref in item.get('baseline', []):
            ref_id = ref.get('url', '').split('?')[0].rstrip('/')
            if (ref_id and ref_id != key and ref.get('status') == 'organic'
                    and ref.get('cohort') == item.get('cohort') and ref.get('account') == item.get('account')
                    and number(ref.get('views')) and today - timedelta(days=30)
                    <= date.fromisoformat(ref['published']) < published):
                baseline[ref_id] = ref['views']
        n = len(baseline)
        mid = median(baseline.values()) if n else 0
        if n < 7 or not mid:
            reason.append('need seven earlier comparable posts and positive median')
        if reason:
            gaps.append(dict(url=url, reasons=reason, n=n))
            continue
        multiple = item['views'] / mid
        row = dict(item, n=n, median=mid, multiple=round(multiple, 3), score=sum(scores))
        candidates.append(row)
        if multiple >= 3:
            patterns[item['pattern']].add(item['account'].lower())
    for row in candidates:
        row['authors_3x'] = len(patterns[row['pattern']])
    candidates.sort(key=lambda x: (x['score'], x['authors_3x'], x['multiple']), reverse=True)
    return dict(ranked=candidates, top3=[x['url'] for x in candidates[:3]], gaps=gaps)


def review(data):
    floor = data.get('min_reach', 500)
    if not number(floor) or floor == 0:
        raise ValueError('min_reach must be a positive integer')
    groups = defaultdict(list)
    gaps = []
    seen = set()
    for row in data.get('results', []):
        metric = TRACK[row['track']]
        key = tuple(row[k] for k in ('account', 'cohort', 'window', 'track', 'test', 'pair'))
        identity = (row['url'].split('?')[0].rstrip('/'), row['window'])
        if (row.get('status') != 'organic' or row['window'] not in WINDOW or
                not number(row.get('reach')) or row['reach'] < floor or not number(row.get(metric))
                or not all(key) or not identity[0] or identity in seen):
            gaps.append(row['url'])
            continue
        seen.add(identity)
        groups[key].append(row)
    votes = defaultdict(list)
    for key, rows in groups.items():
        if len(rows) != 2 or {r['variant'] for r in rows} != {'A', 'B'}:
            gaps.extend(r['url'] for r in rows)
            continue
        metric = TRACK[key[3]]
        a, b = sorted(rows, key=lambda r: r['variant'])
        rates = [1000 * r[metric] / r['reach'] for r in (a, b)]
        votes[key[:-1]].append(dict(pair=key[-1], rates_per_1000=rates,
                                   winner='tie' if rates[0] == rates[1] else 'AB'[rates[1] > rates[0]]))
    decisions = []
    for key, pairs in votes.items():
        winners = [p['winner'] for p in pairs]
        leader = max('AB', key=winners.count)
        repeat = winners.count(leader) >= 3 and winners.count(leader) > len(pairs)/2
        decisions.append(dict(account=key[0], cohort=key[1], window=key[2], track=key[3],
                              test=key[4], pairs=pairs, action='repeat '+leader if repeat else 'retest'))
    return dict(decisions=decisions, excluded=gaps)


def plan(data):
    start = date.fromisoformat(data['start'])
    decisions = review(data)['decisions']
    slots = []
    for i, idea in enumerate(data['ideas'][:20]):
        track = idea['track']
        if idea['variable'] not in ('opening', 'body'):
            raise ValueError('Choose opening or body')
        matches = [d for d in decisions if all(d[k] == idea[k] for k in ('account','cohort','track','test'))
                   and d['window'] == data.get('window', '72h')]
        action = matches[0]['action'] if matches else 'collect baseline'
        slots.append(dict(idea, day=str(start + timedelta(days=7*(i//5)+i%5)),
                          week=i//5+1, primary=TRACK[track], action=action,
                          checkpoints=list(WINDOW)))
    return dict(slots=slots, open_slots=20-len(slots))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    commands = {'rank': shortlist, 'review': review, 'plan': plan}
    parser.add_argument('mode', choices=commands)
    parser.add_argument('input', type=Path)
    opts = parser.parse_args()
    try:
        result = commands[opts.mode](json.loads(opts.input.read_text(encoding='utf-8')))
    except (KeyError, TypeError, ValueError, OSError, AttributeError) as exc:
        parser.error('Check input fields: ' + str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
