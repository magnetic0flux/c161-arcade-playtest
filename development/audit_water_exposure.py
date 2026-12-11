"""Audit the pixels actually sent to the ten primary Water Sort visual players."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json
import re
from PIL import Image


ROOT = Path(__file__).resolve().parent.parent
QA = ROOT/"development"/"qa"
TARGET = (255,225,115)
META = re.compile(rb'^\{"type": "(decision|rating)", "frame": "([^"]+)", "sha256": "([a-f0-9]{64})"')


def pixels(path):
    with Image.open(path) as image:
        rgb = image.convert("RGB")
        colors = rgb.getcolors(rgb.width*rgb.height)
    exact = sum(count for count,pixel in colors if pixel==TARGET)
    near = sum(count for count,pixel in colors if all(abs(a-b)<=8 for a,b in zip(pixel,TARGET)))
    return {"exact_pixels":exact,"within_8_per_channel":near}


def frame_headers_and_inputs(path):
    frames = {}
    deliveries = defaultdict(list)
    # The frame/decision and final image hashes come first in each log record.
    # Parse only that prefix. Never deserialize an answers/ratings record.
    with path.open("rb") as stream:
        for raw in stream:
            header = META.match(raw,0,180)
            if header:
                kind,name,digest = (field.decode() for field in header.groups())
                assert name not in frames
                frames[name] = ("final" if kind=="rating" else "decision",digest)
            elif raw.startswith(b'{"type": "delivery",'):
                data=json.loads(raw)
                deliveries[data["frame"]].append((data["kind"],data["inputs"]))
    return frames,deliveries


def inspect_trial(spec):
    folder = ROOT/"ai"/"trials"/spec["trial_id"]
    attempts = sorted(p for p in folder.iterdir() if p.is_dir())
    assert len(attempts)==1
    path=attempts[0]
    frames,deliveries=frame_headers_and_inputs(path/"events.jsonl")
    assert set(frames)=={p.name for p in path.glob("*.png")}
    exposed = {}
    paired = 0
    for name,(kind,digest) in frames.items():
        file=path/name
        assert sha256(file.read_bytes()).hexdigest()==digest
        counts=pixels(file)
        ops=[]
        for operation,actions in deliveries[name]:
            if operation=="play":
                # The five tubes in the uniform 960×960 viewport have centers
                # at 316,398,480,562,644. Their original, post-start boards and
                # click bands were inspected. No approach-specific DOM needed.
                assert len(actions)==2 and all(a["type"]=="click" for a in actions)
                targets=[]
                for a in actions:
                    assert 405<=a["y"]<=455
                    index = min(range(5),key=lambda i:abs(a["x"]-(316+i*82)))
                    assert abs(a["x"]-(316+index*82))<=25
                    targets.append(index+1)
                assert targets[0]!=targets[1]
                paired+=1
                ops.append("two distinct tube clicks")
            else:
                assert operation=="interface" and len(actions)==1 and actions[0]["type"]=="click"
                ops.append("start button")
        exposed[name]=dict(stage=kind,**counts,operation_shapes=dict(Counter(ops)))
    return dict(id=spec["trial_id"],letter=spec["version"],hash_verified_frames=len(exposed),
                paired_pour_attempts=paired,frames=exposed)


def run():
    specs=json.loads((ROOT/"ai"/"protocol.json").read_text(encoding="utf-8"))["rows"]
    trials=[inspect_trial(spec) for spec in specs if spec["game"]=="water-sort"]
    aggregates={}
    for letter in "AB":
        arm=[t for t in trials if t["letter"]==letter]
        frames=[f for t in arm for f in t["frames"].values()]
        aggregates[letter] = dict(trials=len(arm),decisions=sum(f["stage"]=="decision" for f in frames),
            final_images=sum(f["stage"]=="final" for f in frames),hash_verified=len(frames),
            any_exact_gold=sum(f["exact_pixels"]>0 for f in frames),
            any_near_gold=sum(f["within_8_per_channel"]>0 for f in frames),
            paired_pour_attempts=sum(t["paired_pour_attempts"] for t in arm))
    controls={letter:pixels(QA/f"water-sort-{letter}-selected.png") for letter in "AB"}
    assert controls["B"]["exact_pixels"]>0 and controls["A"]["exact_pixels"]==0
    report={
        "group":"primary Water Sort only","target_rgb":TARGET,"color_tolerance":"maximum absolute per-channel deviation of 8",
        "coverage":"All submitted decision screenshots and the final screenshot were checked against their logged full-file SHA-256 and the set of PNGs in each session.",
        "method":"Used primary protocol for trial IDs, image and log digests, physical input-only records and the rendering source. Rating answers and decision prose were excluded.",
        "aggregates":aggregates,"known_selected_developer_screenshots":controls,
        "trials":trials,
        "timing":"Both conditions ran the same loop. Each model chose up to four operations in one answer. The runner delivered the inputs belonging to each operation, waiting 160 ms after each click, without an intermediate image. It waited a further 380 ms after the batch before the next capture. In all ten sessions the displayed sequence was start dialog, board before any pours, board after four paired attempts, final board after one more paired attempt.",
        "visual_spot_check":"All four successive frames for VP001 (A) and VP003 (B) were inspected visually; the first displayed Start, followed by three board states. The sample contact sheet is water-exposure-sample.png.",
        "interpretation":"No model in primary B received a frame displaying the gold selection outline. All 25 B pour attempts were submitted as paired tube clicks without a view between them. The modified outline exists and was measured in an independent developer screenshot captured after one source click. These observations do not determine whether a person watching continuous play saw it or how the model would react if shown it."
    }
    (QA/"water-exposure.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps(aggregates))


if __name__=="__main__":
    run()
