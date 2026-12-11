function AchievementsManager(storageManager) {
  this.storageManager = storageManager;
  this.achievements = {
    firstBlood:  { name: '首次合并',  desc: '第一次合并方块',            icon: '💥', unlocked: false },
    centurion:   { name: '百夫长',    desc: '合成一个 128 方块',                   icon: '⚔️', unlocked: false },
    kilobyte:    { name: '千字节',     desc: '合成一个 1024 方块',                  icon: '💾', unlocked: false },
    victory:     { name: '胜利',      desc: '合成传说中的 2048 方块',      icon: '🏆', unlocked: false },
    beyond:      { name: '超越',       desc: '合成一个 4096 方块',                  icon: '🚀', unlocked: false },
    speedrunner: { name: '竞速达人',  desc: '不使用 AI，在 1000 步内拼出 2048', icon: '⚡', unlocked: false },
    purist:      { name: '独立通关',       desc: '不使用撤销和 AI，拼出 2048',        icon: '🧘', unlocked: false },
    marathon:    { name: '马拉松',     desc: '单局坚持至少 500 步', icon: '🏃', unlocked: false }
  };
  this.load();
}

AchievementsManager.prototype.load = function () {
  var data = this.storageManager.getAchievements();
  if (data) {
    for (var key in data) {
      if (this.achievements[key] !== undefined) {
        this.achievements[key].unlocked = !!data[key];
      }
    }
  }
};

AchievementsManager.prototype.save = function () {
  var data = {};
  for (var key in this.achievements) {
    data[key] = this.achievements[key].unlocked;
  }
  this.storageManager.setAchievements(data);
};

AchievementsManager.prototype.getUnlockedCount = function () {
  var count = 0;
  for (var key in this.achievements) {
    if (this.achievements[key].unlocked) count++;
  }
  return count;
};

AchievementsManager.prototype.checkMerge = function (value) {
  var newly = [];
  if (!this.achievements.firstBlood.unlocked) {
    this.achievements.firstBlood.unlocked = true;
    newly.push(this.achievements.firstBlood);
  }
  if (value >= 128 && !this.achievements.centurion.unlocked) {
    this.achievements.centurion.unlocked = true;
    newly.push(this.achievements.centurion);
  }
  if (value >= 1024 && !this.achievements.kilobyte.unlocked) {
    this.achievements.kilobyte.unlocked = true;
    newly.push(this.achievements.kilobyte);
  }
  if (value >= 2048 && !this.achievements.victory.unlocked) {
    this.achievements.victory.unlocked = true;
    newly.push(this.achievements.victory);
  }
  if (value >= 4096 && !this.achievements.beyond.unlocked) {
    this.achievements.beyond.unlocked = true;
    newly.push(this.achievements.beyond);
  }
  if (newly.length > 0) this.save();
  return newly;
};

AchievementsManager.prototype.checkGameEnd = function (won, moves, undoUsed, winMoves, aiUsed) {
  var newly = [];
  if (won && winMoves > 0 && winMoves <= 1000 && !aiUsed && !this.achievements.speedrunner.unlocked) {
    this.achievements.speedrunner.unlocked = true;
    newly.push(this.achievements.speedrunner);
  }
  if (won && !undoUsed && !aiUsed && !this.achievements.purist.unlocked) {
    this.achievements.purist.unlocked = true;
    newly.push(this.achievements.purist);
  }
  if (moves >= 500 && !this.achievements.marathon.unlocked) {
    this.achievements.marathon.unlocked = true;
    newly.push(this.achievements.marathon);
  }
  if (newly.length > 0) this.save();
  return newly;
};
