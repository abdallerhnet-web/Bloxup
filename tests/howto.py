"""How-to-play screen tests: real index.html, stubbed Phaser. Proves the screen opens, shows the right controls, goes back, and the menu buttons do not overlap. Not how it looks on every phone."""
import os
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));STUB=open(os.path.join(ROOT,'tests','phaser-stub.js')).read()
URL='file://'+os.path.join(ROOT,'index.html');res=[];errs=[]
def check(n,ok,d=''):res.append(bool(ok));print(('PASS ' if ok else 'FAIL ')+n+(' -> '+str(d) if d and not ok else ''),flush=True)
def page(b,w,h,mobile):
    kw=dict(viewport={'width':w,'height':h},has_touch=True,is_mobile=True) if mobile else dict(viewport={'width':w,'height':h})
    pg=b.new_context(**kw).new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.route('**/*',lambda r:r.fulfill(body=STUB,content_type='application/javascript') if 'phaser' in r.request.url else (r.continue_() if r.request.url.startswith('file:') else r.abort()))
    pg.goto(URL);pg.wait_for_timeout(400);return pg
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    for name,w,h in [('portrait 390x844',390,844),('landscape 844x390',844,390),('short 740x190',740,190)]:
        pg=page(b,w,h,True)
        q=pg.locator('#m [data-a=how]');g=pg.locator('#m .gear[data-a=set]')
        check(f'{name}: ? button is on the menu',q.count()==1)
        a=q.bounding_box();c=g.bounding_box()
        check(f'{name}: ? and gear do not overlap and are on screen',a['x']+a['width']<=c['x']+0.5 and a['x']>=0 and c['x']+c['width']<=w+0.5,(a,c))
        pg.screenshot(path=f'/tmp/how_menu_{w}x{h}.png')
    pg=page(b,390,844,True);pg.locator('#m [data-a=how]').tap()
    t=pg.inner_text('#m');check('touch: screen shows HOW TO PLAY',('HOW TO PLAY' in t));check('touch: shows touch controls',('TOUCH CONTROLS' in t and 'Left stick' in t and 'Space' not in t),t[:200])
    pg.screenshot(path='/tmp/how_touch.png');pg.locator('#m button',has_text='Back').click();check('touch: Back returns to menu',pg.locator('#m [data-a=story]').count()==1)
    pg=page(b,1280,720,False);pg.locator('#m [data-a=how]').click();t=pg.inner_text('#m')
    check('desktop: shows keyboard controls',('DESKTOP CONTROLS' in t and 'Left click' in t and 'Left stick' not in t),t[:200]);pg.screenshot(path='/tmp/how_desktop.png')
    pg.locator('#m button',has_text='Back').click();check('desktop: Back returns to menu',pg.locator('#m [data-a=story]').count()==1)
    # from pause
    pg.locator('#m button',has_text='HUSH SURVIVAL').click();pg.locator('#m button',has_text='START').click();pg.evaluate('__tick(5,16)')
    pg.keyboard.press('Escape');pg.locator('#m button',has_text='HOW TO PLAY').click();check('pause: opens how to play',pg.locator('#m h1',has_text='HOW TO PLAY').count()==1 and pg.evaluate('S.paused')==1)
    pg.locator('#m button',has_text='Back').click();check('pause: Back returns to the pause menu, still paused',pg.locator('#m h1',has_text='PAUSED').count()==1 and pg.evaluate('S.paused')==1)
    pg.locator('#m button',has_text='RESUME').click();check('pause: game resumes',pg.evaluate('!S.paused'))
    # first-run guide
    pg=page(b,390,844,True);pg.locator('#m [data-a=story]').click()
    check('first PLAY STORY tap opens the guide, not the map',pg.locator('#m h1',has_text='HOW TO PLAY').count()==1 and pg.locator('g.nd').count()==0)
    check('guide has a START PLAYING button',pg.locator('#m button',has_text='START PLAYING').count()==1)
    pg.locator('#m button',has_text='START PLAYING').click();check('START PLAYING opens the mission map',pg.locator('g.nd').count()==8)
    pg.evaluate('menu()');pg.locator('#m [data-a=story]').click();check('second PLAY STORY tap goes straight to the map',pg.locator('g.nd').count()==8)
    pg.reload();pg.wait_for_timeout(400);pg.locator('#m [data-a=story]').click();check('after a reload the guide stays dismissed',pg.locator('g.nd').count()==8)
    check('no JS errors',not errs,errs)
print(f'{sum(res)}/{len(res)} passed');raise SystemExit(0 if all(res) else 1)
