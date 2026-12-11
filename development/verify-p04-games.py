"""Developer-only browser checks for P04's localized game pages. No study sessions."""
import argparse
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
from threading import Thread
from urllib.parse import urlsplit

import verify_games as shared
from playwright.sync_api import sync_playwright

DEV = Path(__file__).resolve().parent
OUT = DEV/"qa"/"p04"
BASE = "/c161-arcade-playtest/"


class SubpathServer(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_GET(self):
        if urlsplit(self.path).path=="/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        if not self.path.startswith((BASE+"games/",BASE+"study/games-zh/")):
            self.send_error(404)
            return
        self.path=self.path[len(BASE)-1:]
        super().do_GET()


def shot(page,slug,arm,tag,element=None):
    name=f"{slug}-{arm}-{tag}.png"
    (element or page).screenshot(path=str(OUT/name),animations="disabled")
    return name


def has_chinese(text):
    return bool(re.search(r"[\u3400-\u9fff]",text))


def water(page,arm):
    label=page.locator("#btn-start").inner_text()
    assert has_chinese(label),label
    shared.OUT=OUT
    result=shared.water(page,arm)
    undo=page.locator("#btn-undo").inner_text()
    assert has_chinese(undo) and has_chinese(page.title())
    return dict(result,start_label=label,undo_label=undo)


def gem(page,arm):
    canvas=page.locator("#game")
    canvas.scroll_into_view_if_needed()
    box=canvas.bounding_box()
    cap={"A":30,"B":20}[arm]
    count=lambda: int(page.locator("#moves").inner_text())
    assert count()==cap and has_chinese(page.title())
    def swap(pair):
        for r,c in pair:
            page.mouse.click(box["x"]+(c+.5)*box["width"]/8,box["y"]+(r+.5)*box["height"]/8)
    def board():
        return canvas.evaluate("""e=>{const ctx=e.getContext('2d'),s=e.width/8;
          return Array.from({length:8},(_,r)=>Array.from({length:8},(_,c)=>
            [...ctx.getImageData((c+.5)*s,(r+.7)*s,1,1).data].join(',')));}""")
    restart=page.locator("#restart")
    assert has_chinese(restart.inner_text())
    exhausted=0
    invalid_message=""
    for attempt in range(8):
        for index in range(cap):
            valid,invalid=shared.gem_swaps(board())
            if index==0:
                swap(invalid[0])
                invalid_message=page.locator("#message").inner_text()
                assert count()==cap and "没有消除" in invalid_message
            if not valid:
                exhausted+=1
                restart.click()
                break
            swap(valid[0])
            assert count()==cap-index-1
        else:
            break
    assert count()==0
    message=page.locator("#message").inner_text()
    assert "步数用完" in message and int(page.locator("#score").inner_text())>0
    img=shot(page,"gem-match",arm,"terminal")
    swap(((0,0),(0,1)))
    assert count()==0
    restart.click()
    assert count()==cap
    return dict(initial=cap,terminal_steps=0,reset=cap,dead_boards=exhausted,
                invalid_status=invalid_message,terminal_status=message,screenshot=img)


def tiles(page,arm):
    page.locator(".tile-inner").first.wait_for()
    how=page.locator(".game-explanation")
    prose=how.inner_text()
    assert "方向键" in prose and ("例如" in prose)==(arm=="A"),prose
    how_image=shot(page,"2048",arm,"instructions",how)
    moves=page.locator(".moves-container")
    assert int(moves.inner_text())==0
    for key in ["ArrowLeft","ArrowUp","ArrowRight","ArrowDown","ArrowRight","ArrowUp"]*8:
        page.keyboard.press(key)
        page.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
        n=int(moves.inner_text())
        points=int(page.locator(".score-container").evaluate("e=>e.firstChild.textContent"))
        if n>=4 and points>0:
            break
    assert n>=4 and points>0
    page.locator(".game-container").scroll_into_view_if_needed()
    img=shot(page,"2048",arm,"played")
    page.reload()
    page.locator(".tile-inner").first.wait_for()
    assert int(moves.inner_text())==n
    return dict(instructions=prose,arrow_moves=n,merge_points=points,
                same_tab_saved_moves=n,screenshots=[how_image,img])


def retro(page,arm):
    page.get_by_role("button",name="点击开始").click()
    page.locator(".board .tile.player").wait_for()
    page.keyboard.press("h")
    help=page.locator("#help-dialog")
    help.wait_for()
    prose=help.inner_text()
    assert "玩法说明" in prose and "移动" in prose
    assert ("不能拉箱子" in prose and "前方的格子必须是空的" in prose)==(arm=="B"),prose
    img=shot(page,"retroban",arm,"help",help)
    help.get_by_role("button",name="确定").click()
    board=shared.retro_board(page)
    boxes=lambda b:{(r,c) for r,c,v in b if "crate" in v.split()}
    before=boxes(board)
    route=shared.push_route(board)
    for key in route:
        page.keyboard.press(key)
    counter=page.locator(".move-count")
    assert int(counter.inner_text())==len(route)
    assert len(boxes(shared.retro_board(page))-before)==1
    played=shot(page,"retroban",arm,"push")
    page.keyboard.press("u")
    assert boxes(shared.retro_board(page))==before and int(counter.inner_text())==len(route)-1
    return dict(instructions=prose,keys=route,pushed_boxes=1,undo_restored=True,screenshots=[img,played])


def isolation(browser,base,slug):
    ctx=browser.new_context(locale="en-US")
    page=ctx.new_page()
    routes=[(f"{parent}{slug}/{arm}/",language+arm) for language,parent in [
        ("EN","games/"),("ZH","study/games-zh/")] for arm in "AB"]
    scopes={}
    try:
        for route,tag in routes:
            page.goto(base+route)
            assert page.evaluate("()=>gameTabStorage.getItem('developer-isolation-probe')") is None
            page.evaluate("tag=>gameTabStorage.setItem('developer-isolation-probe',tag)",tag)
            if slug in ("2048","retroban"):
                page.wait_for_function("""()=>navigator.serviceWorker.getRegistration().then(r=>
                  !!r?.active && r.active.state==='activated')""",timeout=30000)
                reg=page.evaluate("""async()=>{const r=await navigator.serviceWorker.ready;
                    return [r.scope,r.active.scriptURL];}""")
                assert reg[0]==base+route,(tag,reg)
                scopes[tag]=urlsplit(reg[0]).path
        for route,tag in routes:
            page.goto(base+route)
            assert page.evaluate("()=>gameTabStorage.getItem('developer-isolation-probe')")==tag
        assert page.evaluate("()=>localStorage.length")==0
        caches=page.evaluate("async()=>(await caches.keys()).sort()")
        if scopes:
            assert len(caches)==4 and all(sum(scope in c for c in caches)==1 for scope in scopes.values()),caches
        new_tab=ctx.new_page()
        new_tab.goto(base+routes[-1][0])
        assert new_tab.evaluate("()=>gameTabStorage.getItem('developer-isolation-probe')") is None
        return dict(all_four_untouched_on_first_visit=True,same_tab_reads_own_saved_value=True,
                    fresh_chinese_tab_empty=True,site_local_storage_keys=0,worker_scopes=scopes,cache_count=len(caches))
    finally:
        ctx.close()


def run():
    parser=argparse.ArgumentParser()
    parser.add_argument("--browser",default=r"C:\Program Files\Google\Chrome\Application\chrome.exe")
    parser.add_argument("--public-base",help="When provided, check the same static game URLs on a deployed site.")
    args=parser.parse_args()
    OUT.mkdir(exist_ok=True,parents=True)
    server=None
    if args.public_base:
        base=args.public_base.rstrip("/")+"/"
    else:
        server=ThreadingHTTPServer(("127.0.0.1",0),partial(SubpathServer,directory=str(DEV.parent/"site")))
        Thread(target=server.serve_forever,daemon=True).start()
        base=f"http://127.0.0.1:{server.server_port}"+BASE
    report={"started_utc":datetime.now(timezone.utc).isoformat(),"prefix":urlsplit(base).path,"games":{},"isolation":{}}
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=args.browser,headless=True)
            report["browser"]=browser.version
            for slug,take_action in (("water-sort",water),("gem-match",gem),("2048",tiles),("retroban",retro)):
                for arm in "AB":
                    ctx=browser.new_context(viewport={"width":1100,"height":840},locale="en-US",reduced_motion="reduce")
                    page=ctx.new_page()
                    err=[];bad=[];requests=set()
                    ctx.on("request",lambda r: requests.add(r.url) if r.url.startswith(("http:","https:")) else None)
                    ctx.on("response",lambda r:bad.append((r.status,r.url)) if r.status>=400 else None)
                    page.on("pageerror",lambda e:err.append(str(e)))
                    try:
                        page.goto(base+f"study/games-zh/{slug}/{arm}/")
                        play=take_action(page,arm)
                        assert page.locator("html").get_attribute("lang").lower().startswith("zh")
                        outside=[u for u in requests if not u.startswith(base+f"games/{slug}/{arm}/") and not u.startswith(base+"study/games-zh/")]
                        assert not outside and not bad and not err,(outside,bad,err)
                        report["games"][f"{slug}/{arm}"]={"play":play,"requests":len(requests),"http_errors":bad,"page_errors":err}
                        print("PASS",slug,arm,flush=True)
                    finally:
                        ctx.close()
                report["isolation"][slug]=isolation(browser,base,slug)
                print("PASS language/version storage",slug,flush=True)
            browser.close()
    finally:
        if server:
            server.shutdown()
            server.server_close()
        report["ended_utc"]=datetime.now(timezone.utc).isoformat()
        name="public-game-checks.json" if args.public_base else "local-game-checks.json"
        (OUT/name).write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")


if __name__=="__main__":
    run()
