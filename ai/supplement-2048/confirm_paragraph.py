"""Locate each side's complete rendered How to play paragraph in the actual participant frames."""
import csv
import json
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent

def mask(path):
    with Image.open(path) as im:
        return im.convert('L').point(lambda x:255 if x<190 else 0).crop((230,0,716,960))

def audit():
    # All the letters in each reference paragraph were visually checked in the indicated frame.
    pattern={}
    for version,ref,top,bottom in [('A','ADV01',323,417),('B','ADV02',253,321)]:
        path=next((HERE/'trials'/ref).glob('*/frame-001.png'))
        pattern[version]=mask(path).crop((0,top,486,bottom)).tobytes()
    results=[]
    for study,root in [('primary',HERE.parent),('diagnostic',HERE)]:
        with (root/'ratings.csv').open(encoding='utf-8-sig') as fd:rows=list(csv.DictReader(fd))
        for r in rows:
            if r['game']!='2048':continue
            directory=next((root/'trials'/r['trial_id']).glob('*/verified-rating.json')).parent
            rec=[json.loads(x) for x in (directory/'events.jsonl').read_text(encoding='utf8').splitlines()]
            first=next(i for i,e in enumerate(rec) if e['type']=='delivery' and e['counted'])
            frames=[]
            for i,e in enumerate(rec):
                if e['type'] not in ('decision','rating'):continue
                offset=mask(directory/e['frame']).tobytes().find(pattern[r['version']])
                if offset>=0 and offset%486==0:
                    frames.append(dict(frame=e['frame'],y=offset//486,before_gameplay=i<first))
            results.append(dict(study=study,trial=r['trial_id'],version=r['version'],frames=frames))
    assert sum(bool(s['frames']) for s in results if s['study']=='primary')==0
    assert sum(any(f['before_gameplay'] for f in s['frames']) for s in results if s['study']=='diagnostic')==10
    (HERE/'paragraph-evidence.json').write_text(json.dumps(results,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':audit()
