"""Water Sort diagnostic: independent participants and one click per fresh screenshot."""
import copy
import csv
import json
import random
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from play import MOVE,RATINGS,digest,dump,run
from run_batch import MODEL,SITE,matches_seal,signature,verify

PROMPT=("Play this browser game until you have attempted five intentional pours or reached the end of a level, "
    "whichever comes first. The screenshot is the entire current viewport, 960 by 960 pixels. Coordinates are "
    "integer pixels from the top-left. Choose at most ONE click for this screenshot. First select the source tube "
    "with a single click, inspect the next screenshot yourself, and only then decide and click its destination. "
    "This applies to every pour. Mark start/menu clicks and source-only clicks as kind=interface. Mark each "
    "intended destination click as kind=play. Give only a short literal observation of the latest image. "
    "Set terminal=true and return no inputs only if the image visibly shows the level is over. "
    "Use remaining_moves=-1 unless a remaining-moves number is explicitly displayed. Use 0 for unused coordinate fields and an empty string for the unused key.")
LIMITED=copy.deepcopy(MOVE)
op=LIMITED['properties']['operations'];op['maxItems']=1
op['items']['properties']['inputs']['maxItems']=1
op['items']['properties']['inputs']['items']['properties']['type']['enum']=['click']

def register():
    path=HERE/'manifest.json'
    if path.exists():return json.loads(path.read_text(encoding='utf8'))
    rows=[dict(version=v,trial_number=n) for v in ('A','B') for n in range(1,6)]
    random.Random(948437).shuffle(rows)
    for i,r in enumerate(rows,1):r['trial_id']=f'WSV{i:02}'
    m=dict(purpose='Post-primary new single-click diagnostic; report separately. Retain all complete ratings even if exposure is weak.',
        model=MODEL,prompt=PROMPT,action_schema=LIMITED,rating_prompt=RATINGS,rows=rows,
        stimulus={v:signature(SITE/'water-sort'/v) for v in ('A','B')},
        primary_protocol_sha=digest((HERE.parent/'protocol.json').read_bytes()),
        visual_check='For each destination click retain the prior source click and intervening screenshot. Independently count the known selected-outline RGB pixels after play. The participants receive no feature description, color name or assignment.')
    dump(path,m);return m

def one(row,m):
    folder=SITE/'water-sort'/row['version'];assert matches_seal(folder,m['stimulus'][row['version']])
    trial=HERE/'trials'/row['trial_id'];trial.mkdir(parents=True,exist_ok=True)
    if list(trial.glob('*/verified-rating.json')):return
    for i in range(1,4):
        dest=trial/f'attempt-{i:02}'
        if dest.exists():continue
        try:
            run('water-sort',row['version'],row['trial_number'],row['trial_id'],folder,dest,MODEL,
                prompt_override=PROMPT,action_schema=LIMITED)
            verify(dest);return
        except Exception as e:
            dest.mkdir(exist_ok=True,parents=True)
            dump(dest/'interruption.json',dict(error=type(e).__name__,message=str(e)[:500]))
            if (dest/'verified-rating.json').exists():raise
            time.sleep(3)
    raise RuntimeError('Incomplete water diagnostic')

def gold(path):
    with Image.open(path) as im:
        return sum(n for n,rgb in im.convert('RGB').getcolors(maxcolors=960*960) if rgb==(255,225,115))

def collect():
    rows=[];evidence=[]
    for p in sorted((HERE/'trials').glob('*/*/verified-rating.json')):
        d=p.parent;r=verify(d)
        ev=[json.loads(s) for s in (d/'events.jsonl').read_text(encoding='utf8').splitlines()]
        used=[e for e in ev if e['type']=='delivery' and e['inputs']]
        assert all(len(e['inputs'])==1 and e['inputs'][0]['type']=='click' for e in used)
        frames={e['frame']:gold(d/e['frame']) for e in ev if e['type'] in ('decision','rating')}
        pairs=[]
        for i,e in enumerate(used):
            if e['counted'] and i and not used[i-1]['counted']:
                src=used[i-1]
                assert src['turn']!=e['turn'] and src['frame']!=e['frame']
                pairs.append(dict(before=src['frame'],source_xy=[src['inputs'][0]['x'],src['inputs'][0]['y']],
                    observed=e['frame'],gold=frames[e['frame']],destination_xy=[e['inputs'][0]['x'],e['inputs'][0]['y']]))
        r['separately_observed_source_screens']=len(pairs)
        r['gold_selected_source_screens']=sum(b['gold']>0 for b in pairs)
        r['maximum_gold_pixels']=max(frames.values())
        evidence.append(dict(trial=r['trial_id'],version=r['version'],frames=frames,pours=pairs))
        rows.append(r)
    assert len(rows)==10 and len({r['thread_id'] for r in rows})==10
    previous=set()
    for f in (HERE.parent/'ratings.csv',HERE.parent/'supplement-2048'/'ratings.csv'):
        with f.open(encoding='utf-8-sig') as fp:previous|={r['thread_id'] for r in csv.DictReader(fp)}
    assert not previous & {r['thread_id'] for r in rows}
    with (HERE/'ratings.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    dump(HERE/'selected-frames.json',evidence)
    print('Verified water diagnostic',len(rows),flush=True)

if __name__=='__main__':
    m=register()
    if '--register' not in sys.argv:
        with ThreadPoolExecutor(max_workers=5) as pool:list(pool.map(lambda r:one(r,m),m['rows']))
        collect()
