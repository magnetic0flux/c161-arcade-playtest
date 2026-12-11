"""Build eight study pages from four pinned official repositories. Run inside the local checkout."""
from pathlib import Path
from hashlib import sha256
import difflib, json, shutil, struct, subprocess

DEV=Path(__file__).resolve().parent
UP=DEV/"upstream"
SITE=DEV.parent/"site"/"games"
PINS={
    "water":("mashukui/web-games","b718ed3c2b92aea243023a7cd07668481584027f"),
    "gems":("gamelabz/html5-game-match-3","54013e77223fa7a2f426a1c08253382899630f0d"),
    "tiles":("Hanazar-Games/2048-Original","d5623620faa81a7f11dc92fa1dca235a64e96063"),
    "retro":("607011/Retroban","4769498c5a939304983255149391743d5e8b68db"),
}
SPECS={
    "water-sort":("water","A",["water-sort/index.html","i18n.js","LICENSE"]),
    "gem-match":("gems","B",["index.html","game.js","style.css","LICENSE"]),
    "2048":("tiles","B",["index.html","404.html","sw.js","manifest.json","favicon.ico","apple-touch-icon.png","apple-touch-icon-precomposed.png","js","style","meta","LICENSE.txt"]),
    "retroban":("retro","A",["index.html","manifest.json","themes","images","fonts","sounds","js/game.js","puzzles/list.txt","puzzles/xsb-concat","LICENSE"]),
}
STORAGE="""// Fresh tab = fresh participant session. Both versions use exactly the same adapter.
(() => {
  const prefix = "mini-game|" + new URL(".", location.href).pathname + "|";
  window.gameTabStorage = {
    getItem(key) { return sessionStorage.getItem(prefix + key); },
    setItem(key, value) { sessionStorage.setItem(prefix + key, value); },
    removeItem(key) { sessionStorage.removeItem(prefix + key); }
  };
})();
"""
RETRO_SW="""// Scoped offline cache for the mounted game, including level collections actually opened.
const cacheName = 'retroban-local-v1:' + self.registration.scope;
self.addEventListener('install', event => {
  event.waitUntil(caches.open(cacheName).then(cache => cache.addAll([
    './', './index.html', './js/game.js', './themes/default.css', './tab-storage.js', './puzzles/list.txt'
  ])));
});
self.addEventListener('fetch', event => {
  const request = event.request;
  if (request.method !== 'GET' || !request.url.startsWith(self.registration.scope)) return;
  event.respondWith(caches.open(cacheName).then(async cache => {
    try {
      const live = await fetch(request);
      if (live.ok) await cache.put(request, live.clone());
      return live;
    } catch (error) {
      const saved = await cache.match(request);
      if (saved) return saved;
      throw error;
    }
  }));
});
"""
def read(p):return p.read_text(encoding="utf8")
def write(p,s):p.write_text(s,encoding="utf8",newline="\n")
def change(p,old,new,count=1):
    s=read(p);assert s.count(old)==count,(p,old,s.count(old))
    write(p,s.replace(old,new))
def mount(slug,root):
    file=root/"index.html"
    change(file,"<head>","<head>\n  <script src=\"tab-storage.js\"></script>")
    write(root/"tab-storage.js",STORAGE)
    if slug=="water-sort":
        change(file,'src="../i18n.js"','src="i18n.js"')
        change(file,'href="../"','href="https://mashukui.github.io/web-games/"')
        change(file,"localStorage.","gameTabStorage.",read(file).count("localStorage."))
        change(root/"i18n.js","global.localStorage.","global.gameTabStorage.",2)
        change(root/"i18n.js","\n  var GC_SITE = 'https://mashukui.goatcounter.com/count';","\n  var GC_SITE = '';")
    if slug=="gem-match":
        f=root/"game.js";change(f,"localStorage.","gameTabStorage.",2)
    if slug=="2048":
        shutil.copyfile(DEV/"notices"/"Apache-2.0.txt",root/"style"/"fonts"/"LICENSE-Apache-2.0.txt")
        f=root/"js/local_storage_manager.js";change(f,"window.localStorage","window.gameTabStorage",2)
        f=root/"sw.js"
        change(f,"var CACHE_NAME = 'hanazar-2048-v2.8.0';","var CACHE_PREFIX = 'hanazar-2048|' + self.registration.scope + '|';\nvar CACHE_NAME = CACHE_PREFIX + 'v2.8.0';")
        change(f,"name.indexOf('hanazar-2048-')","name.indexOf(CACHE_PREFIX)")
        change(f,"'./index.html',","'./index.html', './tab-storage.js',")
    if slug=="retroban":
        f=root/"js/game.js"
        change(f,'navigator.serviceWorker.register("/service-worker.js")','navigator.serviceWorker.register("service-worker.js")')
        change(f,"localStorage.","gameTabStorage.",read(f).count("localStorage."))
        change(file,'href="sounds/complete.mp3"','href="sounds/completed.mp3"')
        change(file,'url("fonts/C64_Pro_Mono-STYLE.ttf") format("truetype"), ;','url("fonts/C64_Pro_Mono-STYLE.ttf") format("truetype");')
        manifest=root/"manifest.json";m=json.loads(read(manifest));m.update(id="./",start_url="./index.html",scope="./")
        for icon in m.get("icons",[]):icon["src"]=icon["src"].lstrip("/")
        write(manifest,json.dumps(m,indent=2)+"\n")
        write(root/"service-worker.js",RETRO_SW)
def treatment(slug,root):
    f=root/"index.html"
    if slug=="water-sort":
        change(f,".tube.sel { transform: translateY(-10px); border-color: rgba(255,255,255,.6); }",
               ".tube.sel { transform: translateY(-10px); border-color: #ffe173; outline: 4px solid #ffe173; outline-offset: 3px; }")
    if slug=="gem-match":
        change(f,'id="moves">20<','id="moves">30<')
        change(root/"game.js","moves = 20;","moves = 30;")
        change(root/"game.js","movesEl.textContent = '20';","movesEl.textContent = '30';")
    if slug=="2048":
        change(f,"Use your <strong>arrow keys</strong> or <strong>swipe the board</strong> to move the tiles. When two tiles with the same number touch, they <strong>merge into one!</strong>",
               "Press an <strong>arrow key</strong> or <strong>swipe</strong> to slide all tiles in that direction. Two equal tiles sliding together merge into their sum. For example, slide two adjacent <strong>2</strong> tiles left to make a <strong>4</strong>. Keep merging until you reach 2048.")
    if slug=="retroban":
        change(f,"Push the boxes onto the goals to win. The fewer moves, the better.","Finish the level by placing one box on each goal. A box moves only when you push it. You cannot pull a box or push two boxes at once.")
        change(f,"Use the arrow keys to move the player. On mobile devices tap a field in the direction you want the\n                    player to move to.","Use an arrow key, or tap a space in the direction you want to move. To push a box, stand behind it and move toward it. The space beyond the box must be clear.")
def digest(p):return sha256(p.read_bytes()).hexdigest()
def build():
    manifest={}
    for slug,(name,original,files) in SPECS.items():
        repo,pin=PINS[name];src=UP/name
        assert subprocess.check_output(["git","-C",str(src),"rev-parse","HEAD"],text=True).strip()==pin
        if subprocess.check_output(["git","-C",str(src),"status","--porcelain","--untracked-files=no"],text=True).strip():raise RuntimeError("Modified upstream "+repo)
        for variant in "AB":
            root=SITE/slug/variant
            root.mkdir(parents=True,exist_ok=True)
            for rel in files:
                origin=src/rel
                dst=root/("index.html" if rel=="water-sort/index.html" else rel)
                dst.parent.mkdir(parents=True,exist_ok=True)
                if origin.is_dir():shutil.copytree(origin,dst,dirs_exist_ok=True)
                else:shutil.copyfile(origin,dst)
            mount(slug,root)
            if variant!=original:treatment(slug,root)
        orig=SITE/slug/original;mod=SITE/slug/("B" if original=="A" else "A")
        filelist=lambda p:{x.relative_to(p).as_posix():x for x in p.rglob("*") if x.is_file()}
        a=filelist(orig);b=filelist(mod);assert set(a)==set(b)
        changes=[n for n in sorted(a) if digest(a[n])!=digest(b[n])]
        patch="".join("".join(difflib.unified_diff(read(a[n]).splitlines(True),read(b[n]).splitlines(True),fromfile="original/"+n,tofile="modified/"+n,n=2)) for n in changes)
        write(DEV/(slug+".diff"),patch)
        manifest[slug]=dict(repository="https://github.com/"+repo,commit=pin,license="MIT repository license; embedded asset notices retained",files_per_variant=len(a),
                            original=original,modified=mod.name,different_files=changes,pair_treatment_patch_sha256=sha256(patch.encode()).hexdigest())
    write(DEV/"provenance.json",json.dumps(manifest,indent=2)+"\n")
if __name__=="__main__":build()

