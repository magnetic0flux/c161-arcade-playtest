"""Validate local human/AI playtest records and produce an evidence-driven English report."""
import argparse
import csv
import html
import json
import re
import statistics
from collections import Counter
from datetime import datetime
from pathlib import Path
from assign import assignments, PEOPLE

ROOT=Path(__file__).resolve().parents[1]
ORIGINAL={"water-sort":"A","gem-match":"B","2048":"B","retroban":"A"}
LABEL={"water-sort":"Water Sort","gem-match":"Gem Match","2048":"2048","retroban":"Retroban / Sokoban"}
METRICS=("engagement","functionality","willingness_to_continue")
ALL=(*METRICS,"total")
NAMES=dict(engagement="Engagement",functionality="Functionality",willingness_to_continue="Willingness to continue",total="Total /30")
SCHEDULE=assignments()
REASONS={"technical_issue","accessibility","stopped_early"}
STUDY="c161-mini-v1"
H_FIELDS=("study_id","participant_id","eligibility_confirmed","game","version","assigned_sequence","assigned_order","actual_sequence","actual_order","status","first_opened_utc","last_opened_utc","open_count","recorded_utc","stop_reason","action_attempts","active_minutes","moves_remaining","help_viewed",*METRICS)
def require(condition,message):
    if not condition:raise ValueError(message)
def integer(x,low,high,where):
    require(isinstance(x,str) and bool(re.fullmatch(r"(?:0|[1-9][0-9]*)",x)) and low<=int(x)<=high,where+" must be an integer "+str(low)+"–"+str(high))
    return int(x)
def when(s,where):
    try: ts=datetime.fromisoformat(s.replace("Z","+00:00"))
    except (ValueError,TypeError):raise ValueError(where+" must contain a valid timestamp") from None
    require(ts.tzinfo is not None,where+" must specify timezone")
    return ts
def csvrows(path,required,optional=()):
    with path.open(encoding="utf-8-sig",newline="") as f:
        rows=csv.DictReader(f);h=rows.fieldnames or []
        require(len(h)==len(set(h)) and set(required)<=set(h),path.name+" has missing or duplicate required columns")
        return [{k:(v or "").strip() for k,v in row.items() if k in required or k in optional} for row in rows]
def write(path,fields,rows):
    with path.open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def mean(xs):return statistics.mean(xs) if xs else None
def disp(x):return "—" if x is None else f"{x:.2f}"
def version(game,raw):
    if raw.upper() in ("A","B"):return "original" if raw.upper()==ORIGINAL[game] else "modified"
    require(raw.lower() in ("original","modified"),"Unrecognized version label")
    return raw.lower()
def scored(row,where):
    out={k:integer(row[k],1,10,where+" "+k) for k in METRICS}
    return {**out,"total":sum(out.values())}
def check_exposure(row,where):
    g=row["game"];count=integer(row["action_attempts"],1,9999,where+" action_attempts");reason=row["stop_reason"]
    if g=="gem-match":
        try:t=float(row["active_minutes"])
        except ValueError:raise ValueError(where+" invalid Gem Match active minutes") from None
        require(0<t<=60 and (reason=="natural_end" or reason=="active_time_cap" and t>=12),where+" insufficient Gem Match exposure")
        if row["moves_remaining"]:integer(row["moves_remaining"],0,9999,where+" moves remaining")
    else:
        require(reason=="natural_end" or reason=="target_reached" and count>=(5 if g=="water-sort" else 8),where+" insufficient exposure")
        require(not row["active_minutes"] and not row["moves_remaining"],where+" unexpected Gem-only fields")
    allowed={"yes","no","attempted_unavailable"} if g=="retroban" else {"","yes","no","unsure"} if g=="2048" else {""}
    require(row["help_viewed"] in allowed,where+" invalid help response")
def human(path):
    require(path.is_dir(),"Human collection directory missing: "+str(path))
    scores={};tracking={};seen=set()
    for file in sorted(path.glob("*.csv")):
        rows=csvrows(file,H_FIELDS)
        require(len(rows)==8,file.name+" must contain all eight rows, including pending or missing ones")
        p=rows[0]["participant_id"]
        require(p in PEOPLE and p not in seen and all(r["participant_id"]==p for r in rows),file.name+" has an unknown, mixed, or duplicate code")
        seen.add(p)
        seqs=set();actuals={};elig={r["eligibility_confirmed"] for r in rows}
        require(len(elig)==1 and elig<={"yes","no"},p+" inconsistent eligibility")
        for r in rows:
            i=integer(r["assigned_sequence"],1,8,p+" assigned sequence")
            g,v=SCHEDULE[p][i-1];k=(p,g,v);w=p+" "+g+" "+v
            require(i not in seqs and r["study_id"]==STUDY and r["game"]==g and r["version"]==v and r["assigned_order"]==str((i-1)%2+1),w+" assignment mismatch")
            seqs.add(i);status=r["status"];opens=integer(r["open_count"],0,9999,w+" open_count")
            require(status in ("pending","started","rated","missing"),w+" invalid status")
            require(elig=={"yes"} or status=="pending",w+" received without eligibility confirmation")
            if opens:
                actual=integer(r["actual_sequence"],1,8,w+" actual sequence")
                require(actual not in actuals and status!="pending",w+" duplicate or inconsistent launch")
                a=when(r["first_opened_utc"],w);b=when(r["last_opened_utc"],w);require(a<=b,w+" inconsistent launch timestamps")
                actuals[actual]=(g,v,integer(r["actual_order"],1,2,w+" actual order"),a)
            else:
                require(not any(r[n] for n in ("actual_order","actual_sequence","first_opened_utc","last_opened_utc")) and status in ("pending","missing"),w+" inconsistent unopened arm")
            if status in ("rated","missing"):
                c=when(r["recorded_utc"],w)
                if opens:require(c>=b,w+" rating predates game opening")
            else:require(not r["recorded_utc"] and not r["stop_reason"],w+" unfinished row has terminal fields")
            if status=="rated":
                check_exposure(r,w);scores[k]=scored(r,w)
            else:
                require(not any(r[n] for n in (*METRICS,"action_attempts","active_minutes","moves_remaining")),w+" unscored row contains ratings or exposure")
            if status=="missing":require(r["stop_reason"] in REASONS,w+" missing reason required")
            tracking[k]=r
        require(sorted(actuals)==list(range(1,len(actuals)+1)),p+" noncontiguous actual order")
        counts=Counter();last=None
        for g,v,o,stamp in [actuals[n] for n in sorted(actuals)]:
            counts[g]+=1;require(o==counts[g] and (last is None or stamp>=last),p+" inconsistent launch order");last=stamp
    return scores,tracking,seen
def ai(path):
    if not path.exists():return []
    rows=csvrows(path,("trial_id","game","version",*METRICS),("trial_number",))
    data=[];seen=set();slots=set()
    for r in rows:
        g=r["game"];tid=r["trial_id"]
        require(g in ORIGINAL and tid and tid not in seen,"Unknown game, empty or duplicate AI trial ID: "+tid)
        arm=version(g,r["version"])
        number=integer(r["trial_number"],1,9999,tid+" trial number") if r.get("trial_number") else None
        if number is not None:
            slot=(g,arm,number)
            require(slot not in slots,tid+" duplicate trial number")
            slots.add(slot)
        seen.add(tid)
        data.append(dict(trial_id=tid,game=g,version=arm,trial_label=f"Trial {number}" if number else "",**scored(r,tid)))
    return data

def retests(path):
    assignments={"P05":[("2048","A")],"P06":[("retroban","A"),("retroban","B")]}
    report_file=path/"participant-reported-ratings.json"
    reported=json.loads(report_file.read_bytes()) if report_file.is_file() else {}
    rows=[]
    for participant,slots in assignments.items():
        file=path/f"C161-{participant}-retest-ratings.csv"
        if not file.is_file():continue
        entries=csvrows(file,H_FIELDS)
        require(len(entries)==len(slots),f"{participant} retest row count mismatch")
        opened=0
        for index,(r,(game,arm)) in enumerate(zip(entries,slots),1):
            tag=f"{participant} {game} {arm} retest"
            require((r["study_id"],r["participant_id"],r["eligibility_confirmed"],r["game"],r["version"],r["assigned_sequence"],r["assigned_order"])
                ==("c161-mini-v1-retest",participant,"yes",game,arm,str(index),str(index)),tag+" assignment mismatch")
            status=r["status"]
            require(status in ("pending","started","rated","missing"),tag+" unexpected status")
            launches=integer(r["open_count"],0,9999,tag+" opening count")
            actual=""
            if launches:
                opened+=1
                actual=str(opened)
            require((r["actual_sequence"],r["actual_order"])==(actual,actual),tag+" actual order mismatch")
            rating_source=""
            external=reported.pop(f"{participant}/{game}/{arm}",None)
            if status=="rated":
                require(bool(launches) and when(r["recorded_utc"],tag)>=when(r["last_opened_utc"],tag),tag+" invalid rating time")
                check_exposure(r,tag)
                require(game!="retroban" or r["help_viewed"]=="yes",tag+" missing confirmation of Help")
                rating=scored(r,tag)
                rating_source="browser_export"
            else:
                require(not any(r[k] for k in METRICS),tag+" incomplete play contains submitted ratings")
                rating=dict.fromkeys(ALL,"")
            if external is not None:
                confirmed=scored({key:str(external[key]) for key in METRICS},tag+" participant report")
                require(status in ("started","rated"),tag+" participant report lacks a launched play")
                require(not rating_source or rating==confirmed,tag+" browser ratings differ from the participant report")
                if not rating_source:
                    rating,rating_source=confirmed,"participant_report_via_organizer"
            rows.append(dict(participant_id=participant,game=game,version=version(game,arm),blind_label=arm,
                actual_order=actual,status=status,help_viewed=r["help_viewed"],stop_reason=r["stop_reason"],
                action_attempts=r["action_attempts"],rating_source=rating_source,**rating))
    require(not reported,"A participant-reported retest has no corresponding browser record")
    return rows
def summarize(h,t,agents):
    sums=[];diffs=[];order=[];availability=[]
    for g,orig in ORIGINAL.items():
        mod="B" if orig=="A" else "A"
        pairs=[p for p in PEOPLE if (p,g,orig) in h and (p,g,mod) in h]
        actual_first={p:v for p in PEOPLE for v in (orig,mod) if t.get((p,g,v),{}).get("actual_order")=="1"}
        nfirst=sum(v==orig for v in actual_first.values())
        ord_good=len(actual_first)==6 and nfirst==3
        adherence=True
        for p in PEOPLE:
            first=next(v for game,v in SCHEDULE[p] if game==g)
            if p in actual_first and actual_first[p]!=first:adherence=False
            order.append(dict(participant_id=p,game=g,assigned_first=first,actual_first=actual_first.get(p,""),
                actual_sequence_A=t.get((p,g,"A"),{}).get("actual_sequence",""),actual_sequence_B=t.get((p,g,"B"),{}).get("actual_sequence",""),
                status_A=t.get((p,g,"A"),{}).get("status","not received"),status_B=t.get((p,g,"B"),{}).get("status","not received")))
        humans={v:[s for (p,game,letter),s in h.items() if game==g and letter==v] for v in (orig,mod)}
        robots={v:[r for r in agents if r["game"]==g and r["version"]==version(g,v)] for v in (orig,mod)}
        enough=len(pairs)==6 and ord_good and adherence and all(len(robots[v])>=5 for v in (orig,mod))
        for v in (orig,mod):
            for cohort,recs in (("human",humans[v]),("AI",robots[v])):
                sums.append(dict(game=g,cohort=cohort,version=version(g,v),label=v,n=len(recs),
                                 **{m:mean([r[m] for r in recs]) for m in ALL}))
        availability.append(dict(game=g,humans_original=len(humans[orig]),humans_modified=len(humans[mod]),human_pairs=len(pairs),
            original_first=nfirst,modified_first=len(actual_first)-nfirst,order_adherent=adherence if actual_first else None,ai_original=len(robots[orig]),ai_modified=len(robots[mod]),comparison_ready=enough))
        for m in ALL:
            human_diff=mean([h[p,g,mod][m]-h[p,g,orig][m] for p in pairs])
            ai_diff=mean([r[m] for r in robots[mod]])-mean([r[m] for r in robots[orig]]) if all(robots.values()) else None
            sign=lambda x:0 if abs(x)<1e-10 else (1 if x>0 else -1)
            relation=""
            if enough:
                relation="both tied" if sign(human_diff)==sign(ai_diff)==0 else ("same preference" if sign(human_diff)==sign(ai_diff) else ("one group tied" if 0 in (sign(human_diff),sign(ai_diff)) else "opposite preferences"))
            diffs.append(dict(game=g,metric=m,human_pairs=len(pairs),human_modified_minus_original=human_diff,
                              ai_modified_minus_original=ai_diff,human_minus_AI_delta=(human_diff-ai_diff if human_diff is not None and ai_diff is not None else None),
                              comparison=relation or "pending complete data"))
    return sums,diffs,order,availability

def plain_table(cols,rows):
    def esc(s):return str(s).replace("|","\\|")
    return "\n".join(["| "+" | ".join(map(esc,cols))+" |","| "+" | ".join("---" for _ in cols)+" |"]+
                     ["| "+" | ".join(map(esc,row))+" |" for row in rows])
def html_table(cols,rows):
    numeric = [bool(rows) and all(re.fullmatch(r"[+−–0-9. /-]+",str(row[i])) for row in rows)
               for i in range(len(cols))]
    def cell(tag, text, index):
        alignment = ' class="numeric"' if numeric[index] else ''
        scope = ' scope="col"' if tag == "th" else ''
        return f"<{tag}{alignment}{scope}>{html.escape(str(text))}</{tag}>"
    heading = "<tr>" + "".join(cell("th", name, i) for i, name in enumerate(cols)) + "</tr>"
    result = []
    for index, row in enumerate(rows):
        group = cols[:2] == ["Game", "Raters"] and index % 4 == 0
        css = ' class="game-start"' if group else ''
        result.append(f"<tr{css}>" + "".join(cell("td", value, i) for i, value in enumerate(row)) + "</tr>")
    return "<table><thead>" + heading + "</thead><tbody>" + "".join(result) + "</tbody></table>"
def section_result(g,sums,diffs,complete):
    items=[q for q in diffs if q["game"]==g];w=next(x for x in items if x["metric"]=="total")
    def direction(v):return ("modified" if v>1e-9 else "original" if v< -1e-9 else "tied")
    if not complete:
        available={r["version"]:r for r in sums if r["game"]==g and r["cohort"]=="AI"}
        if min(r["n"] for r in available.values())<5:return "Awaiting complete human pairs or the five main AI trials per version."
        value=w["ai_modified_minus_original"];delta=f"{value:+.2f}"
        changes=[f'{NAMES[q["metric"]].lower()} {q["ai_modified_minus_original"]:+.2f}' for q in items[:3] if abs(q["ai_modified_minus_original"])>1e-9]
        feature="Dimension changes out of 10 were "+", ".join(changes)+". " if changes else "All three dimension means were equal across versions. "
        return f"The change in AI mean total was {delta}/30. "+feature+"Human–AI agreement is pending."
    def describe(label,delta):
        if direction(delta)=="tied":return label+" gave both versions equal totals on average"
        return f'{label} gave the {direction(delta)} version the higher mean total'
    shared=[NAMES[x["metric"]].lower() for x in items[:3] if x["comparison"]=="same preference"]
    opposing=[NAMES[x["metric"]].lower() for x in items[:3] if x["comparison"]=="opposite preferences"]
    notes=[]
    if shared:notes.append("Both groups agreed on "+" and ".join(shared)+".")
    if opposing:notes.append("They disagreed on "+" and ".join(opposing)+".")
    if all(x["comparison"]=="one group tied" for x in items[:3]):
        key=max(items[:3],key=lambda x:abs(x["human_modified_minus_original"]-x["ai_modified_minus_original"]))
        notes.append("The largest gap was in "+NAMES[key["metric"]].lower()+".")
    return describe("Humans",w["human_modified_minus_original"])+". "+describe("AI sessions",w["ai_modified_minus_original"])+". "+" ".join(notes)
def panel_scores(h,t,repeated):
    # Only the designated make-up can supply a missing initial score.
    panel=dict(h)
    for r in repeated:
        k=r["participant_id"],r["game"],r["blind_label"]
        if k==("P05","2048","A") and k not in h and r["rating_source"] and r["actual_order"]:
            initial=t.get(k,{})
            if initial.get("status")=="missing" and initial.get("stop_reason")=="stopped_early" and initial.get("actual_order")=="2":
                panel[k]={m:r[m] for m in ALL}
    return panel

def build_report(output,sums,diffs,coverage,h,t,agents,people,repeated=(),context=None):
    nfull=sum(all((p,g,v) in h for g in ORIGINAL for v in "AB") for p in PEOPLE)
    available=panel_scores(h,t,repeated)
    makeup=len(available)>len(h)
    complete=all(x["comparison_ready"] for x in coverage)
    status=("All four games have six complete human pairs, balanced actual starting versions and at least five independent-session AI rating records per version."
            if complete else f"Collection in progress. {len(people)}/6 participant files received, {nfull}/6 people with all eight scored plays, {len(h)}/48 human ratings and {len(agents)} AI trial ratings available. Final comparisons are reported only for games meeting all sampling and order requirements.")
    if makeup:
        status+=f" Of {len(available)} human rating sets, {len(h)} came from initial sessions. P05 supplied one later rating for modified 2048 after stopping early. Page 4 compares results with and without it."
    pages=[[],[],[]]
    def add(i,kind,*v):pages[i].append((kind,v))
    add(0,"h1","AI Agents as Playtesters")
    add(0,"lead",status)
    if complete:
        totals=[r for r in diffs if r["metric"]=="total"]
        same=sum(r["comparison"]=="same preference" for r in totals)
        opp=sum(r["comparison"]=="opposite preferences" for r in totals)
        add(0,"h2","Main finding")
        add(0,"finding",f"Human and AI mean totals favored opposite versions in {opp} of four games. At least one group tied in {4-same-opp} games. The groups shared a preference in {same} games. The largest absolute change in the AI mean was {max(abs(r['ai_modified_minus_original']) for r in totals):.2f} points out of 30. These small differences make direction alone a fragile measure of agreement.")
    add(0,"h2","Four design changes")
    add(0,"table",["Game","Modified element","Shared features"],[
      ["Water Sort","Added a prominent outline around the selected tube.","Tube layout, legal pours, completion effect and rules."],
      ["Gem Match","Changed the move allowance from 20 to 30.","Matching, score, controls and end-of-round rules."],
      ["2048","Expanded the existing instructions with a 2 + 2 → 4 example and the goal.","Tile movement, spawning, scoring and controls."],
      ["Retroban","Rewrote two Help paragraphs to explain pushing, position and blocked boxes.","Levels, movement, undo and win conditions."]])
    add(0,"h2","Procedure and exposure")
    add(0,"p","Eligibility required volunteers other than the submitting student who had played neither version of any of the four games. Each has an anonymous code. For each game, three codes were randomly assigned original first and three modified first. Game order was separately shuffled for each person. Volunteers rate both versions in the assigned order, with fresh game tabs and an opportunity to stop or mark a play missing.")
    add(0,"p","Both groups attempt five pours in Water Sort, eight slides in 2048 or eight movements in Retroban, unless the level or game ends first. In Gem Match they try to finish one round, stopping at 12 active minutes if it runs longer. Both groups are asked to open Retroban Help before moving. The 2048 instructions remain available with no prompt before play.")
    add(0,"p","One participant code, P04, was offered Chinese game interfaces and rating questions for both versions. The other five codes and the AI trials use English. Wording across languages may affect comparisons, especially when the modification changes instructions.")
    add(0,"p","A fresh gpt-6.2-sol conversation in OpenAI Codex and a separate Chrome session were used for each AI trial. The play prompt asked for mouse or keyboard actions based on screenshots. The final prompt asked for three ratings and one observed feature, using only that session. Separate sessions developed the variants and rated them. The AI players received no version labels or other players’ results. See ai/protocol.json and the trial logs for the exact prompts.")
    add(0,"p","After each version, both groups rate engagement, functionality and willingness to continue with integers from 1 to 10. Higher is more favorable. Their sum ranges from 3 to 30. A missing rating never becomes zero. Actual human order comes from the first launch of each version, and play length is self-reported.")
    add(1,"h1","Version means and coverage")
    add(1,"p","O denotes original and M modified. Each row averages n human ratings or independent AI sessions. Continue measures willingness to continue.")
    tab=[[LABEL[r["game"]],r["cohort"],r["version"],r["n"],*(disp(r[m]) for m in ALL)] for r in sums]
    add(1,"table",["Game","Raters","Version","n","Engagement /10","Function /10","Continue /10","Total /30"],tab)
    add(1,"h2","Paired human coverage and actual order")
    add(1,"table",["Game","Complete human pairs /6","O first","M first","AI O / M","Comparable"],[
      [LABEL[c["game"]],c["human_pairs"],c["original_first"],c["modified_first"],f'{c["ai_original"]} / {c["ai_modified"]}',"Yes" if c["comparison_ready"] else "Pending"] for c in coverage])
    add(1,"p","The order counts reflect first launches. Human changes use paired scores. Exposure checks below refer to initial sessions only.")
    if t:
        early_stops=sum(r["status"]=="missing" and r["stop_reason"]=="stopped_early" for r in t.values())
        if makeup:
            add(1,"p","Modified 2048 includes P05’s make-up rating. The initial session remains unscored in the original-order log.")
        elif early_stops:
            add(1,"p",f"{early_stops} human play(s) stopped early voluntarily and are marked unscored. Version means use the available scores.")
        rated=[r for r in t.values() if r["status"]=="rated"]
        retro=[r for r in rated if r["game"]=="retroban"];gem=[r for r in rated if r["game"]=="gem-match"]
        tiles=[r for r in rated if r["game"]=="2048"]
        remaining_at_end=sum(r["stop_reason"]=="natural_end" and bool(r["moves_remaining"]) and int(r["moves_remaining"])>0 for r in gem)
        low_swap_counts=sum(bool(r["moves_remaining"]) and int(r["action_attempts"])<(30 if r["version"]=="A" else 20)-int(r["moves_remaining"]) for r in gem)
        long_active_times=sum(
            float(r["active_minutes"])>(when(r["recorded_utc"],"record time")-when(r["first_opened_utc"],"launch time")).total_seconds()/60+2
            for r in gem if r["first_opened_utc"]
        )
        one_slide_ends=sum(r["stop_reason"]=="natural_end" and int(r["action_attempts"])==1 for r in tiles)
        notes=[]
        if remaining_at_end:
            notes.append(f'{remaining_at_end} Gem Match entries reported a round ending with moves remaining. The game displays its end message when the counter reaches zero.')
        if low_swap_counts:
            notes.append(f'{low_swap_counts} Gem Match entries reported fewer attempts than the number of successful swaps implied by the move counter. The exact attempt counts are uncertain.')
        if long_active_times:
            notes.append(f'{long_active_times} Gem Match entries reported active play exceeding the recorded launch-to-rating interval by more than two minutes. A reopened game can omit earlier play from this interval.')
        if one_slide_ends:
            notes.append(f'{one_slide_ends} 2048 record(s) reported a natural end after a single directional attempt, which a fresh starting board cannot reach in one move.')
        if notes:
            add(1,"p"," ".join(notes)+" The tables retain the submitted scores.")
        add(1,"p",f'In initial play, {sum(r["help_viewed"]=="yes" for r in retro)}/{len(retro)} scored Retroban plays reported viewing Help first. {sum(float(r["active_minutes"])>12 for r in gem)}/{len(gem)} scored Gem Match plays reported exceeding 12 active minutes. For 2048, {sum(r["help_viewed"]=="yes" for r in tiles)}/{len(tiles)} scored plays reported viewing instructions.')
    add(2,"h1","Where do human and AI preferences agree?")
    add(2,"p","Each cell gives human / AI change (modified minus original). Human change is the mean of paired differences. AI change is the difference between independent version means. A positive value favors the modified version. A negative value favors the original.")
    add(2,"table",["Game",*[NAMES[k] for k in ALL]],[
      [LABEL[g],*(disp(x["human_modified_minus_original"])+" / "+disp(x["ai_modified_minus_original"]) for x in diffs if x["game"]==g)] for g in ORIGINAL])
    for c in coverage:
        add(2,"p",LABEL[c["game"]]+". "+section_result(c["game"],sums,diffs,c["comparison_ready"]))
    if complete:
        add(2,"h2","Do individual players agree?")
        contrasts=[]
        for g,o in ORIGINAL.items():
            m="B" if o=="A" else "A"
            delta={p:available[p,g,m]["total"]-available[p,g,o]["total"] for p in PEOPLE}
            contrasts.append([LABEL[g],sum(x>0 for x in delta.values()),sum(x==0 for x in delta.values()),sum(x<0 for x in delta.values()),
                *(disp(mean([x for p,x in delta.items() if t[p,g,v]["actual_order"]=="1"])) for v in (o,m))])
        add(2,"table",["Game","M higher","Tie","O higher","Change if O first","Change if M first"],contrasts)
        add(2,"p","The last two columns average the change in total score for three people each. Differences between these small groups can reflect who was assigned to each order as well as practice or fatigue.")
    add(2,"h2","Interpretation and limits")
    add(2,"p","An unchanged total can conceal opposing shifts in engagement and functionality. With six pairs, a one-point shift by one participant changes a game’s mean difference by 0.17 points.")
    a2048=sum(a["game"]=="2048" for a in agents)
    visibility=("In 2048 the instructions sit below the initial viewport. None of the ten main AI runs scrolled down. Their scores cannot identify the effect of reading the revised text." if a2048==10 else "The 2048 instructions sit below the initial viewport. A play without documented reading provides little evidence about the revised text.")
    add(2,"p","Six volunteers are a convenience sample. Five fresh runs of one model per version sample its behavior under one prompt and interface. Balanced order can reduce learning and fatigue effects. "+visibility+" Random boards, screenshot visibility, model latency and the Gem Match time cap can also change the experience or prevent reaching the extra moves.")
    add(2,"p","Run python analysis/analyze.py on the repository data in human/responses, human/retests and ai/ratings.csv. See report/playing-order.csv for first launches.")
    if repeated:
        pages.append([])
        add(3,"h1","Human follow-up play")
        add(3,"p","Follow-up scores come from the same participants playing the games again. Prior familiarity and the order of the repeat visits can affect the ratings. P06 already had two initial ratings. Both repeat scores below are supplementary and carry no weight in the six-person averages.")
        add(3,"table",["Participant and game","Version","Engagement /10","Functionality /10","Continue /10","Total /30"],[
            [r["participant_id"]+" · "+LABEL[r["game"]],r["version"].capitalize(),*(r[m] if r[m]!="" else "—" for m in ALL)] for r in repeated])
        for r in repeated:
            note=(context or {}).get(f'{r["participant_id"]}/{r["game"]}/{r["blind_label"]}')
            if note:add(3,"p",note)
            if r["rating_source"]=="participant_report_via_organizer":
                add(3,"p",f'{r["participant_id"]} gave these three ratings directly to the organizer after the follow-up. The browser export still shows the play as started and its rating fields are blank.')
            elif r["status"]=="started" and not r["rating_source"]:
                add(3,"p",f'{r["participant_id"]} had yet to save any of the three follow-up ratings for {LABEL[r["game"]]}. All three cells remain blank.')
        if makeup:
            add(3,"h2","How much does the make-up rating matter?")
            initial=summarize(h,t,agents)[1]
            def changes(rows,g):
                return [disp(x["human_modified_minus_original"]) for x in rows if x["game"]==g]
            add(3,"table",["2048 paired change","Pairs","Engagement","Functionality","Continue","Total"],[
                [label,next(x["human_pairs"] for x in rows if x["game"]=="2048"),*changes(rows,"2048")]
                for label,rows in [("Initial sessions only",initial),("Including make-up",diffs)]])
        if complete and all(available["P02",g,v]["total"]==30 for g in ORIGINAL for v in "AB"):
            add(3,"h2","Sensitivity to individual responses")
            add(3,"p","P02 gave every item 10/10. Both Gem Match entries reported 20 active minutes, although the recorded intervals were 102 and 24 seconds. The actual duration is uncertain. The table shows how human total changes depend on P02 and P05, one omission at a time.")
            add(3,"table",["Participants",*LABEL.values()],[[label,*(disp(x["human_modified_minus_original"]) for x in summarize({k:v for k,v in available.items() if k[0]!=omit},t,agents)[1] if x["metric"]=="total")] for label,omit in [("All six",None),("Without P02","P02"),("Without P05","P05")]])
            if available["P05","water-sort","B"]["total"]-available["P05","water-sort","A"]["total"]==14 and available["P05","retroban","B"]["total"]-available["P05","retroban","A"]["total"]==-17:
                add(3,"p","P02 contributes zero paired change. P05’s Water Sort change of +14 reverses the group preference, and the same person’s −17 accounts for most of the decline in Retroban. These checks describe sensitivity, with all six retained in the main tables.")
    markdown=[];sections=[]
    for page in pages:
        blocks=[]
        for kind,values in page:
            if kind=="table":
                cols,rs=values;markdown.append(plain_table(cols,rs));blocks.append(html_table(cols,rs))
            else:
                s=values[0];markdown.append(("# " if kind=="h1" else "## " if kind=="h2" else "")+s)
                if kind in ("lead","finding"):
                    blocks.append(f'<p class="{kind}">{html.escape(s)}</p>')
                else:
                    blocks.append("<"+kind+">"+html.escape(s)+"</"+kind+">")
        sections.append('<section>'+''.join(blocks)+'</section>')
    (output/"report.md").write_text("\n\n".join(markdown)+"\n",encoding="utf8")
    css="""@page {
      size: Letter;
      margin: 0.55in 0.64in 0.61in;
      @bottom-left {
        content: "UCLA STATS C161  /  AI Agents as Playtesters";
        color: #4b6070; font: 8pt "Segoe UI", Arial, sans-serif;
      }
      @bottom-right {
        content: counter(page) " / " counter(pages);
        color: #4b6070; font: 8pt "Segoe UI", Arial, sans-serif;
      }
    }
    * {box-sizing: border-box}
    body {
      margin: 0 auto; max-width: 7.22in; color: #233547;
      font: 10pt/1.42 "Segoe UI", Arial, sans-serif;
      font-variant-numeric: tabular-nums;
      print-color-adjust: exact;
    }
    section {break-after: page; border-top: 3.5pt solid #075d64; padding-top: 0.12in}
    section:last-child {break-after: auto}
    h1, h2 {break-after: avoid; color: #154850}
    h1 {
      font-size: 24pt; font-weight: 680; line-height: 1.12;
      letter-spacing: -0.035em; margin: 0 0 0.11in;
    }
    section:first-child h1 {font-size: 32pt; color: #143747}
    h2 {
      font-size: 12.7pt; font-weight: 680; line-height: 1.2;
      margin: 0.16in 0 0.04in;
    }
    p {margin: 0.075in 0; orphans: 2; widows: 2}
    .lead {font-size: 10.3pt; color: #394d5b}
    .finding {
      margin: 0.05in 0 0.11in; padding: 0.075in 0.11in;
      background: #eef5f4; border-left: 3pt solid #198279;
    }
    table {
      width: 100%; border-collapse: collapse; margin: 0.09in 0 0.115in;
      font-size: 9pt; line-height: 1.27;
      border-top: 1pt solid #609294; border-bottom: 1pt solid #609294;
    }
    th, td {padding: 0.036in 0.059in; text-align: left; vertical-align: top}
    th {color: #163d46; background: #e1efee; font-weight: 700}
    td {border-bottom: 0.45pt solid #d8e2e6}
    td:first-child {font-weight: 600}
    tr:nth-child(even) td {background: #f4f7f8}
    tr.game-start:not(:first-child) td {border-top: 0.8pt solid #a0b7bd}
    tr {break-inside: avoid}
    th.numeric, td.numeric {text-align: right; white-space: nowrap}
    section:nth-child(3) {font-size: 9.8pt; line-height: 1.37}
    code {font-size: 0.9em; overflow-wrap: anywhere}
    @media screen {
      body {padding: 24px}
      section {margin-bottom: 2em}
    }
    """
    (output/"report.html").write_text('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AI agents as playtesters</title><style>'+css+'</style><body>'+''.join(sections)+'</body></html>',encoding="utf8")
    return dict(human_participants_received=len(people),human_participants_complete=nfull,human_ratings=len(h),
                human_retest_scored=sum(bool(r["rating_source"]) for r in repeated),
                human_retest_started_unscored=sum(r["status"]=="started" and not r["rating_source"] for r in repeated),
                human_assigned_slots_with_scores=len(available),human_makeups_used=len(available)-len(h),
                first_play_complete=len(h)==48,participants_with_all_scores=sum(all((p,g,v) in available for g in ORIGINAL for v in "AB") for p in PEOPLE),
                ai_ratings=len(agents),all_games_complete=complete,coverage=coverage)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--human-dir",type=Path,default=ROOT/"human/responses")
    p.add_argument("--ai",type=Path,default=ROOT/"ai/ratings.csv")
    p.add_argument("--out",type=Path,default=ROOT/"report")
    args=p.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    h,t,people=human(args.human_dir);agents=ai(args.ai)
    retest_dir=args.human_dir.parent/"retests"
    repeated=retests(retest_dir)
    notes_path=retest_dir/"observations.json"
    retest_context=json.loads(notes_path.read_bytes()) if notes_path.is_file() else {}
    first_sums,first_diffs,orders,first_cov=summarize(h,t,agents)
    panel=panel_scores(h,t,repeated)
    sums,diffs,_,cov=summarize(panel,t,agents)
    individual=[]
    for p in PEOPLE:
        for i,(g,v) in enumerate(SCHEDULE[p]):
            key=(p,g,v);r=t.get(key,{})
            individual.append(dict(participant_id=p,game=g,version=version(g,v),blind_label=v,
                assigned_sequence=i+1,assigned_order=1+i%2,actual_sequence=r.get("actual_sequence",""),
                actual_order=r.get("actual_order",""),status=r.get("status","not received"),stop_reason=r.get("stop_reason",""),
                action_attempts=r.get("action_attempts",""),active_minutes=r.get("active_minutes",""),moves_remaining=r.get("moves_remaining",""),
                help_viewed=r.get("help_viewed",""),**{m:h.get(key,{}).get(m) for m in ALL}))
    write(args.out/"anonymous-human-records.csv",list(individual[0]),individual)
    first_by_player_and_game={(r["participant_id"],r["game"]):r["actual_first"] for r in orders}
    panel_rows=[]
    for row in individual:
        key=row["participant_id"],row["game"],row["blind_label"]
        source="initial" if key in h else next((r["rating_source"] for r in repeated if key in panel and key==(r["participant_id"],r["game"],r["blind_label"])),"")
        first_arm=first_by_player_and_game[key[:2]]
        first_version=version(key[1],first_arm) if first_arm else ""
        panel_rows.append({
            **{k:row[k] for k in ("participant_id","game","version","blind_label","assigned_sequence","actual_sequence","actual_order")},
            "version_played_first":first_version,
            "rating_source":source,
            **{m:panel.get(key,{}).get(m) for m in ALL},
        })
    write(args.out/"human-panel.csv",list(panel_rows[0]),panel_rows)
    write(args.out/"ai-trial-records.csv",["trial_id","game","version","trial_label",*ALL],agents)
    if repeated:write(args.out/"anonymous-human-retests.csv",list(repeated[0]),repeated)
    for name,rows in (("version-means",sums),("paired-differences",diffs),("playing-order",orders),("coverage",cov),("first-play-version-means",first_sums),("first-play-paired-differences",first_diffs),("first-play-coverage",first_cov)):
        write(args.out/(name+".csv"),list(rows[0]),rows)
    stats=build_report(args.out,sums,diffs,cov,h,t,agents,people,repeated,retest_context)
    (args.out/"status.json").write_text(json.dumps(stats,indent=2)+"\n",encoding="utf8")
    print(("Complete" if stats["all_games_complete"] else "Partial")+f": {len(panel)}/48 human ratings ({len(h)} initial) and {len(agents)} AI ratings. Outputs in {args.out}")
if __name__=="__main__":main()
