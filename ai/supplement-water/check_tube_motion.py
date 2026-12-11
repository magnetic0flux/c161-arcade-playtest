"""Compare the visibly colored liquid in the clicked tube before and after its selection."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
def read(path):
    with Image.open(path) as im:return np.asarray(im.convert('RGB'),dtype=np.int16)
def main():
    data=json.loads((HERE/'selected-frames.json').read_text(encoding='utf8'))
    out=[]
    for r in data:
        directory=next((HERE/'trials'/r['trial']).glob('*/verified-rating.json')).parent
        for pair in r['pours']:
            x=pair['source_xy'][0]
            before=read(directory/pair['before'])
            after=read(directory/pair['observed'])
            # The water tube is a tall solid-color shape. Compare only its central strip,
            # and weight fully saturated liquid pixels instead of the animated backdrop.
            original=before[280:540,x-10:x+11]
            mask=(original.max(axis=2)-original.min(axis=2)>55)&(original.max(axis=2)>135)
            if np.sum(mask)<50:continue
            losses={d:float(np.abs(original-after[280+d:540+d,x-10:x+11])[mask].mean()) for d in range(-16,5)}
            best=min(losses,key=losses.get)
            out.append(dict(trial=r['trial'],version=r['version'],source_frame=pair['before'],
                observed_frame=pair['observed'],source_x=x,source_y=pair['source_xy'][1],sample_pixels=int(mask.sum()),
                dy=best,error_at_zero=round(losses[0],4),error_at_best=round(losses[best],4),
                gold_pixels=pair['gold'],visibly_raised=best<0 and losses[best]<losses[0]-0.1))
    (HERE/'tube-motion.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
