"""Freeze delivered static files, start independent players and rebuild the verified CSV."""
import argparse
import csv
import json
import os
import random
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from play import HERE, COUNTS, GOALS, PLAY_TEMPLATE, RATINGS, digest, dump, run
from vision_session import BASE

GAMES = ('water-sort','gem-match','2048','retroban')
MODEL = 'gpt-6.2-sol'
SITE = HERE.parent/'site'/'games'
TRIALS = HERE/'trials'

def signature(directory,ignore=()):
    items={p.relative_to(directory).as_posix():digest(p.read_bytes()) for p in sorted(directory.rglob('*'))
        if p.is_file() and p.relative_to(directory).as_posix() not in ignore}
    return digest(json.dumps(items,sort_keys=True,ensure_ascii=True).encode()),len(items)

def matches_seal(directory,sealed):
    if list(signature(directory))==list(sealed):return True
    license_file='style/fonts/LICENSE-Apache-2.0.txt'
    return (directory.parent.name=='2048' and (directory/license_file).is_file()
        and list(signature(directory,ignore=[license_file]))==list(sealed))

def design():
    path=HERE/'protocol.json'
    if path.exists():return json.loads(path.read_text(encoding='utf8'))
    rows=[dict(game=g,version=v,trial_number=n) for g in GAMES for v in ('A','B') for n in range(1,6)]
    random.Random(86149).shuffle(rows)
    for j,row in enumerate(rows,1):row['trial_id']=f'VP{j:03}'
    data=dict(model=MODEL,auth='ChatGPT subscription via local Codex app-server; no API key',game_goals=GOALS,
        neutral_player_instruction=BASE,play_prompt_template=PLAY_TEMPLATE,rating_prompt=RATINGS,
        isolation='New ephemeral thread, blank directory, no inherited instruction sources, no model tools; new Chrome session and fresh browser context per trial. No assignment labels or other plays sent to models.',
        limits='No selective rating retries. Preserve an interruption with cause. The earliest complete interaction meeting protocol is counted. Browser startup failures are technical attempts.',
        unit='One model conversation and isolated play session per rating. All 40 run the same model; no claim to represent 40 humans or 40 model architectures.',
        rows=rows)
    dump(path,data);return data

def verify(out):
    result=json.loads((out/'verified-rating.json').read_text(encoding='utf8'))
    ev=[json.loads(x) for x in (out/'events.jsonl').read_text(encoding='utf8').splitlines()]
    session=ev[0];rating=ev[-1]
    assert session['type']=='session' and session['sources']==[] and session['model']==MODEL
    assert rating['type']=='rating' and rating['prompt']==RATINGS
    decisions=[e for e in ev if e['type']=='decision']
    turns=[r['turn'] for r in decisions+[rating]]
    assert decisions and len(set(turns))==len(turns)
    for e in decisions+[rating]:assert digest((out/e['frame']).read_bytes())==e['sha256']
    for col in ('engagement','functionality','willingness_to_continue'):
        assert result[col]==rating['response'][col] and type(result[col])==int and 1<=result[col]<=10
    assert result['total']==sum(result[k] for k in ('engagement','functionality','willingness_to_continue'))
    delivered=[e for e in ev if e['type']=='delivery']
    assert all(e['turn'] in turns for e in delivered)
    assert sum(d['counted'] for d in delivered)==result['play_operations'] and result['play_operations']>0
    for e in decisions:
        ops=e['response']['operations']
        recv=[d for d in delivered if d['turn']==e['turn']]
        assert len(recv)<=len(ops)
        assert all(d['kind']==o['kind'] and d['inputs']==o['inputs'][:len(d['inputs'])] for d,o in zip(recv,ops))
    game=result['game'];end=result['reason_for_stopping']
    assert ((end=='operation_goal' and result['play_operations']>=COUNTS[game]) or
        (end=='visible_terminal' and decisions[-1]['response']['terminal']) or
        (end=='12_minute_limit' and game=='gem-match' and result['seconds']>=720))
    return result

def collect():
    if not TRIALS.exists():return
    rows=[]
    for p in sorted(TRIALS.glob('*/attempt-*/verified-rating.json')):
        r=verify(p.parent)
        if any(x['trial_id']==r['trial_id'] for x in rows):raise RuntimeError('Duplicate eligible rating')
        rows.append(r)
    if rows:
        assert len({x['thread_id'] for x in rows})==len(rows)
        tmp=HERE/('ratings-write-'+uuid.uuid4().hex+'.tmp')
        with tmp.open('w',encoding='utf-8-sig',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
        tmp.replace(HERE/'ratings.csv')
    return len(rows)

def play_slot(row,seals):
    g,v,n=row['game'],row['version'],row['trial_number'];folder=SITE/g/v
    signature_before=signature(folder)
    assert matches_seal(folder,seals[g+'/'+v]), 'Stimulus differs from frozen game'
    td=TRIALS/row['trial_id'];td.mkdir(exist_ok=True,parents=True)
    if list(td.glob('attempt-*/verified-rating.json')):return 'complete'
    lock=td/'active.lock'
    try: lock.open('x').close()
    except FileExistsError:return 'busy'
    try:
        for i in range(1,4):
            dest=td/f'attempt-{i:02}'
            if dest.exists():continue
            try:
                r=run(g,v,n,row['trial_id'],folder,dest,MODEL)
                assert signature(folder)==signature_before
                assert r==verify(dest)
                dump(dest/'stimulus.json',dict(game=g,version=v,sha256=signature_before[0],file_count=signature_before[1]))
                return 'verified'
            except Exception as exc:
                dest.mkdir(parents=True,exist_ok=True)
                dump(dest/'interruption.json',dict(type=type(exc).__name__,reason=str(exc)[:700]))
                if (dest/'verified-rating.json').exists(): raise
                print('interrupted',row['trial_id'],type(exc).__name__,str(exc)[:240],flush=True)
                time.sleep(4)
        return 'exhausted'
    finally:lock.unlink(missing_ok=True)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['design','run','collect'])
    parser.add_argument('--games',nargs='+',choices=GAMES,default=GAMES)
    parser.add_argument('--workers',type=int,default=5)
    args=parser.parse_args();study=design()
    if args.mode=='design':return
    if args.mode=='collect':print('verified',collect());return
    seal_file=HERE/'stimulus-hashes.json'
    seals=json.loads(seal_file.read_text(encoding='utf8')) if seal_file.exists() else {}
    for g in args.games:
        for v in ('A','B'):
            key=g+'/'+v;sig=list(signature(SITE/g/v))
            if key in seals:
                assert matches_seal(SITE/g/v,seals[key])
            else:seals[key]=sig
    dump(seal_file,seals)
    rows=[r for r in study['rows'] if r['game'] in args.games]
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures={pool.submit(play_slot,row,seals):row for row in rows}
        for f in as_completed(futures):
            row=futures[f];print(row['trial_id'],row['game'],row['version'],f.result(),flush=True)
            collect()
    print('verified',collect(),flush=True)
if __name__=='__main__':main()
