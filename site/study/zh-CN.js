"use strict";

(() => {
  const gameNames = { "Water Sort": "水排序（Water Sort）", "Gem Match": "宝石消除（Gem Match）",
    "2048": "2048", "Retroban": "推箱子（Retroban）" };
  const copy = new Map([
    ["Mini-game playtest", "小游戏试玩"],
    ["Loading your playtest…", "正在加载你的试玩页面……"],
    ["This playtest needs JavaScript. Enable it in your browser, then reload this page.", "本次试玩需要 JavaScript。请在浏览器中启用后刷新页面。"],
    ["Playtest P04", "P04 小游戏试玩"],
    ["Open your playtest · P04", "打开你的试玩页面 · P04"],
    ["Participant P04", "参与者 P04"],
    ["Enter your participant code", "输入参与者编号"],
    ["Use the code from your invitation to open your assigned play order.", "请输入邀请中给你的编号，查看分配给你的试玩顺序。"],
    ["Participant code", "参与者编号"],
    ["Open my playtest", "打开我的试玩页面"],
    ["Start the local playtest first", "请先启动本地试玩"],
    ["Use the launcher in the extracted folder, then enter your participant code in the browser page it opens.", "请打开解压后文件夹里的启动器，再在弹出的浏览器页面输入参与者编号。"],
    ["Your mini-game playtest", "你的小游戏试玩"],
    ["You will play four short games, two versions of each, in the order shown. Please use a computer with a keyboard, the same browser for both versions, and your own impressions. Allow roughly 30–45 minutes, with breaks between versions.", "你会按页面给出的顺序试玩四款小游戏，每款两个版本。请使用带键盘的电脑，在同一浏览器中试玩两个版本，并根据自己的感受作答。预计需要 30–45 分钟，两个版本之间可以休息。"],
    ["Each game opens in its own tab. Return here after playing and rate it before opening the next version. Your code is", "每个游戏都会在新标签页打开。玩完后回到这里评分，再打开下一个版本。你的编号是"],
    ["Your code is", "你的编号是"],
    [". Your name is not entered into this site. The student organizer will separately list participant names in the private course form.", "。本站不填写姓名。负责组织的同学会另行在课程的非公开表单中填写参与者姓名。"],
    ["I am someone other than the submitting student and I have never played either of the two study versions of any of these four games.", "我不是提交这份作业的学生，并且在这四款游戏中，我从未玩过本次研究使用的任何一个版本。"],
    ["I agree to take part and share my ratings with the student for this course project.", "我同意参加试玩，并将我的评分提供给这位同学用于本次课程项目。"],
    ["Start my assigned order", "按分配的顺序开始试玩"],
    ["If either statement does not apply, close this page and tell the organizer privately. You may stop at any time.", "如果以上任意一项不适用于你，请关闭此页，并私下告知组织者。你可以随时停止试玩。"],
    ["Playtests recorded", "已记录的试玩进度"],
    ["Try at least 5 deliberate pours, or finish the first level if that comes first. Select a source tube and then a destination. Count each attempted pour once.", "请尝试倒水至少 5 次。如果先完成第一关，就可以停止。先选要倒出水的试管，再选要把水倒入的试管。每次有意尝试倒水都算 1 次。"],
    ["Play one full round until the game ends, or stop at 12 minutes of active game time, whichever comes first. Count each attempted swap once. At the end, note the number of moves remaining if shown. Exclude any time away from the game.", "请玩一整局，到这局结束或实际游玩满 12 分钟时停止，以先到的为准。每尝试交换一次宝石就算 1 次。结束时，如果画面显示剩余步数，请记下。离开游戏的时间不计入这 12 分钟。"],
    ["Try at least 8 directional slides, or stop at the first win or game-over screen. Count each intentional arrow-key press or swipe once.", "请尝试向任意方向滑动至少 8 次。如果先看到获胜或游戏结束画面，就可以停止。每有意按一次方向键或滑动一次都算 1 次。"],
    ["Click to start. Before your first move, open the game’s own Help with H or ?, read it, then close it. Try at least 8 deliberate movement steps, or complete the first level if that comes first. Count each intentional step once.", "点击开始。第一次移动前，请按 H 或 ? 打开游戏自带的帮助，读完再关闭。请尝试移动至少 8 步。如果先完成第一关，就可以停止。每有意尝试移动一步都算 1 次。"],
    ["After playing, close the game tab and return here to record your own experience.", "玩完后请关闭游戏标签页，回到这里记录自己的体验。"],
    ["Open game", "打开游戏"],
    ["Open a fresh game tab", "在新标签页重新开始"],
    ["If the game is already open, continue in that tab. Opening again starts a fresh play of this version. Report the play you used for your ratings.", "如果游戏已经打开，请在原标签页继续玩。再次打开会从头试玩这一版。填写时请以你实际据以评分的那次试玩为准。"],
    ["Record this play", "记录本次试玩"],
    ["Why did you end this version?", "你为什么结束了这一版的试玩？"],
    ["Choose one", "请选择一项"],
    ["The round ended", "这局已经结束"],
    ["I played for 12 active minutes", "我实际玩满了 12 分钟"],
    ["I reached the requested number of actions", "我已达到要求的操作次数"],
    ["The first level or game ended earlier", "第一关或游戏已经提前结束"],
    ["How many deliberate game actions did you attempt? An estimate is fine.", "你有意尝试了多少次游戏操作？估计即可。"],
    ["Active minutes spent on this round (estimate)", "这一局实际玩了多少分钟？（估计即可）"],
    ["Moves remaining when you stopped, if displayed", "停止时还剩几步？（如有显示）"],
    ["How engaging was this version?", "这一版有多吸引你？"],
    ["How well did this version function while you played?", "试玩时，这一版运行得怎么样？"],
    ["How willing would you be to keep playing this version?", "你有多愿意继续玩这一版？"],
    ["1 = Not at all engaging · 10 = Extremely engaging", "1 = 完全不吸引我 · 10 = 非常吸引我"],
    ["Think about controls, feedback, and problems you encountered. 1 = Very poorly · 10 = Extremely well", "请考虑操作是否顺手、游戏怎样回应你的操作，以及你遇到的问题。1 = 非常差 · 10 = 非常好"],
    ["1 = Not at all willing · 10 = Extremely willing", "1 = 完全不愿意 · 10 = 非常愿意"],
    ["Choose 1–10", "请选择 1–10 分"],
    ["Did you view the in-game Help before moving?", "你在第一次移动前看过游戏内的帮助吗？"],
    ["Yes", "是"],
    ["No", "否"],
    ["I tried but the Help was unavailable", "我试过，但未能打开帮助"],
    ["Unsure or prefer not to answer", "不确定，或暂不回答"],
    ["Save ratings and continue", "保存评分并继续"],
    ["Could not complete this play?", "未能完成这次试玩？"],
    ["If the game failed or you chose to stop before the requested play, leave its ratings missing. A partial record is useful.", "如果游戏出了故障，或你选择在达到试玩要求前停止，请将这一版的评分留空。部分记录也有用。"],
    ["Reason", "原因"],
    ["Game or controls did not work", "游戏或操作无法正常使用"],
    ["I could not use this game comfortably", "我玩这款游戏时感到不适或有困难"],
    ["I chose to stop this play early", "我选择提前结束这次试玩"],
    ["Leave this version unscored and continue", "这一版不评分，继续下一步"],
    ["Your playtest is recorded", "你的试玩已记录"],
    ["Save or resume", "保存或恢复进度"],
    ["Progress stays in this browser on this computer. Download a CSV when you finish, or at any point if you need to stop.", "进度保存在这台电脑的当前浏览器中。完成后请下载 CSV 文件。如果需要中途停止，也可以随时下载。"],
    ["Download ratings CSV", "下载评分 CSV 文件"],
    ["Save progress backup", "保存进度备份"],
    ["Restore a saved backup", "从备份恢复进度"],
    ["If you changed browser or the local address changed, restore your own progress file. Current completed entries are kept.", "如果换了浏览器，或本地网址发生变化，你可以用自己的进度备份来恢复。当前已完成的记录会保留。"],
    ["Restore your progress backup", "恢复你的进度备份"],
    ["This browser is blocking local storage. Save a progress backup before closing or reloading this page.", "此浏览器已阻止本地存储。关闭或刷新页面前，请先保存进度备份。"],
    ["Could not restore local progress", "无法恢复本地进度"],
    ["If you already saved a backup, open the same link in a new browser profile and restore your file. Contact the organizer if needed.", "如果已保存备份，请在新的浏览器用户配置中打开同一链接，再用备份文件恢复。如需帮助，请联系组织者。"],
    ["Choose the backup for P04.", "请选择参与者 P04 的备份文件。"],
    ["The backup does not match your schedule.", "此备份与你分配到的试玩安排不符。"],
    ["The backup is out of sequence.", "备份中的试玩记录顺序不正确。"],
    ["Invalid opening count.", "备份中的打开次数无效。"],
    ["Invalid play order.", "备份中的试玩顺序无效。"],
    ["Invalid recorded ratings or play details.", "备份中的评分或试玩详情无效。"],
    ["Invalid recording time.", "备份中的记录时间无效。"],
    ["Select a playtest progress JSON file.", "请选择 JSON 格式的试玩进度备份文件。"],
    ["This backup would replace an existing result. The current recording is still here.", "此备份会覆盖已有结果。你当前的记录仍已保留。"],
    ["This backup predates your current game opening.", "此备份早于你这次打开游戏的时间。"],
    ["Finish the round or play 12 active minutes. If you stopped earlier, use the unscored option below.", "请玩到本局结束或实际玩满 12 分钟。如果提前停止，请选择下方的不评分选项。"],
    ["Complete the requested actions, record an earlier ending, or use the unscored option below.", "请完成要求的操作次数，或记录第一关或游戏提前结束的情况。也可以选择下方的不评分选项。"],
  ]);

  function message(source) {
    if (copy.has(source)) return copy.get(source);
    let match = /^Play ([1-8]) of 8 · (First|Second) version of this game$/.exec(source);
    if (match) return `第 ${match[1]} 次试玩，共 8 次 · 这是你试玩这款游戏的第${match[2] === "First" ? "一" : "二"}个版本`;

    match = /^(Water Sort|Gem Match|2048|Retroban) · Version ([AB])$/.exec(source);
    if (match) return `${gameNames[match[1]]} · ${match[2]} 版`;

    match = /^Thinking back to 2048 version ([AB]), did you read the game’s own instructions\?$/.exec(source);
    if (match) return `回想一下，你玩 2048 的 ${match[1]} 版时，读过游戏自带的玩法说明吗？`;

    match = /^You rated ([0-8]) of 8 versions\. (The remaining versions are marked missing\. )?Download your ratings CSV and send the file privately to the student who invited you\. They will ask for your full name separately\.$/.exec(source);
    if (match) {
      const missing = match[2] ? "其余版本已记为缺失。" : "";
      return `共 8 个版本，你为其中 ${match[1]} 个打了分。${missing}请下载评分 CSV 文件，私下发给邀请你的同学。对方会另行向你询问全名。`;
    }

    if (/^(?:Unexpected end of JSON input|Unexpected .+ in JSON at position \d+|Unexpected token .+ is not valid JSON|(?:Expected|Bad|Unterminated|Unescaped|Unexpected) .+ in JSON at position \d+ \(line \d+ column \d+\)|JSON\.parse: .+)$/.test(source)) {
      return "无法读取备份的 JSON 内容。请确认选择的是已保存的试玩进度备份文件。";
    }
    return source;
  }

  function text(value) {
    if (typeof value !== "string" || !value.trim()) return value;
    const core = value.trim();
    const result = message(core);
    if (result === core) return value;
    const index = value.indexOf(core);
    return value.slice(0, index) + result + value.slice(index + core.length);
  }

  function translate(root) {
    if (!root) return;
    const document = root.nodeType === Node.DOCUMENT_NODE ? root : root.ownerDocument;
    if (!document || !document.defaultView) return;
    const address = new URL(document.URL);
    const code = (address.searchParams.get("p") || "").toUpperCase();
    if (code !== "P04" && (code || !/\/study\/P04\.html$/i.test(address.pathname))) return;
    const excluded = "script,style,template,textarea,code,pre,kbd,samp,[contenteditable]:not([contenteditable='false'])";

    function visit(node) {
      if (node.nodeType === Node.ELEMENT_NODE) {
        if (node.closest(excluded)) return;
        for (const name of ["aria-label", "title", "placeholder"]) {
          if (!node.hasAttribute(name)) continue;
          const current = node.getAttribute(name);
          const translated = text(current);
          if (translated !== current) node.setAttribute(name, translated);
        }
      } else if (node.nodeType === Node.TEXT_NODE) {
        if (node.parentElement?.closest(excluded) || node.parentElement?.closest("option:not([value])")) return;
        const translated = text(node.data);
        if (translated !== node.data) node.data = translated;
        return;
      }
      for (const child of node.childNodes) visit(child);
    }
    visit(root);
  }

  window.playtestZh = { text, translate };
})();
