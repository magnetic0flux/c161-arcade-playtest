"""Generate P04's Chinese entries from the sealed games; copy only localized UI code."""
from pathlib import Path
import json
import re

BASE=Path(__file__).resolve().parents[1]
GAMES=BASE/'site'/'games'
OUT=BASE/'site'/'study'/'games-zh'
PUBLIC='../../../study/games-zh/'

def write(p,text):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(text,encoding='utf8',newline='\n')

def read(p):return p.read_text(encoding='utf8')

def trans(text,translations):
    for original,chinese in translations:
        assert original in text,original
        text=text.replace(original,chinese)
    return text

def lines(text):
    return [s.split('|',1) for s in text.strip().splitlines()]

def original_ui(slug,name):
    a=read(GAMES/slug/'A'/name)
    assert a==read(GAMES/slug/'B'/name),name
    return a

def skeleton(slug,arm):
    text=read(GAMES/slug/arm/'index.html')
    return text.replace('<html lang="en"','<html lang="zh-CN"').replace('<head>',f'<head>\n  <base href="../../../../games/{slug}/{arm}/">',1)

def app_manifest(text,folder):
    man=json.loads(read(folder/'manifest.json'))
    # The localized page is the installed entry; icons still come from the original package.
    for icon in man.get('icons',[]):
        icon['src']='../../../../games/'+folder.parent.name+'/'+folder.name+'/'+icon['src'].removeprefix('./')
    for shot in man.get('screenshots',[]):
        shot['src']='../../../../games/'+folder.parent.name+'/'+folder.name+'/'+shot['src'].removeprefix('./')
    man.update(lang='zh-CN',id='./',start_url='./',scope='./')
    write(OUT/folder.parent.name/folder.name/'manifest.json',json.dumps(man,ensure_ascii=False,indent=2)+'\n')
    return text.replace('href="manifest.json"',f'href="{PUBLIC}{folder.parent.name}/{folder.name}/manifest.json"')

WORKER='''// Each Chinese game/arm has its own worker and cache. Original assets are read-only.
const scope = new URL(self.registration.scope);
const parts = scope.pathname.split('/').filter(Boolean);
const source = new URL('../../../../games/' + parts.at(-2) + '/' + parts.at(-1) + '/', scope);
const translated = new URL('../', scope);
const cacheName = 'p04-zh-v1|' + scope.pathname;
self.addEventListener('install', e => e.waitUntil(caches.open(cacheName).then(c => c.add(new URL('index.html',scope))).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if(e.request.method!=='GET' || url.origin!==scope.origin || !(url.pathname.startsWith(source.pathname)||url.pathname.startsWith(translated.pathname)))return;
  e.respondWith((async () => {
    const c=await caches.open(cacheName);
    try {
      const response=await fetch(e.request);
      if(response.ok)await c.put(e.request,response.clone());
      return response;
    } catch(error) {
      const saved=await c.match(e.request);
      if(saved)return saved;
      if(e.request.mode==='navigate' && url.pathname===scope.pathname)return (await c.match(new URL('index.html',scope))) || Response.error();
      return Response.error();
    }
  })());
});'''

RETRO_BASE=lines('''
Welcome to Retroban!|欢迎来到 Retroban 推箱子！
Click to start|点击开始
Choose a collection|选择关卡集
Type collection name|输入关卡集名称
>Cancel<|>取消<
>OK<|>确定<
How to play|玩法说明
<strong>R</strong>: Restart level.|<strong>R</strong>：重新开始本关。
<strong>U</strong> or <strong>Z</strong>: Undo last step.|<strong>U</strong> 或 <strong>Z</strong>：撤销上一步。
<strong>N</strong> or <strong>.</strong>: Go to next level.|<strong>N</strong> 或 <strong>.</strong>：下一关。
<strong>P</strong> or <strong>,</strong>: Go to previous level.|<strong>P</strong> 或 <strong>,</strong>：上一关。
<strong>C</strong> or click on collection name on the top of the page: Choose level collection.|按 <strong>C</strong> 或点击页面顶部的关卡集名称：选择关卡集。
<strong>A</strong>: Toggle player's animation.|<strong>A</strong>：开启或关闭人物动画。
<strong>S</strong>: Show solution.|<strong>S</strong>：显示解法。
<strong>H</strong> or <strong>?</strong>: Show this help dialog.|<strong>H</strong> 或 <strong>?</strong>：显示此帮助窗口。
Level complete|本关完成
Try again|再试一次
>Settings<|>设置<
Animate player|人物动画
>Sound<|>音效<
>Apply<|>应用<
>Actions<|>操作<
>Show solution<|>显示解法<
>Choose collection<|>选择关卡集<
Do you really want me to show you the solution?|确定要查看解法吗？
>No<|>否<
>Yes<|>是<
Minimalist, retro-styled version of the classic Sokoban game|经典推箱子的简约复古版本
''')
RETRO_HELP={
    'Push the boxes onto the goals to win. The fewer moves, the better.':'把箱子推到目标位置即可过关。步数越少越好。',
    'Use the arrow keys to move the player. On mobile devices tap a field in the direction you want the player to move to.':'用方向键移动人物。在手机或平板上，轻点想前往方向上的格子即可移动。',
    'Finish the level by placing one box on each goal. A box moves only when you push it. You cannot pull a box or push two boxes at once.':'每个目标位置都放上一个箱子，即可过关。箱子只有在你推动时才会移动。你不能拉箱子，也不能一次推两个箱子。',
    'Use an arrow key, or tap a space in the direction you want to move. To push a box, stand behind it and move toward it. The space beyond the box must be clear.':'按方向键，或轻点想前往方向上的格子来移动。要推箱子，先站在箱子后面，再朝箱子走。箱子前方的格子必须是空的。'}

def retro(arm):
    text=skeleton('retroban',arm)
    text=trans(text,RETRO_BASE)
    hits=[]
    for source,dest in RETRO_HELP.items():
        text,n=re.subn(r'\s+'.join(re.escape(word) for word in source.split()),dest,text)
        if n:hits.append(source)
    assert len(hits)==2
    text=app_manifest(text,GAMES/'retroban'/arm)
    return text.replace('src="js/game.js"',f'src="{PUBLIC}retroban/game-zh.js"')

def retro_runtime():
    js=original_ui('retroban','js/game.js')
    return trans(js,lines('''
Minimalist Sokoban Game (use arrow keys or WASD to move)|推箱子（用方向键或 WASD 移动）
Previous level (P or ,)|上一关（P 或 ,）
Reset game (R)|重开本关（R）
Restart level (R)|重开本关（R）
"Menu"|"菜单"
Undo last move (Z or U)|撤销上一步（Z 或 U）
Undo last move (U)|撤销上一步（U）
Next level (N or .)|下一关（N 或 .）
Continue with next level|进入下一关
Congratulations! Mission accomplished with |恭喜过关！共用
 moves: <span class="moves">|步，走法为 <span class="moves">
gameOver ? "OK"|gameOver ? "确定"
register("service-worker.js")|register(new URL("worker.js", location.href))
''')).replace('helpButton.title = "菜单"','helpButton.title = "帮助"').replace('helpButton.setAttribute("aria-label", "菜单")','helpButton.setAttribute("aria-label", "帮助")')

GEM_STATICS=lines('''
<title>Gem Match</title>|<title>宝石消消乐</title>
💎 Gem Match|💎 宝石消消乐
Swap gems, line up three, trigger cascades.|交换宝石，让三颗排成一线，触发连锁消除。
Game statistics|游戏数据
>Score<|>得分<
>Moves<|>剩余步数<
>Best<|>最高分<
Click a gem, then an adjacent one to swap.|先点一颗宝石，再点相邻的一颗进行交换。
>New Board<|>新棋盘<
''')
GEM_MESSAGES=lines('''
Swap adjacent gems to match three or more.|交换相邻宝石，使三颗或更多同色宝石排成一线。
No match — try another swap.|没有消除，请试试其他交换。
Out of moves! Press New Board.|步数用完了！点击“新棋盘”再玩一局。
Nice! Cascades scored points.|不错！连锁消除得分了。
''')

def gem(arm):
    js=trans(read(GAMES/'gem-match'/arm/'game.js'),GEM_MESSAGES)
    write(OUT/'gem-match'/arm/'game-zh.js',js)
    return trans(skeleton('gem-match',arm),GEM_STATICS).replace('src="game.js"',f'src="{PUBLIC}gem-match/{arm}/game-zh.js"')

TILES_BASE=lines('''
Highest score across all board sizes|所有棋盘尺寸的最高分
Points per move|平均每步得分
Active playing time|实际游戏时间
A Hanazar Games experience — Join the numbers and get to the <strong>2048 tile!</strong>|Hanazar Games 出品 · 合并数字，拼出 <strong>2048 方块！</strong>
Undo (Z)|撤销（Z）
>Watch AI<|>观看 AI 演示<
>New Game<|>新游戏<
2048 board. Use arrow keys to move.|2048 棋盘。使用方向键移动。
Keep going|继续游戏
Try again|再试一次
<strong class="important">Note:</strong> Brought to you by|<strong class="important">说明：</strong>本游戏由
. Originally created by|出品，原作者为
 Based on | 本作基于
and conceptually similar to|，玩法理念类似于
— Crafting timeless digital experiences.|· 打造长久耐玩的数字体验。
📅 Daily Best|📅 今日最高分
Best today: 0|今日最高分：0
Current Announcement|当前公告
Reliability &amp; Accessibility|稳定性与无障碍
Faster startup when offline updates stall, reliable cache upgrades and recovery from server outages, accurate daily scores and save exports, clearer storage errors, and improved keyboard and panel accessibility. Sound, music and animations remain off.|改进了离线更新停滞时的启动速度、缓存升级和服务中断后的恢复。每日得分与存档导出更准确，存储错误提示更清晰，键盘和面板更易使用。音效、音乐和动画仍为关闭状态。
History Announcements|历史公告
Gameplay &amp; UI Fixes|玩法与界面修复
added reliable Undo and saves, responsive boards, clearer themes, accessible controls, correct daily scores and final-game stats. Sound, music and animations remained off.|改善了撤销和存档、棋盘自适应布局、主题可读性和控件无障碍，修正了每日得分与终局统计。音效、音乐和动画仍为关闭状态。
removed animations, sound, music, haptics, particles, popups and splash delay for stable gameplay.|为保持游戏稳定，移除了动画、音效、音乐、触觉反馈、粒子效果、弹窗和启动画面延时。
locked grid and tile layers to the same board origin, hardened dynamic sizing, and prevented tiles from drifting outside the play area.|统一了网格和方块图层的起点，改进了动态尺寸调整，避免方块移出游戏区域。
fixed oversized tiles, broken dynamic grid sizing, stale grid scripts, and board alignment across 3x3, 4x4, and 5x5 modes.|修复了方块过大、网格尺寸不随窗口调整、脚本未更新，以及三种棋盘尺寸下的对齐问题。
fixed timer startup errors, extension-protocol service worker crashes, stale cached scripts, and mobile meta warnings.|修复了计时器启动错误、浏览器扩展协议下的离线服务崩溃、脚本缓存过期和移动端页面配置警告。
improved music and sound sync, mobile control fit, leaderboard readability, panel closing reliability, and offline resource handling.|改善了音乐与音效的同步、移动端控件布局、排行榜可读性、面板关闭和离线资源处理。
fixed startup, AI shortcuts, grid sizing, save data reset, offline caching, and panel reliability across the newest feature set.|修复了启动、AI 快捷键、网格尺寸、存档重置、离线缓存和面板稳定性方面的问题。
introduced achievements, stats, leaderboard, daily challenge, AI watch mode, music, emoji tiles, PWA support, and expanded controls.|新增了成就、统计、排行榜、每日挑战、AI 演示、音乐、表情方块、可安装的网页应用以及更多操作选项。
Built with 💜 by Hanazar Games|Hanazar Games 用 💜 制作
🌙 Theme|🌙 主题
😀 Emoji|😀 表情方块
📋 Share|📋 分享
🏅 Achievements|🏅 成就
📈 Stats|📈 统计
🏆 Top 10|🏆 前十名
💾 Export|💾 导出
📂 Import|📂 导入
🗑 Reset|🗑 重置
Toggle theme|切换主题
Toggle emoji tiles|切换表情方块
Copy score to clipboard|复制分数
View achievements|查看成就
View lifetime stats|查看累计统计
View top scores|查看最高分排名
Export save data|导出存档
Import save data|导入存档
Reset all saved data|重置全部存档
Lifetime statistics|累计统计
Top ten scores|前十名得分
Close achievements panel|关闭成就面板
This game needs JavaScript enabled.|请启用 JavaScript 以运行此游戏。
''')
TILE_RULES={
    'Use your <strong>arrow keys</strong> or <strong>swipe the board</strong> to move the tiles. When two tiles with the same number touch, they <strong>merge into one!</strong>':'用<strong>方向键</strong>或在棋盘上<strong>滑动</strong>来移动方块。两个数字相同的方块相碰时，就会<strong>合并成一个！</strong>',
    'Press an <strong>arrow key</strong> or <strong>swipe</strong> to slide all tiles in that direction. Two equal tiles sliding together merge into their sum. For example, slide two adjacent <strong>2</strong> tiles left to make a <strong>4</strong>. Keep merging until you reach 2048.':'按<strong>方向键</strong>或<strong>滑动</strong>，让所有方块向同一方向移动。两个数字相同的方块滑到一起，会合并成它们的和。例如，将两个相邻的 <strong>2</strong> 向左滑动，就能合成一个 <strong>4</strong>。继续合并，直到得到 2048。'}

def tiles(arm):
    # The product title contains the same vertical bar used by the translation table.
    text=skeleton('2048',arm).replace('2048 Original | Hanazar Products','2048 · Hanazar')
    text=trans(text,TILES_BASE)
    hits=[k for k in TILE_RULES if k in text]
    assert len(hits)==1
    text=text.replace('How to play:','玩法：').replace(hits[0],TILE_RULES[hits[0]])
    for en,zh in [('Move','移动'),('Undo','撤销'),('Restart','重开'),('AI Mode','AI 演示'),('New Game','新游戏')]:
        text=text.replace('</span> '+en,'</span> '+zh)
    text=text.replace('src="js/bootstrap.js?v=2.8.0"',f'src="{PUBLIC}2048/bootstrap-zh.js"')
    labels=dict(score='得分',best='总最高分',moves='步数',efficiency='每步得分',timer='游戏时间')
    css=''.join(f'.{k}-container::before{{content:"{v}";}}' for k,v in labels.items())+'.best-moves-container::before{content:"通关步数";}'
    return app_manifest(text,GAMES/'2048'/arm).replace('</head>','<style>'+css+'</style></head>')

def tiles_runtime():
    dest=OUT/'2048'
    bootstrap=original_ui('2048','js/bootstrap.js')
    bootstrap=bootstrap.replace("register('sw.js?v=2.8.0'","register(new URL('worker.js',location.href)")
    bootstrap=bootstrap.replace("'Loading game…'","'加载游戏中…'").replace('The game could not load. Reconnect and reload the page.','无法加载游戏。请检查网络后重新加载页面。').replace('Offline play is unavailable. Online play still works.','目前无法离线游玩，可以继续在线游玩。')
    bootstrap=bootstrap.replace("script.src = 'js/' + name + '.js?v=2.8.0';",f"script.src = ['game_ui','html_actuator','achievements','ai_player'].includes(name) ? '{PUBLIC}2048/' + name + '-zh.js' : 'js/' + name + '.js?v=2.8.0';")
    write(dest/'bootstrap-zh.js',bootstrap)
    dct={
        'html_actuator':{'Best today: ':'今日最高分：','Undo (Z)':'撤销（Z）','Undo':'撤销','You reached 2048!':'你拼出了 2048！','Game over':'游戏结束','📊 Game Stats':'📊 本局统计','Max Tile':'最大方块','Merges':'合并次数','Best Merge':'最大合并值','Pts/Move':'每步得分','📈 Lifetime Stats':'📈 累计统计','Finished Games':'已完成局数','Total Score':'总得分','Avg Score':'平均得分','Highest Score':'最高分','Highest Tile':'最大方块','2048 Wins':'通关次数','Win Rate':'胜率','Total Merges':'总合并次数','🏆 Top 10 Scores':'🏆 得分前十名','No games recorded yet. Play your first!':'暂无对局记录，来玩第一局吧！','Score':'得分','Max':'最大方块','Moves':'步数','Unassisted':'无辅助','AI / Undo':'AI／撤销','Close stats panel':'关闭统计面板','Close leaderboard panel':'关闭排行榜'},
        'game_ui':{'☀ Light theme':'☀ 浅色主题','☾ Dark theme':'☾ 深色主题','123 Numbers':'123 数字方块','😀 Emoji':'😀 表情方块','Score':'得分','Save data':'存档','Finish this game and start a new one?':'结束本局，开始新游戏吗？','Reset this game\'s saved scores, progress, achievements and settings? This cannot be undone.':'重置本游戏保存的分数、进度、成就和设置吗？此操作无法撤销。','Paste a Hanazar 2048 export. Import replaces this game\'s saved data.':'请粘贴导出的 Hanazar 2048 存档。导入将替换现有存档。','Finish this game and start a ':'结束本局，并开始一个 ',' board?':' 的棋盘吗？',' unlocked':' 项已解锁',' · Locked':' · 未解锁',' copied.':'已复制。','Browser storage is unavailable. Progress is kept for this tab only.':'浏览器存储不可用，进度仅保留在本标签页中。'},
        'achievements':dict(lines("First Blood|首次合并\nCenturion|百夫长\nKilobyte|千字节\nVictory|胜利\nBeyond|超越\nSpeedrunner|竞速达人\nPurist|独立通关\nMarathon|马拉松\nPerform your first merge|第一次合并方块\nCreate a 128 tile|合成一个 128 方块\nCreate a 1024 tile|合成一个 1024 方块\nCreate the legendary 2048 tile|合成传说中的 2048 方块\nCreate a 4096 tile|合成一个 4096 方块\nReach 2048 within 1000 moves without AI|不使用 AI，在 1000 步内拼出 2048\nReach 2048 without Undo or AI|不使用撤销和 AI，拼出 2048\nSurvive 500+ moves in a single game|单局坚持至少 500 步")),
        'ai_player':{'Watch AI':'观看 AI 演示','Stop AI':'停止 AI 演示'}}
    for name,words in dct.items():
        code=original_ui('2048','js/'+name+'.js')
        for en,zh in words.items():
            for l,r in [('"','"'),("'","'"),('>','<')]:
                code=code.replace(l+en+r,l+zh+r)
        if name=='game_ui':
            code=trans(code,[
                ('"Copy " + label.toLowerCase() + ":"','"请复制" + label + "："'),
                ('"Use the copy dialog to save " + label.toLowerCase() + "."','"请在复制窗口中保存" + label + "。"'),
                ('Invalid JSON. Paste the complete exported save.','JSON 格式无效。请粘贴完整的导出存档。'),
                ('Hanazar 2048 — Score: ','Hanazar 2048 · 得分：'),(' | Board: ',' · 棋盘：'),
                (' | Moves: ',' · 步数：'),(' | Time: ',' · 用时：'),(' | Play at ',' · 游戏地址：')])
        if name=='html_actuator':
            code=trans(code,[('>Best Efficiency<','>最高每步得分<'),('>Total Time<','>总用时<'),
                (' pts/move</strong>', ' 分／步</strong>'),('Games are recorded when they end or you start a new game.','当本局结束或开始新游戏时，会记录本局成绩。')])
        write(dest/(name+'-zh.js'),code)

def main():
    write(OUT/'worker-common.js',WORKER+'\n')
    write(OUT/'retroban'/'game-zh.js',retro_runtime())
    tiles_runtime()
    for arm in 'AB':
        for slug in ('water-sort','gem-match','2048','retroban'):
            if slug=='water-sort':
                text=skeleton(slug,arm).replace('<script src="i18n.js">','<script>gameTabStorage.setItem("wg_lang","zh");</script>\n<script src="i18n.js">')
            else:text={'gem-match':gem,'retroban':retro,'2048':tiles}[slug](arm)
            write(OUT/slug/arm/'index.html',text)
            if slug in ('retroban','2048'):
                write(OUT/slug/arm/'worker.js',"importScripts('../../worker-common.js');\n")
if __name__=='__main__':main()
