"""Exercise the actual WebGL viewer and capture three views on a mobile-size viewport."""
import os
import shutil
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

url=sys.argv[1]
out=Path(sys.argv[2])
out.mkdir(exist_ok=True,parents=True)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get("CHROME_BINARY") or shutil.which("google-chrome"),
        args=["--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
    page=browser.new_page(viewport={"width":412,"height":900},ignore_https_errors=True,
                          http_credentials={"username":"studio","password":os.environ.get("STUDIO_TEST_PASSWORD","")})
    errors=[]
    page.on("pageerror",lambda exc: errors.append(str(exc)))
    # CI serves the same pinned Three.js release from its npm installation.
    dependency=os.environ.get("THREE_PACKAGE")
    if dependency:
        prefix="https://cdn.jsdelivr.net/npm/three@0.176.0/"
        def asset(route):
            route.fulfill(path=Path(dependency)/route.request.url.removeprefix(prefix),
                          content_type="text/javascript",headers={"Access-Control-Allow-Origin":"*"})
        page.route(prefix+"**",asset)
    page.goto(url)
    page.get_by_text("En línea",exact=True).wait_for(timeout=60000)
    page.locator("#prompt").fill("Spawn HCF medieval")
    page.locator("#size").fill("64")
    page.locator("#generate").click()
    page.locator("#empty").wait_for(state="hidden",timeout=60000)
    images=[]
    for view in ("orbit","top","front"):
        page.locator("#"+view).click()
        with page.expect_download() as pending:
            page.locator("#snapshot").click()
        target=out/(view+".png")
        pending.value.save_as(target)
        images.append(target.read_bytes())
    assert len(set(images))==3 and all(len(p)>3000 for p in images),"Vistas vacías o idénticas"
    if os.environ.get("STUDIO_TEST_PASSWORD"):
        page.reload()
        page.locator("#empty").wait_for(state="hidden")
        page.on("dialog",lambda dialog:dialog.accept())
        with page.expect_download() as pending:
            page.locator("#download").click()
        pending.value.save_as(out/"preview.schem")
    assert not errors,errors
    browser.close()
