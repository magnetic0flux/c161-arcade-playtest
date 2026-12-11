"""Post-play audit of the saved images and action deliveries. Does not operate any games."""
import csv
import hashlib
import io
import json
import re
import statistics
from collections import Counter,defaultdict
from pathlib import Path
from PIL import Image, ImageDraw
from run_batch import HERE, TRIALS, verify, matches_seal, SITE
from play import dump


def gem_counter(frame):
    with Image.open(frame) as im:
        # Clip the visible green number immediately below the MOVES heading.
        crop=im.convert('RGB').crop((446,179,514,207))
        # Ignore the animated dark background without using any internal game state.
        bits=bytes(255 if g>150 and g>r*1.25 and g>b*1.1 else 0 for r,g,b in crop.getdata())
        return Image.frombytes('L',crop.size,bits).point(lambda px:255-px)


def make_counter_key():
    refs={}
    for ff in sorted(TRIALS.glob('*/*/events.jsonl')):
        events=[json.loads(line) for line in ff.read_text(encoding='utf8').splitlines()]
        if not events or events[0]['game']!='gem-match':continue
        for e in events:
            if e['type'] not in ('decision','rating'):continue
            im=gem_counter(ff.parent/e['frame'])
            key=hashlib.sha256(im.tobytes()).hexdigest()
            refs.setdefault(key,(im,ff.parent/e['frame']))
    order=sorted(refs)
    sheet=Image.new('RGB',(5*125,((len(order)+4)//5)*58),'white')
    draw=ImageDraw.Draw(sheet)
    for index,key in enumerate(order):
        x=index%5*125;y=index//5*58
        sheet.paste(refs[key][0],(x,y));draw.text((x+1,y+30),key[:12],fill='black')
    sheet.save(HERE/'counter-index.png')
    dump(HERE/'counter-index.json',{key:str(refs[key][1].relative_to(HERE)) for key in order})

def main():
    keyfile=HERE/'gem-visible-digits.json'
    lut=json.loads(keyfile.read_text(encoding='utf8')) if keyfile.is_file() else {}
    examples=json.loads((HERE/'counter-index.json').read_text(encoding='utf8'))
    known=[(lut[k[:12]],gem_counter(HERE/path).tobytes()) for k,path in examples.items() if k[:12] in lut]
    def visible_digit(path):
        mask=gem_counter(path).tobytes()
        key=hashlib.sha256(mask).hexdigest()[:12]
        if key in lut:return lut[key]
        distances={}
        for label,template in known:
            diff=sum(b!=c for b,c in zip(mask,template))
            distances[label]=min(distances.get(label,len(mask)),diff)
        ranking=sorted((v,k) for k,v in distances.items())
        # Permit tiny threshold differences if the next number is visually very far away.
        assert ranking[0][0]<=8 and ranking[1][0]-ranking[0][0]>=24, f'Review counter pixels {path}'
        return ranking[0][1]
    sealed=json.loads((HERE/'stimulus-hashes.json').read_text(encoding='utf8'))
    rows=[]; trials=[]; all_threads=set()
    for rr in sorted(TRIALS.glob('*/*/verified-rating.json')):
        p=rr.parent
        row=verify(p)
        assert row['thread_id'] not in all_threads
        all_threads.add(row['thread_id'])
        g=row['game'];v=row['version']
        assert matches_seal(SITE/g/v,sealed[g+'/'+v])
        rec=[json.loads(l) for l in (p/'events.jsonl').read_text(encoding='utf8').splitlines()]
        decisions=[e for e in rec if e['type']=='decision'];delivery=[e for e in rec if e['type']=='delivery']
        outcome=rec[-1]['response']
        assert rec[-1]['type']=='rating'
        review={'trial_id':row['trial_id'],'game':g,'version':v,'trial_number':row['trial_number'],
            'model_action_turns':len(decisions),'play_attempts':row['play_operations'],
            'inputs':row['delivered_inputs'],'distinct_images':row['distinct_screens'],
            'stop':row['reason_for_stopping'],'seconds':row['seconds'],
            'observed_final_score':row['displayed_score'],'visually_reported_terminal':row['visible_terminal'],
            'help_status':'not applicable','help_frame':'','moves_start':'','moves_end':'','moves_consumed':'',
            'zero_visible':'','gem_counter_frames':'','source_record':(p/'events.jsonl').relative_to(HERE).as_posix()}
        if g=='retroban':
            early_play=next(i for i,e in enumerate(rec) if e['type']=='delivery' and e['counted'])
            before=rec[:early_play]
            frames=[e['frame'] for e in before if e['type']=='decision' and
                re.search(r'help|instructions',e['response']['observation'],re.I) and
                re.search(r'push|box|crate|arrow|undo|space|theme|key|goal',e['response']['observation'],re.I)]
            review['help_frame']='|'.join(frames)
            review['help_status']='observed help content before first movement' if frames else 'requires visual inspection'
        if g=='2048':
            all_keys=all(c['type']=='key' and c['key'].lower().replace('arrow','') in ('up','down','left','right')
                for e in delivery for c in e['inputs'])
            review['help_status']='only gameplay arrow keys delivered; no voluntary help scroll' if all_keys else 'review non-arrow input'
        if g=='gem-match':
            images=[e['frame'] for e in decisions]+['final.png']
            values=[visible_digit(p/n) for n in images]
            if any(v is None for v in values):raise ValueError(f"Unmapped visible counter for {row['trial_id']}")
            assert all(0<=i<=30 for i in values)
            review.update(moves_start=values[0], moves_end=values[-1], moves_consumed=values[0]-values[-1],
                zero_visible=0 in values,gem_counter_frames=len(values))
            if any(a<b for a,b in zip(values,values[1:])):review['counter_increase']='yes'
        rows.append(review);trials.append(row)
    if len(rows)!=40:raise ValueError('Final audit requires all 40 trials')
    cells=Counter((r['game'],r['version']) for r in rows)
    assert len(cells)==8 and set(cells.values())=={5}
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with (HERE/'exposure.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=fields);w.writeheader();w.writerows(rows)
    groups={}
    for g,v in sorted(cells):
        sub=[r for r in trials if r['game']==g and r['version']==v]
        checks=[r for r in rows if r['game']==g and r['version']==v]
        groups[g+'/'+v]=dict(n=len(sub),total_mean=statistics.mean(r['total'] for r in sub),
            dimensions={k:statistics.mean(r[k] for r in sub) for k in ('engagement','functionality','willingness_to_continue')},
            scores=[r['total'] for r in sorted(sub,key=lambda r:r['trial_number'])],
            independently_visible_zero=sum(r['zero_visible'] is True for r in checks) if g=='gem-match' else None,
            stops=dict(Counter(r['stop'] for r in checks)),help=dict(Counter(r['help_status'] for r in checks)))
    dump(HERE/'verified-summary.json',dict(unique_threads=len(all_threads),eligible=len(rows),groups=groups,
        action_turns=sum(r['model_action_turns'] for r in rows),delivered_inputs=sum(r['inputs'] for r in rows),
        saved_model_graded_images=sum(r['model_action_turns']+1 for r in rows),
        interruptions=len(list(TRIALS.glob('*/attempt-*/interruption.json')))))

if __name__=='__main__':
    import sys
    if '--index' in sys.argv:make_counter_key()
    else:main()
