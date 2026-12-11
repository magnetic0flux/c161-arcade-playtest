(async function () {
  var status = document.getElementById('ui-status');
  status.textContent = '加载游戏中…';
  var offlineAvailable = false;
  if ('serviceWorker' in navigator && /^https?:$/.test(location.protocol)) {
    var previousController = navigator.serviceWorker.controller;
    navigator.serviceWorker.addEventListener('controllerchange', function () {
      if (previousController && previousController !== navigator.serviceWorker.controller) location.reload();
    });
    var deadline;
    try {
      await Promise.race([navigator.serviceWorker.register(new URL('worker.js',location.href), { updateViaCache: 'none' }).then(function (registration) {
        var worker = registration.installing || registration.waiting || registration.active;
        if (!worker) throw new Error('Offline worker unavailable');
        return new Promise(function (resolve, reject) {
          function check() {
            if (worker.state === 'activated' || worker.state === 'redundant') worker.removeEventListener('statechange', check);
            if (worker.state === 'activated') resolve();
            if (worker.state === 'redundant') reject(new Error('Offline update failed'));
          }
          worker.addEventListener('statechange', check);
          check();
        });
      }), new Promise(function (_, reject) {
        deadline = setTimeout(function () { reject(new Error('Offline update timed out')); }, 4000);
      })]);
      offlineAvailable = true;
      if (previousController && previousController !== navigator.serviceWorker.controller) {
        location.reload();
        return;
      }
    } catch (error) {
      offlineAvailable = !!(navigator.serviceWorker.controller && navigator.serviceWorker.controller.state === 'activated');
    } finally { clearTimeout(deadline); }
  }
  var scripts = ['bind_polyfill', 'classlist_polyfill', 'animframe_polyfill',
    'keyboard_input_manager', 'html_actuator', 'grid', 'tile', 'local_storage_manager',
    'achievements', 'stats_manager', 'daily_challenge', 'grid_sizer', 'ai_player',
    'game_manager', 'game_ui', 'application'];
  try {
    for (var name of scripts) {
      await new Promise(function (resolve, reject) {
        var script = document.createElement('script');
        script.src = ['game_ui','html_actuator','achievements','ai_player'].includes(name) ? '../../../study/games-zh/2048/' + name + '-zh.js' : 'js/' + name + '.js?v=2.8.0';
        script.onload = resolve;
        script.onerror = reject;
        document.body.appendChild(script);
      });
    }
    if (!window.gameManager || !window.gameManager.ui) throw new Error('Game initialization failed');
    if (status.textContent === '加载游戏中…') status.textContent = '';
    if (!offlineAvailable && !status.textContent) window.gameManager.ui.notify('目前无法离线游玩，可以继续在线游玩。');
  } catch (error) {
    status.textContent = '无法加载游戏。请检查网络后重新加载页面。';
  }
})();
