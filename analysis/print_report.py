"""Print the generated English report to a letter-size PDF using a clean browser profile."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]

def installed_browser():
    override=os.getenv("PLAYTEST_BROWSER")
    options=[override,shutil.which("google-chrome"),shutil.which("chromium"),shutil.which("chromium-browser"),
             "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
             "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"]
    for env in ("ProgramFiles","ProgramFiles(x86)","LOCALAPPDATA"):
        base=Path(os.environ.get(env,""))
        options.extend([base/"Google/Chrome/Application/chrome.exe",base/"Microsoft/Edge/Application/msedge.exe"])
    return next((str(p) for p in options if p and Path(p).is_file()),None)

def render(source,output):
    chrome=installed_browser()
    if not chrome:
        raise SystemExit("Set PLAYTEST_BROWSER to the full path to Chrome, Chromium or Edge; alternatively open report.html and choose Print > Save as PDF.")
    with tempfile.TemporaryDirectory(prefix="c161-report-") as temp:
        # The source uses embedded styles and text only; copy to a temporary
        # directory so local user information does not appear in the PDF.
        page=Path(temp)/"research.html"
        webpage=source.read_text(encoding="utf8")
        from exposure_appendix import section
        appendix=section()
        if appendix:
            webpage=webpage.replace("</body>",appendix+"</body>")
        (source.parent/"report-for-print.html").write_text(webpage,encoding="utf8")
        page.write_text(webpage,encoding="utf8")
        result=Path(temp)/"report.pdf"
        args=[chrome,"--headless","--disable-gpu","--disable-extensions","--no-first-run",
              "--user-data-dir="+str(Path(temp)/"profile"),"--no-pdf-header-footer","--print-to-pdf="+str(result),page.as_uri()]
        subprocess.run(args,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=80)
        data=result.read_bytes()
        if not data.startswith(b"%PDF-") or not 1000<len(data)<10_000_000:
            raise RuntimeError("PDF generation failed or exceeded the form limit of 10 MB")
        output.parent.mkdir(parents=True,exist_ok=True)
        output.write_bytes(data)
    print(output.name,output.stat().st_size,"bytes")

if __name__=="__main__":
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--source",type=Path,default=ROOT/"report/report.html")
    arg.add_argument("--output",type=Path,default=ROOT/"report/Bonus_Report_DRAFT.pdf")
    a=arg.parse_args();render(a.source.resolve(),a.output.resolve())
