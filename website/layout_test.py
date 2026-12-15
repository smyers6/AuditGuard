"""Check responsive surfaces, local preview metadata and rendering cadence."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv("CHROME_PATH") or None)
    page=browser.new_page(viewport={"width":1440,"height":900})
    page.goto(Path("AuditGuard.html").resolve().as_uri())
    page.wait_for_selector("header",timeout=60000)
    page.wait_for_timeout(1100)
    assert page.locator('meta[property="og:image"]').get_attribute("content").startswith("https://")
    page.keyboard.press('Tab')
    assert page.evaluate('getComputedStyle(document.activeElement).outlineStyle')!='none'
    for expected in ["-10,000", "2,000"]:
        assert expected in page.inner_text("#income").replace("$", "")
        page.click("#income")
        assert expected in page.inner_text(".traceTotal").replace("$", "")
        if expected.startswith("-"):
            page.locator("details.trace").filter(has_text="C01-03").first.locator("summary").click()
            page.get_by_role("button", name="C01-03").first.click()
            assert "FICT-DOC-C01-03" in page.inner_text(".source")
        page.keyboard.press("Escape")
        page.click(".toggle")
    assert page.evaluate("books.length") == 0
    def layout():
        assert page.evaluate("""()=>document.documentElement.scrollWidth<=innerWidth &&
          ![...document.querySelectorAll('*')].some(e=>e.clientWidth>0 && ['scroll','auto'].includes(getComputedStyle(e).overflowX) && e.scrollWidth>e.clientWidth+1 && !['INPUT','SELECT'].includes(e.tagName))""")
    def measure(code):
        return page.evaluate("""async code=>new Promise(resolve=>{
          const samples=[]
          function frame(now){
           if(!samples.length){
            if(code==='impact') toggleImpact()
            else showStage(code)
           }
           samples.push(now)
           const duration=now-samples[0]
           if(duration<500)requestAnimationFrame(frame)
           else resolve(Math.round(1000*(samples.length-1)/duration))
          }
          requestAnimationFrame(frame)
        })""",code)
    for w in [1440,390,320]:
        page.set_viewport_size({"width":w,"height":900})
        page.wait_for_timeout(400)
        layout()
        print(w,[measure(i) for i in [1,2,3,4,0,'impact']])
        layout()
    page.emulate_media(reduced_motion='reduce')
    page.evaluate('render()')
    assert page.evaluate('reduce()')
    page.evaluate('sample(0)')
    for name,count in [("Needs review",3),("Matched",2),("All",5)]:
        page.locator(".filters button").filter(has_text=name).click()
        page.wait_for_function("n=>document.querySelectorAll('.workspace tbody tr').length===n",arg=count)
    for w in [1440,1280,1024,768,390,320]:
        page.set_viewport_size({"width":w,"height":850})
        for section in page.evaluate('nav'):
            page.evaluate('s=>go(s)',section)
            page.wait_for_timeout(55)
            layout()
        print('All sections passed',w)
    browser.close()
