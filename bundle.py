"""Create the participant pack or a repository-ready project archive. Does not publish or submit."""
import argparse
import csv
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"deliverables"
GAMES=("water-sort","gem-match","2048","retroban")
FORBIDDEN=re.compile(rb"(?i)(?:sk-(?:proj-|svcacct-)?[a-zA-Z0-9_\-]{24,}|gh[pousr]_[a-zA-Z0-9]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|Authorization:\s*Bearer\s+[A-Za-z0-9._-]{20,})")

def children(path):
    return sorted(p for p in path.rglob("*") if p.is_file() and not p.is_symlink() and not any(x in ("__pycache__",".git","node_modules",".tools") for x in p.relative_to(path).parts))

def archive(path,members):
    OUT.mkdir(exist_ok=True)
    interim=path.with_suffix(".writing")
    recorded=set()
    with ZipFile(interim,"w",ZIP_DEFLATED,compresslevel=6) as z:
        for p,dest in members:
            dest=str(dest).replace("\\","/")
            if dest in recorded:continue
            assert not dest.startswith("/") and ".." not in dest.split("/") and all(not x.startswith(".env") for x in dest.split("/")),dest
            if not p.exists():raise FileNotFoundError(p)
            if p.suffix.lower() in (".md",".txt",".html",".css",".py",".js",".json",".jsonl",".csv",".diff",".cmd",".command"):
                if FORBIDDEN.search(p.read_bytes()):raise ValueError("Unexpected credential-like material in "+dest)
            z.write(p,dest);recorded.add(dest)
    with ZipFile(interim) as z:
        assert z.testzip() is None and len(z.namelist())==len(recorded)
    os.replace(interim,path)
    print(path.name,len(recorded),"files",round(path.stat().st_size/1e6,2),"MB")

def participant():
    site=ROOT/"site"
    assert len(list((site/"games").glob("*/*/index.html")))==8
    members=[(p,"site/"+p.relative_to(site).as_posix()) for p in children(site)]
    members.extend((p,p.name) for p in children(ROOT/"portable"))
    archive(OUT/"Playtest-Offline.zip",members)
    invites=ROOT/"human/invitations"
    assert len(list(invites.glob("P??.txt")))==6
    archive(OUT/"Six-Participant-Invitations.zip",[(p,p.name) for p in sorted(invites.glob("P??.txt"))])

def project(final):
    subprocess.run([sys.executable,str(ROOT/"analysis/analyze.py")],check=True)
    status=json.loads((ROOT/"report/status.json").read_bytes())
    if final and not status["all_games_complete"]:
        raise SystemExit("Final archive requires six genuine complete human returns and verified AI scores for all games. Build a working archive instead.")
    tag="FINAL" if final else "WORKING"
    report=ROOT/"report"/("Bonus_Report.pdf" if final else "Bonus_Report_DRAFT.pdf")
    subprocess.run([sys.executable,str(ROOT/"analysis/print_report.py"),"--output",str(report)],check=True)
    paths=[ROOT/"README.md",ROOT/"bundle.py",ROOT/"admin/form-checklist.md"]
    for directory in ("site","portable","analysis","human/blank-templates","human/invitations"):
        paths+=children(ROOT/directory)
    paths+=[ROOT/"human"/n for n in ("assignments.csv","collection.md","invitations.md")]
    paths+=list((ROOT/"human/responses").glob("*.csv"))
    paths+=list((ROOT/"human/responses").glob("*.md"))
    paths+=sorted((ROOT/"human/raw-returns").glob("C161-P??-ratings.csv"))
    paths+=sorted((ROOT/"human/retests").glob("C161-P??-retest-ratings.csv"))
    paths+=sorted((ROOT/"human/retests").glob("*.json"))
    paths+=sorted((ROOT/"human/retests/evidence").glob("*.png"))
    paths+=[p for p in (ROOT/"development").glob("*") if p.is_file() and p.suffix.lower() in (".py",".diff",".json",".md")]
    paths+=children(ROOT/"development/notices")
    qa=ROOT/"development/qa"
    paths+=children(qa)
    paths+=[p for p in children(ROOT/"report") if p.parent==ROOT/"report" and (p.suffix!=".pdf" or p==report)]
    for p in children(ROOT/"ai"):
        rel=p.relative_to(ROOT/"ai")
        if (rel.parts[0] in ("practice","preflight") or p.suffix in (".log",".lock",".tmp",".pyc") or
            p.name.startswith("ratings-write-")):continue
        if p.suffix.lower() in (".json",".jsonl",".csv",".md",".py",".txt",".png",".jpg",".webp"):paths.append(p)
    assert "names-private-template.txt" not in [p.name for p in paths]
    archive(OUT/f"C161-Playtest-Project-{tag}.zip",[(p,p.relative_to(ROOT).as_posix()) for p in paths])

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stage",choices=("participant","working","final"))
    stage=cli.parse_args().stage
    if stage=="participant":participant()
    else:project(stage=="final")
