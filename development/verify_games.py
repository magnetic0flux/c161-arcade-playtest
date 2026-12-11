"""Play the eight mounted games in independent, non-participant Chromium contexts."""
from __future__ import annotations

import argparse
from collections import deque
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import sys
from threading import Thread
from urllib.parse import urlsplit

DEV = Path(__file__).resolve().parent
sys.path.insert(0, str(DEV / ".tools"))
from playwright.sync_api import sync_playwright

OUT = DEV / "qa"
SITE = DEV.parent / "site"
GAMES = ("water-sort", "gem-match", "2048", "retroban")


class LocalGameServer(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if not urlsplit(self.path).path.startswith("/games/"):
            if urlsplit(self.path).path == "/favicon.ico":
                self.send_response(204)
                self.end_headers()
            else:
                self.send_error(404)
            return
        super().do_GET()


def snap(page, slug, letter, what, locator=None):
    path = OUT / f"{slug}-{letter}-{what}.png"
    (locator or page).screenshot(path=str(path), animations="disabled")
    return path.name


def water(page, letter):
    page.locator("#btn-start").click()
    tubes = page.locator(".tube")
    fills = tubes.evaluate_all("""ts => ts.map(t =>
        Array.from(t.querySelectorAll('.slot')).filter(s=>s.style.background !== 'transparent').length)""")
    src = next(i for i, n in enumerate(fills) if n)
    dst = fills.index(0)
    tubes.nth(src).click()
    selected = page.locator(".tube.sel")
    selected.wait_for()
    selected.evaluate("e=>Promise.all(e.getAnimations().map(a=>a.finished.catch(()=>{})))")
    outline = selected.evaluate("e=>[getComputedStyle(e).outlineWidth,getComputedStyle(e).outlineStyle,getComputedStyle(e).outlineColor]")
    assert (outline == ["4px","solid","rgb(255, 225, 115)"]) == (letter == "B"), outline
    image = snap(page, "water-sort", letter, "selected")
    tubes.nth(dst).click()
    assert page.locator("#hud-moves").inner_text() == "1"
    page.locator("#btn-undo").click()
    assert page.locator("#hud-moves").inner_text() == "0"
    return dict(tubes=len(fills), source=src+1, destination=dst+1, selection_outline=outline,
                moves_after_pour=1, moves_after_undo=0, screenshot=image)


def gem_swaps(board):
    def match(r, c):
        val = board[r][c]
        for dr, dc in ((0, 1), (1, 0)):
            same = 1
            for direction in (1, -1):
                rr, cc = r + dr*direction, c + dc*direction
                while 0 <= rr < 8 and 0 <= cc < 8 and board[rr][cc] == val:
                    same += 1
                    rr, cc = rr + dr*direction, cc + dc*direction
            if same >= 3:
                return True
        return False
    yes, no = [], []
    for r in reversed(range(8)):
        for c in range(8):
            for rr, cc in ((r, c+1), (r+1, c)):
                if rr >= 8 or cc >= 8:
                    continue
                board[r][c], board[rr][cc] = board[rr][cc], board[r][c]
                (yes if match(r,c) or match(rr,cc) else no).append(((r,c),(rr,cc)))
                board[r][c], board[rr][cc] = board[rr][cc], board[r][c]
    return yes, no


def gem(page, letter):
    canvas = page.locator("#game")
    canvas.scroll_into_view_if_needed()
    box = canvas.bounding_box()
    moves = page.locator("#moves")
    cap = {"A": 30, "B": 20}[letter]
    assert int(moves.inner_text()) == cap
    def tap(pair):
        for r,c in pair:
            page.mouse.click(box["x"]+(c+.5)*box["width"]/8, box["y"]+(r+.5)*box["height"]/8)
    def visible_board():
        return canvas.evaluate("""e=>{const ctx=e.getContext('2d');const s=e.width/8;
            return Array.from({length:8},(_,r)=>Array.from({length:8},(_,c)=>
                Array.from(ctx.getImageData(c*s+s/2,r*s+.7*s,1,1).data).join(',')));}""")
    invalid_checked = False
    dead_boards = []
    for attempt in range(8):
        for i in range(cap):
            yes, no = gem_swaps(visible_board())
            if not invalid_checked:
                before = int(moves.inner_text())
                tap(no[0])
                assert int(moves.inner_text()) == before and "No match" in page.locator("#message").inner_text()
                invalid_checked = True
            if not yes:
                dead_boards.append(cap-i)
                page.locator("#restart").click()
                break
            tap(yes[0])
            assert int(moves.inner_text()) == cap-i-1
        else:
            break
    assert int(moves.inner_text()) == 0
    status = page.locator("#message").inner_text()
    points = int(page.locator("#score").inner_text())
    assert "Out of moves" in status and points > 0
    image = snap(page, "gem-match", letter, "limit")
    tap(((0,0),(0,1)))
    assert int(moves.inner_text()) == 0 and int(page.locator("#score").inner_text()) == points
    page.locator("#restart").click()
    assert int(moves.inner_text()) == cap and int(page.locator("#score").inner_text()) == 0
    return dict(initial=cap, successful_swaps_to_zero=cap, invalid_swap_free=invalid_checked,
                terminal_status=status, game_points_at_zero=points, restart_moves=cap,
                dead_boards_moves_remaining=dead_boards, screenshot=image)


def tiles(page, letter):
    page.locator(".tile-inner").first.wait_for()
    moves = page.locator(".moves-container")
    assert moves.inner_text() == "0"
    how = page.locator(".game-explanation")
    instructions = how.inner_text()
    assert ("For example" in instructions) == (letter == "A")
    how_image = snap(page, "2048", letter, "instructions", how)
    actual = 0
    for key in ["ArrowLeft", "ArrowUp", "ArrowLeft", "ArrowDown", "ArrowRight", "ArrowUp"] * 12:
        page.keyboard.press(key)
        page.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
        actual = int(moves.inner_text())
        if actual >= 4 and int(page.locator(".score-container").evaluate("e=>e.firstChild.textContent")) > 0:
            break
    points = int(page.locator(".score-container").evaluate("e=>e.firstChild.textContent"))
    assert actual >= 4 and points > 0, (actual, points)
    page.locator(".game-container").scroll_into_view_if_needed()
    image = snap(page,"2048",letter,"played")
    first_url = page.url
    # Independent top-level page has the same openerless storage semantics as the launcher.
    new_tab = page.context.new_page()
    new_tab.goto(first_url)
    new_tab.locator(".tile-inner").first.wait_for()
    assert new_tab.locator(".moves-container").inner_text() == "0"
    new_tab.close()
    page.reload()
    page.locator(".tile-inner").first.wait_for()
    assert int(moves.inner_text()) == actual
    assert page.evaluate("()=>localStorage.length") == 0
    return dict(arrow_key_moves=actual, game_points_after_merge=points, reload_moves=actual,
                fresh_same_variant_tab_moves=0, sitewide_saved_keys=0,
                instructions=instructions, screenshots=[image,how_image])


def retro_board(page):
    return page.locator(".board .tile").evaluate_all(r"""es=>es.map(e=>{
        const m=s=>Number(s.match(/\*\s*([0-9.]+)/)[1]);
        return [m(e.style.top),m(e.style.left),e.className];})""")


def push_route(board):
    cells = {(r,c): classes.split() for r,c,classes in board}
    start = next(x for x,v in cells.items() if "player" in v)
    queue = deque([(start,[])])
    seen = {start}
    directions = [(0,1,"ArrowRight"),(0,-1,"ArrowLeft"),(1,0,"ArrowDown"),(-1,0,"ArrowUp")]
    while queue:
        (r,c), route = queue.popleft()
        for dr,dc,key in directions:
            pos=(r+dr,c+dc)
            ahead=(r+2*dr,c+2*dc)
            if pos not in cells or "wall" in cells[pos]:
                continue
            if "crate" in cells[pos]:
                if ahead in cells and not {"crate","wall"}.intersection(cells[ahead]):
                    return route+[key]
            elif pos not in seen:
                seen.add(pos)
                queue.append((pos,route+[key]))
    raise AssertionError("No route to a legal push")


def retro(page, letter):
    page.get_by_role("button",name="Click to start").click()
    page.locator(".board .tile.player").wait_for()
    page.keyboard.press("h")
    help_dialog=page.locator("#help-dialog")
    help_dialog.wait_for()
    text=help_dialog.inner_text()
    assert ("cannot pull" in text)==(letter=="B")
    help_image=snap(page,"retroban",letter,"help",help_dialog)
    help_dialog.get_by_role("button",name="OK").click()
    board = retro_board(page)
    def crates(board):
        return sorted((r,c) for r,c,v in board if "crate" in v.split())
    before=crates(board)
    route=push_route(board)
    for key in route:
        page.keyboard.press(key)
    after=crates(retro_board(page))
    assert len(set(after)-set(before)) == 1, (route,before,after)
    counter=page.locator(".move-count")
    assert int(counter.inner_text()) == len(route)
    image=snap(page,"retroban",letter,"pushed")
    page.keyboard.press("u")
    assert crates(retro_board(page)) == before and int(counter.inner_text())==len(route)-1
    return dict(default_level_fragment=urlsplit(page.url).fragment, key_sequence=route,
                pushed_boxes=1, board_restored_on_undo=True, how_to_play=text, screenshots=[image,help_image])


def run():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser",default=os.getenv("CHROME_BIN",r"C:\Program Files\Google\Chrome\Application\chrome.exe"))
    parser.add_argument("--games",nargs="*",choices=GAMES,default=list(GAMES))
    args=parser.parse_args()
    OUT.mkdir(exist_ok=True)
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(LocalGameServer,directory=str(SITE)))
    Thread(target=server.serve_forever,daemon=True).start()
    host=f"127.0.0.1:{server.server_port}"
    report={}
    try:
        with sync_playwright() as playwright:
            browser=playwright.chromium.launch(executable_path=args.browser,headless=True)
            version=browser.version
            for slug in args.games:
                for letter in "AB":
                    context=browser.new_context(viewport={"width":1100,"height":840},locale="en-US",reduced_motion="reduce")
                    page=context.new_page()
                    page.set_default_timeout(6500)
                    errors=[]; failed=[]; external=[]
                    context.on("request",lambda req:external.append(req.url) if urlsplit(req.url).scheme in ("http","https") and urlsplit(req.url).netloc !=host else None)
                    context.on("response",lambda res:failed.append([res.status,res.url]) if res.status>=400 else None)
                    page.on("pageerror",lambda err:errors.append(str(err)))
                    try:
                        page.goto(f"http://{host}/games/{slug}/{letter}/")
                        details={"2048":tiles,"gem-match":gem,"retroban":retro,"water-sort":water}[slug](page,letter)
                        assert not errors and not failed and not external,(errors,failed,external)
                        report[f"{slug}/{letter}"]=dict(browser=version,details=details,script_errors=errors,http_errors=failed,external_requests=external)
                        print("PASS",slug,letter,flush=True)
                    except Exception:
                        page.screenshot(path=str(OUT/f"debug-{slug}-{letter}.png"))
                        print("FAILED",slug,letter,"errors",errors,failed,external,flush=True)
                        raise
                    finally:
                        context.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        name="functional-checks.json" if set(args.games)==set(GAMES) else "subset-"+"-".join(args.games)+".json"
        (OUT/name).write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")


if __name__=="__main__":
    run()
