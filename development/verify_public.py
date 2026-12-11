"""Read-only browser verification of the deployed game paths. No participant sessions."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit

import verify_games as qa
from playwright.sync_api import sync_playwright

BASE = "https://magnetic0flux.github.io/c161-arcade-playtest/"
GAME_TESTS = {"water-sort":qa.water,"gem-match":qa.gem,"2048":qa.tiles,"retroban":qa.retro}
PROJECT_FILES = qa.SITE / "games"
REPORT = qa.OUT / "public-checks.json"


def wait_cache(page, url):
    page.wait_for_function("""()=>navigator.serviceWorker.getRegistration().then(r=>
        r && r.active && r.active.state === 'activated')""",timeout=45000)
    info = page.evaluate("""async ()=>{const r=await navigator.serviceWorker.ready;
        const names=(await caches.keys()).filter(n=>n.includes(r.scope));
        const keys=names.length ? await (await caches.open(names[0])).keys() : [];
        return {scope:r.scope,worker:r.active.scriptURL,cache_names:names,
                cached_entries:keys.length,foreign_entries:keys.map(k=>k.url).filter(u=>!u.startsWith(r.scope))};}""")
    assert info["scope"] == url and len(info["cache_names"])==1 and not info["foreign_entries"], info
    assert info["cached_entries"]>=5, info
    return info


def verify_pair_caches(browser,slug):
    ctx=browser.new_context(viewport={"width":1100,"height":840})
    try:
        pages=[]
        for letter in "AB":
            url=f"{BASE}games/{slug}/{letter}/"
            page=ctx.new_page()
            page.goto(url)
            wait_cache(page,url)
            pages.append(page)
        found = pages[0].evaluate("""async()=>({scopes:(await navigator.serviceWorker.getRegistrations()).map(r=>r.scope).sort(),names:(await caches.keys()).sort()})""")
        assert len(found["scopes"]) == len(found["names"]) == 2,found
        # Recheck A after B installs: both scoped caches and registrations coexist.
        for page in pages:
            wait_cache(page,page.url.split("#")[0])
        return found
    finally:
        ctx.close()


def run():
    parser=argparse.ArgumentParser()
    parser.add_argument("--browser",default=r"C:\Program Files\Google\Chrome\Application\chrome.exe")
    args=parser.parse_args()
    qa.OUT=qa.OUT/"public"
    qa.OUT.mkdir(exist_ok=True)
    report=dict(started_utc=datetime.now(timezone.utc).isoformat(),base_url=BASE,games={},cache_coexistence={})
    try:
        with sync_playwright() as playwright:
            browser=playwright.chromium.launch(executable_path=args.browser,headless=True)
            report["browser"]=browser.version
            entry=browser.new_context()
            homepage=entry.new_page()
            home_result=homepage.goto(BASE)
            assert home_result.ok
            report["project_root"]=dict(url=homepage.url,status=home_result.status)
            entry.close()
            for slug,play in GAME_TESTS.items():
                for letter in "AB":
                    url=f"{BASE}games/{slug}/{letter}/"
                    ctx=browser.new_context(locale="en-US",viewport={"width":1100,"height":840},reduced_motion="reduce")
                    page=ctx.new_page()
                    page.set_default_timeout(18000)
                    errors=[]; bad=[]; outside=[]; failures=[]; aborted=[]; loaded=set()
                    ctx.on("request",lambda req:loaded.add(req.url) if req.url.startswith("https:") else None)
                    ctx.on("response",lambda resp:bad.append([resp.status,resp.url]) if resp.status>=400 else None)
                    ctx.on("requestfailed",lambda req:(aborted if "ERR_ABORTED" in (req.failure or "") else failures).append([req.url,req.failure]))
                    page.on("pageerror",lambda err:errors.append(str(err)))
                    try:
                        response=page.goto(url)
                        assert response.ok
                        body=response.body()
                        deployed_hash=hashlib.sha256(body.replace(b"\r\n",b"\n")).hexdigest()
                        local=(PROJECT_FILES/slug/letter/"index.html").read_bytes().replace(b"\r\n",b"\n")
                        assert deployed_hash==hashlib.sha256(local).hexdigest(), "Local/deployed game HTML differ"
                        details=play(page,letter)
                        cache=wait_cache(page,url) if slug in ("2048","retroban") else None
                        for asset in loaded:
                            if not asset.startswith(url):
                                outside.append(asset)
                        assert not errors and not bad and not outside and not failures,(errors,bad,outside,failures)
                        report["games"][f"{slug}/{letter}"]=dict(url=url,normalized_html_sha256=deployed_hash,details=details,
                            service_worker=cache,loaded_paths=len(loaded),script_errors=errors,http_errors=bad,failed_requests=failures,
                            navigation_cancelled_requests=aborted,outside_mount=outside)
                        print("PASS public",slug,letter,flush=True)
                    except Exception:
                        print("FAILED public",slug,letter,errors,bad,failures,outside,flush=True)
                        page.screenshot(path=str(qa.OUT/f"debug-{slug}-{letter}.png"))
                        raise
                    finally:
                        ctx.close()
                if slug in ("2048","retroban"):
                    report["cache_coexistence"][slug]=verify_pair_caches(browser,slug)
            browser.close()
    finally:
        report["finished_utc"]=datetime.now(timezone.utc).isoformat()
        REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")


if __name__=="__main__":
    run()
