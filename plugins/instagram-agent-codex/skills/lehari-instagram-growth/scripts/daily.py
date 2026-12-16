"""Run once, suitable for the owner's local scheduler."""
import argparse, sys, subprocess
from pathlib import Path
import live
p=argparse.ArgumentParser()
p.add_argument('--username',required=True)
p.add_argument('--output',type=Path)
a=p.parse_args()
s=Path(__file__).resolve().parent
folder=live.start(Path('instagram-workspace/live'),'Daily Studio',False)
args=['--username',a.username,'--session',str(folder)]
insights=subprocess.run([sys.executable,str(s/'insights_panel.py'),*args])
extra=['--output',str(a.output)] if a.output else []
radar=subprocess.run([sys.executable,str(s/'radar.py'),*args,'--discover',*extra])
failed=insights.returncode or radar.returncode
live.record(folder,'Daily Studio','blocked' if failed else 'done','Check data freshness',kind='session')
sys.exit(failed)
