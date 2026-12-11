"""Run one independent browser and one independent visual player. Never reads game state."""
import argparse
import csv
import hashlib
import json
import os
import shutil
import sys
import tempfile
import threading
import time
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from vision_session import Player

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'development'/'.tools'))
from playwright.sync_api import sync_playwright

WIDTH, HEIGHT = 960, 960
GOALS = {
    'water-sort': 'Attempt at least five intentional pours, or stop sooner if you reach the end of a level. Selecting a source alone is not a completed pour attempt. If the game takes separate source and destination clicks, group them as one operation or mark a selection by itself as setup.',
    '2048': 'Attempt at least eight directional tile moves, or stop sooner if the game ends.',
    'retroban': 'Before your first movement attempt, open and read the game’s own help once: click to start, use H or the ? help control, inspect the resulting screenshot, then dismiss the help and play. Attempt at least eight intentional movement steps, or stop sooner if you complete the first level.',
    'gem-match': 'Play one complete round if you can. The session ends when the round naturally ends or after 12 minutes of playing, including observation and thinking. Try to make purposeful matches. Read the remaining moves if a number is plainly visible.',
    'practice': 'Click the visible round target twice. Stop at the completion screen.'}
COUNTS = {'water-sort':5,'2048':8,'retroban':8,'practice':2}
PLAY_TEMPLATE = ("You are playing one browser game. The image is the current viewport, 960 pixels wide by 960 high. "
    "Coordinates are integers measured from the top-left of that image. {goal} "
    "Choose actions from what is visible. You may issue up to four intentional operations, each with up to four inputs. "
    "For each operation give kind=play for a single intended game move or attempt; use kind=interface for menus, selecting a starting point alone, or scrolling. "
    "Use a click or drag, arrow/WASD/space/enter keys, or scroll. Use drag for a swipe if appropriate. A click has a starting coordinate only. "
    "If the board changes unpredictably, inspect a fresh screen before deciding what to do next. "
    "Report only a short literal observation. Set terminal=true only if the current image visibly shows the required level/round completion or end. "
    "If finished, request no inputs. Use remaining_moves=-1 when the display does not explicitly give the number. "
    "Use 0 for unused coordinate fields and an empty string for unused keys.")
RATINGS = ("Your play period has ended. Thinking only about what you personally experienced in this game, rate each item with one integer 1 through 10. "
    "How engaging was this version? (1 Not at all engaging; 10 Extremely engaging.) "
    "How well did this version function while you played? (1 Very poorly; 10 Extremely well. Think about controls, feedback and problems you actually encountered.) "
    "How willing would you be to keep playing this version? (1 Not at all willing; 10 Extremely willing.) "
    "In one sentence mention a visible feature or interaction that informed your ratings. "
    "Record the displayed score or remaining moves if clearly visible, otherwise use unknown. "
    "Indicate whether this final image visibly shows the end of the required round or level.")
def obj(fields):
    return {'type':'object','properties':fields,'required':list(fields),'additionalProperties':False}
S={'type':'string'}; I={'type':'integer'}; B={'type':'boolean'}
CMD=obj({'type':{'type':'string','enum':['click','drag','key','scroll','wait']},
    'x':I,'y':I,'x2':I,'y2':I,'key':S})
OPS=obj({'kind':{'type':'string','enum':['play','interface']},'inputs':{'type':'array','items':CMD,'minItems':1,'maxItems':4}})
MOVE=obj({'observation':S,'terminal':B,'remaining_moves':I,'operations':{'type':'array','items':OPS,'maxItems':4}})
POINTS={'type':'integer','minimum':1,'maximum':10}
RATE=obj({'engagement':POINTS,'functionality':POINTS,'willingness_to_continue':POINTS,
          'experience':S,'displayed_score':S,'remaining_moves':S,'visible_terminal':B})
KEYS={s.lower():s for s in ('ArrowUp','ArrowDown','ArrowLeft','ArrowRight','Enter','Space','Escape','Tab','Backspace','w','a','s','d','z','r','h','?')}
KEYS.update({'up':'ArrowUp','down':'ArrowDown','left':'ArrowLeft','right':'ArrowRight',' ':'Space'})
def dump(path,data):
    path.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
def digest(data):
    return hashlib.sha256(data).hexdigest()

@contextmanager
def website(directory):
    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self,*a): pass
    httpd=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(directory)))
    thread=threading.Thread(target=httpd.serve_forever,daemon=True)
    thread.start()
    try: yield 'http://127.0.0.1:'+str(httpd.server_port)
    finally:
        httpd.shutdown()
        httpd.server_close()

def apply_input(page,cmd):
    tp=cmd['type']
    x,y,x2,y2=(cmd[n] for n in ('x','y','x2','y2'))
    if tp in ('click','drag') and not (0<=x<WIDTH and 0<=y<HEIGHT): raise ValueError('input outside viewport')
    if tp=='click':page.mouse.click(x,y)
    elif tp=='drag':
        if not (0<=x2<WIDTH and 0<=y2<HEIGHT):raise ValueError('end outside viewport')
        page.mouse.move(x,y);page.mouse.down();page.mouse.move(x2,y2,steps=8);page.mouse.up()
    elif tp=='key':
        if cmd['key'].lower() not in KEYS:raise ValueError('unrecognized key')
        page.keyboard.press(KEYS[cmd['key'].lower()])
    elif tp=='scroll':page.mouse.wheel(max(-800,min(800,x2)),max(-800,min(800,y2)))
    elif tp!='wait':raise ValueError('unknown input')
    page.wait_for_timeout(160 if tp!='wait' else 500)

def run(game,version,number,trial,game_dir,dest,expected_model,goal_override=None,
        prompt_override=None,action_schema=None):
    if not (game_dir/'index.html').is_file(): raise ValueError('Frozen index missing')
    dest.mkdir(parents=True,exist_ok=False)
    chrome = Path(os.environ.get('PROGRAMFILES','C:/Program Files'))/'Google/Chrome/Application/chrome.exe'
    log=dest/'events.jsonl'
    def event(record):
        with log.open('a',encoding='utf8') as out:
            out.write(json.dumps(record,ensure_ascii=False)+'\n')
    with tempfile.TemporaryDirectory(prefix='player-') as blank, website(game_dir) as url, sync_playwright() as pw:
        player=Player(blank,expected_model)
        browser=None
        try:
            browser=pw.chromium.launch(executable_path=str(chrome),headless=True)
            ctx=browser.new_context(viewport={'width':WIDTH,'height':HEIGHT},device_scale_factor=1,
                locale='en-US',timezone_id='America/Los_Angeles',service_workers='block')
            page=ctx.new_page()
            event(dict(type='session',trial_id=trial,game=game,version=version,number=number,
                model=player.model,auth='ChatGPT',thread=player.id,sources=player.sources,browser='Chrome '+browser.version,
                viewport=[WIDTH,HEIGHT],developer='Only respond to the experiment interface. Use no tools.'))
            page.on('pageerror',lambda err:event(dict(type='browser_error',message=str(err)[:600])))
            page.goto(url+'/',wait_until='domcontentloaded',timeout=45000)
            page.wait_for_timeout(900)
            count=0; total_inputs=0; screen_ix=0; reason=None; last_remaining=-1;distinct=set()
            started=time.monotonic()
            prompt=prompt_override or PLAY_TEMPLATE.format(goal=goal_override or GOALS[game])
            while reason is None:
                png=page.screenshot(animations='allow',timeout=15000)
                image=dest/f'frame-{screen_ix:03d}.png';image.write_bytes(png)
                stamp=round(time.monotonic()-started,3);distinct.add(digest(png))
                remaining=(f" The operator has performed {count} game operations so far."
                    if game!='gem-match' else f" Elapsed playing time is {int(stamp)} seconds.")
                text=prompt+remaining
                answer,turn,latency=player.ask(text,png,action_schema or MOVE)
                event(dict(type='decision',frame=image.name,sha256=digest(png),turn=turn,seconds=stamp,
                    prompt=text,response=answer,model_seconds=latency))
                if answer['remaining_moves']>=0:last_remaining=answer['remaining_moves']
                if answer['terminal'] and count>0:
                    reason='visible_terminal';break
                if game=='gem-match' and time.monotonic()-started>=720:
                    reason='12_minute_limit';break
                for op in answer['operations']:
                    delivered=[]
                    for command in op['inputs']:
                        try:
                            apply_input(page,command);delivered.append(command)
                        except ValueError as err:
                            event(dict(type='undelivered',command=command,error=str(err)))
                            break
                    total_inputs+=len(delivered)
                    is_play=(op['kind']=='play' and len(delivered)==len(op['inputs']) and
                        any(c['type'] in ('key','click','drag') for c in delivered))
                    if is_play:count+=1
                    event(dict(type='delivery',frame=image.name,turn=turn,kind=op['kind'],counted=is_play,inputs=delivered))
                    if count>=COUNTS.get(game,10**6):
                        reason='operation_goal';break
                page.wait_for_timeout(380)
                screen_ix+=1
                if game=='gem-match' and time.monotonic()-started>=720:reason='12_minute_limit'
                if game!='gem-match' and (screen_ix>35 or time.monotonic()-started>540) and reason is None:
                    raise RuntimeError('Incomplete exposure; preserve trial and investigate')
            final=page.screenshot(animations='allow',timeout=15000)
            image=dest/'final.png';image.write_bytes(final);distinct.add(digest(final))
            elapsed=round(time.monotonic()-started,3)
            rating,turn,latency=player.ask(RATINGS,final,RATE)
            event(dict(type='rating',frame=image.name,sha256=digest(final),turn=turn,prompt=RATINGS,response=rating,model_seconds=latency))
            assert count>0 and all(1<=rating[k]<=10 for k in ('engagement','functionality','willingness_to_continue'))
            row=dict(trial_id=trial,game=game,version=version,trial_number=number,
                **{k:rating[k] for k in ('engagement','functionality','willingness_to_continue')},
                total=sum(rating[k] for k in ('engagement','functionality','willingness_to_continue')),
                software='OpenAI Codex (ChatGPT)',model=player.model,thread_id=player.id,
                play_operations=count,delivered_inputs=total_inputs,distinct_screens=len(distinct),seconds=elapsed,
                reason_for_stopping=reason,remaining_moves=rating['remaining_moves'],last_readable_moves=last_remaining,
                visible_terminal=rating['visible_terminal'],experience=rating['experience'],displayed_score=rating['displayed_score'])
            dump(dest/'verified-rating.json',row)
            return row
        finally:
            if browser is not None:browser.close()
            player.close()
