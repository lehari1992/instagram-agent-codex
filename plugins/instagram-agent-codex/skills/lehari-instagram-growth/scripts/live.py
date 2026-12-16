"""LeHari local event board. No server, telemetry, prompt capture or shell eval."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid
import webbrowser

HERE = Path(__file__).resolve().parent
STATES = ('queued', 'running', 'done', 'blocked', 'failed')


def atomic(path, data):
    temp = path.with_name(uuid.uuid4().hex + '.tmp')
    with temp.open('x', encoding='utf-8') as out:
        out.write(data)
    os.replace(temp, path)


def record(folder, task, state, note='', actor='Codex', kind='skill'):
    if state not in STATES or not task.strip():
        raise ValueError('Check task and state')
    row = dict(task=task[:80], state=state, note=note[:180], actor=actor[:48],
               kind=kind, at=time.time_ns() // 1000000)
    with (folder / 'lock').open('a+b') as lock:
        if os.name == 'nt':
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        path = folder / 'events.json'
        rows = json.loads(path.read_text(encoding='utf-8')) if path.exists() else []
        rows.append(row)
        data = json.dumps(rows, ensure_ascii=True).replace('<', r'\u003c')
        atomic(path, data)
        atomic(folder / 'feed.js', 'window.receive(' + data + ');')


def start(root, title, show):
    folder = root / (time.strftime('%Y%m%d-%H%M%S-') + uuid.uuid4().hex[:8])
    folder.mkdir(mode=0o700, parents=True)
    board = folder / 'index.html'
    atomic(board, (HERE.parent / 'assets/live.html').read_text(encoding='utf-8'))
    record(folder, title, 'running', 'Session opened', kind='session')
    print(folder.resolve(), flush=True)
    if show:
        url = board.resolve().as_uri()
        if sys.platform == 'darwin':
            if subprocess.call(['open', url]):
                print(url, file=sys.stderr)
        elif not webbrowser.open_new(url):
            print(url, file=sys.stderr)
    return folder


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest='action', required=True)
    a = sub.add_parser('start')
    a.add_argument('title')
    a.add_argument('--root', type=Path, default=Path('instagram-workspace/live'))
    a.add_argument('--quiet', action='store_true')
    for action in ('event', 'run', 'finish'):
        a = sub.add_parser(action)
        a.add_argument('folder', type=Path)
        if action != 'finish':
            a.add_argument('task')
        if action == 'run':
            a.add_argument('command', nargs=argparse.REMAINDER)
        else:
            a.add_argument('state', choices=STATES if action == 'event' else STATES[2:])
            a.add_argument('note', nargs='?', default='')
            a.add_argument('--actor', default='Codex')
    args = p.parse_args()
    if args.action == 'start':
        start(args.root, args.title, not args.quiet and not os.getenv('LEHARI_NO_OPEN'))
        return 0
    folder = args.folder
    rows = json.loads((folder / 'events.json').read_text(encoding='utf-8'))
    if args.action == 'event':
        record(folder, args.task, args.state, args.note, args.actor)
    elif args.action == 'finish':
        latest = {(e['actor'], e['task'], e['kind']): e['state'] for e in rows[1:]}
        if args.state == 'done' and any(v != 'done' for v in latest.values()):
            p.error('Resolve unfinished tasks first')
        record(folder, rows[0]['task'], args.state, args.note, kind='session')
    else:
        cmd = args.command
        if cmd and cmd[0] == '--':
            cmd = cmd[1:]
        if not cmd:
            p.error('Supply a command')
        code = 1
        record(folder, args.task, 'running', 'Process started', 'Local', 'process')
        try:
            code = subprocess.call(cmd)
        except KeyboardInterrupt:
            code = 130
        finally:
            record(folder, args.task, 'done' if code == 0 else 'failed',
                   'Exit ' + str(code), 'Local', 'process')
        return code
    return 0


if __name__ == '__main__':
    sys.exit(main())
