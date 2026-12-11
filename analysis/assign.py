"""Rebuild the six balanced anonymous schedules. Distribution site contains no version key."""
import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GAMES = ("water-sort", "gem-match", "2048", "retroban")
PEOPLE = tuple(f"P{i:02d}" for i in range(1, 7))
SEED = 20261209

def assignments():
    rng = random.Random(SEED)
    a_first = {g: set(rng.sample(PEOPLE, 3)) for g in GAMES}
    result = {}
    for person in PEOPLE:
        games = list(GAMES)
        rng.shuffle(games)
        result[person] = [[g, v] for g in games for v in ("AB" if person in a_first[g] else "BA")]
    return result

if __name__ == "__main__":
    schedules = assignments()
    target = ROOT/"site/study"
    (target/"schedules.js").write_text("window.studySchedules = " + json.dumps(schedules, indent=2) + ";\n", encoding="utf8")
    for person in PEOPLE:
        chinese=person=="P04"
        lang,title,action=("zh-CN","小游戏试玩","打开你的试玩页面") if chinese else ("en","Playtest","Open your playtest")
        (target/f"{person}.html").write_text(
            f'<!doctype html><html lang="{lang}"><meta charset="utf-8"><meta name="referrer" content="no-referrer">'
            f'<title>{title} {person}</title><meta http-equiv="refresh" content="0;url=../?p={person}">'
            f'<p><a href="../?p={person}">{action} · {person}</a></p></html>', encoding="utf8")
    with (ROOT/"human/assignments.csv").open("w", newline="", encoding="utf8") as out:
        w=csv.writer(out)
        w.writerow(["participant_id","assigned_sequence","game","version","assigned_order"])
        for p,slots in schedules.items():
            for i,(g,v) in enumerate(slots):
                w.writerow([p,i+1,g,v,1+i%2])
    templates=ROOT/"human/blank-templates"
    templates.mkdir(exist_ok=True)
    for p,slots in schedules.items():
        with (templates/(p+".csv")).open("w",newline="",encoding="utf8") as f:
            w=csv.writer(f);w.writerow(["participant_id","game","version","assigned_sequence","assigned_order","actual_order","engagement","functionality","willingness_to_continue"])
            for i,(g,v) in enumerate(slots):
                w.writerow([p,g,v,i+1,i%2+1,"","","",""])
