"""Run the local research and review jobs in parallel and build a fresh plan."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import subprocess
import sys
import live

HERE = Path(__file__).resolve().parent
JOBS = {'rank': 'ig-viral', 'review': 'ig-audit', 'plan': 'ig-plan'}


def run(folder, mode, source):
    name = JOBS[mode]
    def mark(state, note):
        live.record(folder, name, state, note, 'Python', 'process')
    mark('running', mode.title())
    try:
        result = subprocess.run([sys.executable, str(HERE / 'cycle.py'), mode, str(source)],
                                stdout=subprocess.PIPE, check=True, encoding='utf-8')
        obj = json.loads(result.stdout)
        live.atomic(folder / (mode + '.json'), result.stdout)
        notes = {
            'rank': f"{len(obj.get('ranked', []))} eligible · {len(obj.get('gaps', []))} excluded",
            'review': f"{len(obj.get('decisions', []))} comparisons · {len(obj.get('excluded', []))} excluded",
            'plan': f"{len(obj.get('slots', []))} planned · {obj.get('open_slots')} open",
        }
        mark('done', notes[mode] + ' · ' + mode + '.json')
    except BaseException:
        mark('failed', 'Check input and terminal diagnostics')
        raise


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('input', type=Path)
    parser.add_argument('--quiet', action='store_true')
    parser.add_argument('--title', default='Instagram growth review')
    args = parser.parse_args()
    folder = live.start(Path('instagram-workspace/live'), args.title, not args.quiet and not live.os.getenv('LEHARI_NO_OPEN'))
    for name in JOBS.values():
        live.record(folder, name, 'queued', 'Ready', 'Python', 'process')
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(run, folder, mode, args.input) for mode in ('rank', 'review')]
            for job in jobs:
                job.result()
    except BaseException:
        live.record(folder, JOBS['plan'], 'blocked', 'Resolve input errors', 'Python', 'process')
        live.record(folder, args.title, 'failed', 'Review diagnostics', kind='session')
        raise
    try:
        run(folder, 'plan', args.input)
    except BaseException:
        live.record(folder, args.title, 'failed', 'Check calendar inputs', kind='session')
        raise
    live.record(folder, args.title, 'done', 'Reports saved beside this board', kind='session')


if __name__ == '__main__':
    main()
