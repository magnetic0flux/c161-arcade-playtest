"""Summarize independently collected manipulation checks without pooling them with the primary trials."""
import csv
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
METRICS=("engagement","functionality","willingness_to_continue")

def read(path):
    with path.open(encoding="utf-8-sig",newline="") as fp:return list(csv.DictReader(fp))

def section():
    base=ROOT/"ai"
    if not (base/"exposure.csv").is_file():return ""
    measured=read(base/"exposure.csv")
    if len(measured)!=40:return ""
    gems=[r for r in measured if r["game"]=="gem-match"]
    natural=sum(str(r["moves_end"])=="0" for r in gems)
    details=("<section><h1>Which changes did the AI actually see?</h1>"
        f"<p>All {len(gems)} Gem Match sessions interacted with the move counter; {natural} ended with zero remaining. "
        "In the main 2048 sessions, the explanatory paragraph was below the initial viewport. The players did not scroll to it. "
        "In Water Sort, the controller could deliver a source and destination click together. The model received the next screenshot after the pair, when the selection highlight had disappeared.</p>"
        "<p>Two supplementary tests were specified after inspecting exposure in the main sessions. They used new, independently isolated players. "
        "Each test changed how the feature could be observed, equally for both versions. "
        "Only the 40 primary AI sessions contributed to the human–AI comparison.</p>")
    blocks=[]
    for slug,title,orig,mod,description in (
        ("2048","2048","B","A","The player was asked to view the in-game instructions before returning to the board and making eight moves or reaching a terminal state."),
        ("water","Water Sort","A","B","Only one tube could be clicked at a time. The player received another screenshot after selecting its source and before choosing the destination.")):
        directory=base/("supplement-"+slug)
        if not (directory/"ratings.csv").is_file():continue
        rows=read(directory/"ratings.csv")
        if len(rows)!=10:continue
        assert len({r["trial_id"] for r in rows})==10
        values={}
        for version in (orig,mod):
            sub=[r for r in rows if r["version"]==version]
            assert len(sub)==5
            values[version]=[sum(int(r[k]) for r in sub)/5 for k in METRICS]
        blocks.append(f"<h2>{title}</h2><p>{description}</p><table><tr><th>Version</th><th>n</th><th>Engagement /10</th><th>Functionality /10</th><th>Continue /10</th><th>Total /30</th></tr>")
        for label,vals,n in (("Original",values[orig],5),("Modified",values[mod],5),
                             ("Modified minus original",[b-a for a,b in zip(values[orig],values[mod])],"–")):
            blocks.append(f"<tr><td>{label}</td><td>{n}</td>"+"".join(f"<td>{v:.2f}</td>" for v in [*vals,sum(vals)])+"</tr>")
        blocks.append("</table>")
        if slug=="2048" and (directory/"paragraph-evidence.json").is_file():
            evidence=json.loads((directory/"paragraph-evidence.json").read_bytes())
            shown=sum(any(f["before_gameplay"] for f in trial["frames"]) for trial in evidence if trial["study"]=="diagnostic")
            blocks.append(f"<p>The instruction paragraph was verified on screen before play in {shown} of the 10 supplementary sessions.</p>")
        if slug=="water" and (directory/"tube-motion.json").is_file():
            evidence=json.loads((directory/"tube-motion.json").read_bytes())
            counts=[sum(e["version"]==v and e["gold_pixels"]>0 for e in evidence) for v in (orig,mod)]
            totals=[sum(e["version"]==v for e in evidence) for v in (orig,mod)]
            blocks.append(f"<p>The gold outline appeared in {counts[1]} of {totals[1]} modified source-selection frames and {counts[0]} of {totals[0]} original frames.</p>")
    return details+"".join(blocks)+("<p>These small diagnostic samples describe the model under prompted viewing or finer-grained interaction. "
        "Changes in presentation can themselves affect ratings. The diagnostics do not estimate unprompted human preferences. "
        "See <code>ai/exposure.csv</code> and the ratings, prompts, screenshots and inputs in <code>ai/supplement-2048/</code> and <code>ai/supplement-water/</code>.</p></section>")
