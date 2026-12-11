"""A separately registered ten-player 2048 instructions-exposure diagnostic."""
import csv
import json
import random
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from play import PLAY_TEMPLATE,RATINGS,digest,dump,run
from run_batch import MODEL,SITE,signature,matches_seal,verify

GOAL=("Before moving any tiles, scroll down to this game's own instructions, and inspect a fresh screenshot "
      "where the gameplay instructions are visible. Briefly describe one visible instruction in your next observation. "
      "Then scroll back to the board, inspect it, and attempt at least eight directional tile moves, or stop if the game ends.")

def register():
    path=HERE/'manifest.json'
    if path.exists():return json.loads(path.read_text(encoding='utf8'))
    rows=[dict(version=v,trial_number=i) for v in ('A','B') for i in range(1,6)]
    random.Random(93982).shuffle(rows)
    for i,r in enumerate(rows,1):r['trial_id']=f'ADV{i:02}'
    m=dict(purpose='Separately report the gameplay scores of ten new sessions after viewing the built-in rules. Do not combine with the primary forty or substitute for a primary rating.',
        model=MODEL,prompt=PLAY_TEMPLATE.format(goal=GOAL),rating_prompt=RATINGS,rows=rows,
        primary_protocol_sha=digest((HERE.parent/'protocol.json').read_bytes()),
        stimulus={v:signature(SITE/'2048'/v) for v in ('A','B')},
        success='A new agent has rendered a frame with the rules before its first directional gameplay input. Document visible frames and operator delivery. Distinguish observed and missed exposure; do not replace a complete low-exposure session.')
    dump(path,m);return m

def run_one(row,manifest):
    d=HERE/'trials'/row['trial_id'];d.mkdir(exist_ok=True,parents=True)
    if list(d.glob('attempt-*/verified-rating.json')):return
    # Pre-browser asset seal checks do not create a player session.
    for i in range(1,10):
        attempt=d/f'attempt-{i:02}'
        if attempt.exists():continue
        try:
            folder=SITE/'2048'/row['version']
            assert matches_seal(folder,manifest['stimulus'][row['version']]), 'Gameplay files differ from the original seal'
            run('2048',row['version'],row['trial_number'],row['trial_id'],folder,attempt,MODEL,GOAL)
            verify(attempt)
            return
        except Exception as e:
            attempt.mkdir(exist_ok=True,parents=True)
            dump(attempt/'interruption.json',dict(error=type(e).__name__,message=str(e)[:500]))
            if (attempt/'verified-rating.json').exists():raise
            time.sleep(3)
    raise RuntimeError('Supplementary trial failed three times')

def collect():
    rows=[]
    for path in sorted((HERE/'trials').glob('*/*/verified-rating.json')):
        p=path.parent;r=verify(p)
        events=[json.loads(x) for x in (p/'events.jsonl').read_text(encoding='utf8').splitlines()]
        play=next(i for i,e in enumerate(events) if e['type']=='delivery' and e['counted'])
        early=events[:play]
        scroll=next((i for i,e in enumerate(early) if e['type']=='delivery' and any(c['type']=='scroll' and c['y2']>0 for c in e['inputs'])),None)
        exposed=[e for e in early[(scroll+1) if scroll is not None else len(early):] if e['type']=='decision' and
            re.search(r'merge|swipe|press.*arrow|combine',e['response']['observation'],re.I) and
            not re.search(r'not (?:yet )?visible',e['response']['observation'],re.I)]
        r['rule_frames_before_first_move']='|'.join(e['frame'] for e in exposed)
        r['description_first_rule_frame']=exposed[0]['response']['observation'] if exposed else ''
        rows.append(r)
    assert len(rows)==10 and len({r['thread_id'] for r in rows})==10
    primary=set()
    with (HERE.parent/'ratings.csv').open(encoding='utf-8-sig') as f:primary={r['thread_id'] for r in csv.DictReader(f)}
    assert not primary & {r['thread_id'] for r in rows}
    with (HERE/'ratings.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print('Supplement eligible',len(rows),'with rule frames',sum(bool(r['rule_frames_before_first_move']) for r in rows),flush=True)

if __name__=='__main__':
    m=register()
    if '--register' not in sys.argv:
        with ThreadPoolExecutor(max_workers=3) as pool:
            list(pool.map(lambda r:run_one(r,m),m['rows']))
        collect()
