"""Exercise shared participant site at a project-pages subpath using an isolated temporary Chrome profile."""
import argparse
import csv
import functools
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.request import urlopen
import websocket

ROOT=Path(__file__).resolve().parents[1]
PREFIX="/c161-arcade-playtest"
class Handler(SimpleHTTPRequestHandler):
    def translate_path(self,path):
        if path.startswith(PREFIX+"/"):path=path[len(PREFIX):]
        return super().translate_path(path)
    def log_message(self,*args):pass
class CDP:
    def __init__(self,url):self.ws=websocket.create_connection(url,suppress_origin=True,timeout=10);self.n=0
    def call(self,method,**params):
        self.n+=1;req=self.n;self.ws.send(json.dumps(dict(id=req,method=method,params=params)))
        while True:
            r=json.loads(self.ws.recv())
            if r.get("id")==req:
                assert "error" not in r,r
                return r.get("result")
    def js(self,s):
        r=self.call("Runtime.evaluate",expression=s,returnByValue=True,awaitPromise=True,userGesture=True)
        assert "exceptionDetails" not in r,r.get("exceptionDetails")
        return r["result"].get("value")
def until(f):
    for _ in range(150):
        result=f()
        if result:return result
        time.sleep(.07)
    raise AssertionError("Timed out waiting for test state")
def run(exe):
    with tempfile.TemporaryDirectory(prefix="c161-human-test-") as work:
        tmp=Path(work);profile=tmp/"browser";dl=tmp/"downloads";dl.mkdir()
        server=ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Handler,directory=str(ROOT/"site")))
        th=threading.Thread(target=server.serve_forever,daemon=True);th.start()
        home=f"http://127.0.0.1:{server.server_port}"+PREFIX+"/"
        chrome=subprocess.Popen([str(exe),"--headless","--no-first-run","--disable-background-networking",
              "--disable-extensions","--disable-gpu","--disable-sync","--remote-debugging-port=0",
              f"--user-data-dir={profile}","about:blank"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            port=until(lambda: (profile/"DevToolsActivePort").is_file() and (profile/"DevToolsActivePort").read_text().splitlines()[0])
            api=f"http://127.0.0.1:{port}";get=lambda p:json.load(urlopen(api+p,timeout=3))
            browser=CDP(get("/json/version")["webSocketDebuggerUrl"])
            main=next(t for t in get("/json/list") if t["type"]=="page");page=CDP(main["webSocketDebuggerUrl"])
            browser.call("Browser.setDownloadBehavior",behavior="allow",downloadPath=str(dl))
            def go(url,selector):
                page.call("Page.navigate",url=url);until(lambda:page.js("document.readyState==='complete' && Boolean(document.querySelector("+json.dumps(selector)+"))"))
            go(home+"study/P01.html","#enrol");assert page.js("location.search")=="?p=P01"
            page.js("document.querySelector('#eligible').click();document.querySelector('#consent').click();document.querySelector('#enrol').requestSubmit()")
            for i,(g,v) in enumerate(json.loads((ROOT/"site/study/schedules.js").read_text().split(" = ",1)[1].rstrip(";\n"))["P01"]):
                until(lambda:page.js("Boolean(document.querySelector('#launch'))"))
                expected=home+"games/"+g+"/"+v+"/";assert page.js("document.querySelector('#launch').href")==expected
                page.js("document.querySelector('#launch').click()")
                try:game=until(lambda:next((x for x in get("/json/list") if x["url"].split("?")[0].split("#")[0]==expected),None))
                except AssertionError as e:raise AssertionError((i,g,expected,[x["url"] for x in get("/json/list")])) from e
                game_page=CDP(game["webSocketDebuggerUrl"]);assert game_page.js("window.opener === null");game_page.ws.close()
                browser.call("Target.closeTarget",targetId=game["id"]);until(lambda:page.js("Boolean(document.querySelector('#ratings'))"))
                if i==0:
                    go(home+"?p=P01","#ratings")
                    page.js("document.querySelector('#backup').click()")
                    backup=until(lambda:next(dl.glob("*resume.json"),None));assert json.loads(backup.read_bytes())["rows"][0]["status"]=="started"
                    page.js("localStorage.clear()");go(home+"?p=P01","#enrol")
                    root=page.call("DOM.getDocument")["root"]["nodeId"]
                    node=page.call("DOM.querySelector",nodeId=root,selector="#restore")["nodeId"]
                    page.call("DOM.setFileInputFiles",nodeId=node,files=[str(backup)])
                    until(lambda:page.js("Boolean(document.querySelector('#ratings'))"))
                values=dict(action_attempts="1",stop_reason="active_time_cap" if g=="gem-match" else "target_reached",engagement="4",functionality="5",willingness_to_continue="6")
                if g=="gem-match":values.update(active_minutes="1",moves_remaining="0")
                if g=="retroban":values["help_viewed"]="yes"
                def submit(data):
                    return page.js("(()=>{const f=document.querySelector('#ratings');Object.entries("+json.dumps(data)+").forEach(([k,v])=>{f.elements.namedItem(k).value=v});f.requestSubmit()})()")
                submit(values);assert page.js("document.querySelector('#error').textContent.length")>0
                values["action_attempts"]="15" if g=="gem-match" else "8"
                if g=="gem-match":values["active_minutes"]="12"
                if i==7:
                    page.js("const miss=document.querySelector('#missing');miss.elements.reason.value='technical_issue';miss.requestSubmit()")
                else:submit(values)
            assert "7 of 8" in page.js("document.querySelector('h1+p').textContent")
            page.js("document.querySelector('#csv').click()");csvfile=until(lambda:next(dl.glob("*ratings.csv"),None))
            with csvfile.open(encoding="utf-8-sig",newline="") as fp:rows=list(csv.DictReader(fp))
            assert len(rows)==8 and sum(r["status"]=="rated" for r in rows)==7
            assert all(int(r["actual_sequence"])==i+1 for i,r in enumerate(rows)) and not rows[-1]["engagement"]
            from analyze import human
            ratings,status,people=human(dl);assert len(ratings)==7 and len(status)==8 and people=={"P01"}
            print("Verified project subpath, eight real game-tab launches, new-tab isolation, required exposure, reload, partial export, JSON restore and CSV importer. Temporary fixtures only.")
            browser.call("Browser.close")
        finally:
            if chrome.poll() is None:
                try:chrome.wait(timeout=3)
                except subprocess.TimeoutExpired:chrome.kill();chrome.wait()
            server.shutdown();server.server_close()
if __name__=="__main__":
    par=argparse.ArgumentParser();par.add_argument("--chrome",default=os.environ.get("CHROME") or shutil.which("google-chrome") or "C:/Program Files/Google/Chrome/Application/chrome.exe");run(par.parse_args().chrome)
