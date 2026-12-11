from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
folder=ROOT/"human/invitations"
folder.mkdir(exist_ok=True)
web="https://magnetic0flux.github.io/c161-arcade-playtest/"
for i in range(1,7):
    p=f"P{i:02d}"
    body=f"""Hi! I’m running a UCLA statistics class playtest. Would you like to try two versions of four short games and tell me what you thought? I need players who have never played either study version of any of these four specific games. If you have already played one, please let me know before starting.

Your personal link: {web}?p={p}
Your participant code: {p}

Please use a computer with a keyboard, open your link directly in a browser, and follow the order on the page. Allow around 30–45 minutes. Play and rate each version before opening the next one. You can take a break between versions or stop at any point. If a game doesn’t work, you can mark that version unscored.

At the end, click Download ratings CSV and send me the file privately, along with your full name in a separate message for the instructor’s private course form. Your name is not entered on the playtest page. The ratings stay in your browser until you download and send them.

If the website is unavailable, use the shared offline ZIP: extract it completely, start its launcher, and enter {p}. If you have already started on the website, first download a progress backup and restore it in the offline page.

Thanks for your help!
"""
    if p=="P04":
        body=f"""想请你帮我做个 UCLA 课程小游戏试玩。你的专属中文入口是
{web}?p={p}

如果你以前没玩过这次研究里四款游戏的任一版本，请用带键盘的电脑打开链接，预留约 30–45 分钟，在同一个浏览器里按页面顺序玩四款游戏，每款两个版本。每玩完一个版本，切回评分页，按照自己的体验分别给参与感、操作与反馈、继续玩的意愿打 1–10 分。中途可以休息，遇到无法完成的版本可以在页面标记。

八次评完后，在评分页下载 CSV 文件并私发给我，再另发一条微信告诉我你的全名，供我填写老师的私人课程表单。网站只记录编号 P04。谢谢！
"""
    (folder/(p+".txt")).write_text(body,encoding="utf8")
