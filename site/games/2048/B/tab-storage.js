// Fresh tab = fresh participant session. Both versions use exactly the same adapter.
(() => {
  const prefix = "mini-game|" + new URL(".", location.href).pathname + "|";
  window.gameTabStorage = {
    getItem(key) { return sessionStorage.getItem(prefix + key); },
    setItem(key, value) { sessionStorage.setItem(prefix + key, value); },
    removeItem(key) { sessionStorage.removeItem(prefix + key); }
  };
})();
