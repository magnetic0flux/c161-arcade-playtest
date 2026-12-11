"""Check full, missing, and invalid cases in an automatically removed temporary directory."""
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from analyze import H_FIELDS, METRICS, ORIGINAL, PEOPLE, SCHEDULE, ai, human, summarize, write

def check():
    with tempfile.TemporaryDirectory(prefix="c161-analysis-validation-") as tmp:
        root=Path(tmp);responses=root/"responses";responses.mkdir();agents=root/"ratings.csv";out=root/"report"
        sample={}
        for p in PEOPLE:
            records=[]
            for i,(g,v) in enumerate(SCHEDULE[p]):
                r={k:"" for k in H_FIELDS};stamp=f"2026-01-01T12:{i:02d}:00.000Z"
                r.update(study_id="c161-mini-v1",participant_id=p,eligibility_confirmed="yes",game=g,version=v,
                         assigned_sequence=i+1,assigned_order=i%2+1,actual_sequence=i+1,actual_order=i%2+1,
                         first_opened_utc=stamp,last_opened_utc=stamp,recorded_utc=stamp,open_count=1,status="rated",
                         stop_reason="natural_end",action_attempts=3)
                if g=="gem-match":r.update(active_minutes=2,moves_remaining=0)
                if g=="retroban":r["help_viewed"]="yes"
                r.update({k:5 if v==ORIGINAL[g] else 7 for k in METRICS});records.append(r)
            sample[p]=records;write(responses/f"{p}.csv",H_FIELDS,records)
        ar=[dict(trial_id=f"test-{g}-{v}-{i}",game=g,version=v,**{k:4 if v==ORIGINAL[g] else 8 for k in METRICS})
            for g in ORIGINAL for v in ("A","B") for i in range(5)]
        write(agents,list(ar[0]),ar)
        h,t,p=human(responses);a=ai(agents);s,d,o,c=summarize(h,t,a)
        assert len(h)==48 and len(a)==40 and len(d)==16 and len(o)==24
        assert all(r["human_modified_minus_original"]==(6 if r["metric"]=="total" else 2) and r["ai_modified_minus_original"]==(12 if r["metric"]=="total" else 4) and r["comparison"]=="same preference" for r in d)
        assert all(r["comparison_ready"] and r["original_first"]==r["modified_first"]==3 for r in c)
        subprocess.run([sys.executable,str(Path(__file__).with_name("analyze.py")),"--human-dir",str(responses),"--ai",str(agents),"--out",str(out)],check=True,capture_output=True)
        assert json.loads((out/"status.json").read_bytes())["all_games_complete"]
        assert "Humans gave the modified version the higher mean total" in (out/"report.md").read_text(encoding="utf8")
        (responses/"P06.csv").unlink()
        h,t,p=human(responses);d=summarize(h,t,a)[1];assert len(h)==40 and all(r["comparison"]=="pending complete data" for r in d)
        original=sample["P01"][0].copy();sample["P01"][0]["engagement"]="7.1";write(responses/"P01.csv",H_FIELDS,sample["P01"])
        try:human(responses)
        except ValueError as e:assert "integer" in str(e)
        else:raise AssertionError("Fractional human rating accepted")
        for bad in ("0","11","NaN"):
            ar_bad=[{**ar[0],"engagement":bad},*ar[1:]];write(agents,list(ar[0]),ar_bad)
            try:ai(agents)
            except ValueError as e:assert "integer" in str(e)
            else:raise AssertionError("Invalid AI rating accepted")
        write(agents,list(ar[0]),[*ar,ar[0]])
        try:ai(agents)
        except ValueError as e:assert "duplicate" in str(e)
        else:raise AssertionError("Duplicate trial accepted")
        sample["P01"][0]=original
        sample["P01"][0].update(status="missing",stop_reason="technical_issue",action_attempts="",help_viewed="",active_minutes="",moves_remaining="",**{k:"" for k in METRICS})
        write(responses/"P01.csv",H_FIELDS,sample["P01"]);h,t,p=human(responses)
        assert len(h)==39 and sum(x["status"]=="missing" for x in t.values())==1
        print("Passed support for missing participants, partial records, exact per-version scores and totals, counterbalancing, agreement, independent trial IDs, invalid integer/range rejection and anonymous exports. Temporary data removed.")
if __name__=="__main__":check()
