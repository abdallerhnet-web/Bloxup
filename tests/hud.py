"""HUD overlap test: mission text (#msg) must sit below the top HUD (#h), at several viewports and text zooms. Real index.html, stubbed Phaser. Proves layout numbers, not how it looks on every phone."""
import os
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));STUB=open(os.path.join(ROOT,'tests','phaser-stub.js')).read()
URL='file://'+os.path.join(ROOT,'index.html');res=[];errs=[]
def check(n,ok,d=''):res.append(bool(ok));print(('PASS ' if ok else 'FAIL ')+n+(' -> '+str(d) if d and not ok else ''),flush=True)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    for name,w,h,zoom in [('portrait 390x844',390,844,1),('portrait 360x740',360,740,1),('portrait 390x844 zoom1.5',390,844,1.5),('portrait 360x740 zoom1.8',360,740,1.8),('landscape 844x390',844,390,1),('landscape 740x340 zoom1.4',740,340,1.4)]:
        pg=b.new_context(viewport={'width':w,'height':h},has_touch=True,is_mobile=True).new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.route('**/*',lambda r:r.fulfill(body=STUB,content_type='application/javascript') if 'phaser' in r.request.url else (r.continue_() if r.request.url.startswith('file:') else r.abort()))
        pg.goto(URL);pg.wait_for_timeout(400)
        if zoom!=1:pg.add_style_tag(content=f'#h,#msg{{zoom:{zoom}}}')
        pg.locator('#m button',has_text='PLAY STORY').first.click();pg.wait_for_timeout(100);pg.locator('#m button',has_text='START PLAYING').click();pg.wait_for_timeout(100)
        pg.locator('g.nd[data-i="0"]').first.click(force=True);pg.wait_for_timeout(100)
        pg.locator('#m button',has_text='START').first.click();pg.evaluate('__tick(10,16)')
        r=pg.evaluate("(()=>{const h=$('#h').getBoundingClientRect(),m=$('#msg').getBoundingClientRect();return {hb:h.bottom,mt:m.top,txt:$('#msg').textContent}})()")
        check(f'{name}: mission text starts below the HUD',r['mt']>=r['hb']-0.5,r)
        pg.screenshot(path=f'/tmp/hud_{w}x{h}_{zoom}.png')
    check('no JS errors',not errs,errs)
print(f'{sum(res)}/{len(res)} passed');raise SystemExit(0 if all(res) else 1)
