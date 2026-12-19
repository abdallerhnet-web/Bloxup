"""Desktop (mouse + keyboard) tests: real index.html, stubbed Phaser. Proves input logic, not rendering or feel."""
import os
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));STUB=open(os.path.join(ROOT,'tests','phaser-stub.js')).read()
URL='file://'+os.path.join(ROOT,'index.html');res=[];errs=[]
def check(n,ok,d=''):res.append(bool(ok));print(('PASS ' if ok else 'FAIL ')+n+(' -> '+str(d) if d and not ok else ''),flush=True)
INIT="window.__fs=0;Element.prototype.requestFullscreen=function(){window.__fs++;return Promise.resolve()}"
def page(b,mobile=False,pre=''):
    kw=dict(viewport={'width':844,'height':390},has_touch=True,is_mobile=True) if mobile else dict(viewport={'width':1280,'height':720})
    pg=b.new_context(**kw).new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.route('**/*',lambda r:r.fulfill(body=STUB,content_type='application/javascript') if 'phaser' in r.request.url else (r.continue_() if r.request.url.startswith('file://') else r.abort()))
    pg.add_init_script(INIT+';'+pre);pg.goto(URL);pg.wait_for_timeout(400);return pg
T=lambda pg,n,ms=16:pg.evaluate(f'__tick({n},{ms})')
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    pg=page(b);pg.locator('#m button',has_text='HUSH SURVIVAL').click();check('desktop: menu click does not request fullscreen',pg.evaluate('__fs')==0,pg.evaluate('__fs'))
    check('desktop: touch flag is false',pg.evaluate('touch')==False)
    pg.locator('#m button',has_text='START').click();T(pg,5)
    # keyboard
    for key,flag in [('a','left'),('d','right'),('w','up'),('s','down'),(' ','boost'),('g','nade'),('f','shield'),('r','rel')]:
        pg.keyboard.down(key);ok=pg.evaluate(f'K.{flag}==1');pg.keyboard.up(key);check(f'key {key.upper() if key!=" " else "Space"} -> {flag}',ok and pg.evaluate(f'K.{flag}==0'))
    T(pg,30);x0=pg.evaluate('S.p.x');pg.keyboard.down('d');T(pg,60);pg.keyboard.up('d');check('D moves the player right',pg.evaluate('S.p.x')>x0+20,(x0,pg.evaluate('S.p.x')))
    pg.keyboard.down('a');T(pg,120);pg.keyboard.up('a');check('A moves the player left',pg.evaluate('S.p.x')<x0+10)
    y0=pg.evaluate('S.p.y');pg.keyboard.down('w');T(pg,40);pg.keyboard.up('w');check('W flies up',pg.evaluate('S.p.y')<y0-10,(y0,pg.evaluate('S.p.y')))
    T(pg,200);g0=pg.evaluate('S.p.g');pg.keyboard.down('g');T(pg,3);pg.keyboard.up('g');check('G throws a grenade',pg.evaluate('S.p.g')<g0,(g0,pg.evaluate('S.p.g')))
    s0=pg.evaluate('S.p.shields');pg.keyboard.down('f');T(pg,3);pg.keyboard.up('f');check('F uses a shield',pg.evaluate('S.p.shields')<s0 or pg.evaluate('S.p.sh>0'),s0)
    # mouse aim + fire
    pg.mouse.move(900,300);T(pg,2);a1=pg.evaluate('S.p.a');pg.mouse.move(300,100);T(pg,2);a2=pg.evaluate('S.p.a');check('mouse moves the aim',abs(a1-a2)>.05,(a1,a2))
    am0=pg.evaluate('S.p.ammo[S.p.w]');pg.mouse.down();T(pg,20);pg.mouse.up();check('left click fires',pg.evaluate('S.p.ammo[S.p.w]')<am0 and pg.evaluate('mouse.d')==0,(am0,pg.evaluate('S.p.ammo[S.p.w]')))
    pg.keyboard.down('r');T(pg,3);pg.keyboard.up('r');check('R starts a reload',pg.evaluate('S.p.rl>0'))
    # weapons
    w0=pg.evaluate('S.p.w');pg.keyboard.press('3');T(pg,2);check('digit 3 selects weapon 3',pg.evaluate('S.p.w')==2,pg.evaluate('S.p.w'))
    pg.keyboard.press('7');T(pg,2);check('digit 7 selects weapon 7',pg.evaluate('S.p.w')==6)
    pg.keyboard.press('q');T(pg,2);wq=pg.evaluate('S.p.w');check('Q swaps weapon',wq!=6,wq)
    T(pg,40);wq=pg.evaluate('S.p.w');pg.mouse.wheel(0,100);pg.wait_for_timeout(80);T(pg,3);check('scroll wheel swaps weapon',pg.evaluate('S.p.w')!=wq)
    pg.keyboard.press('Escape');check('Esc pauses',pg.evaluate('S.paused')==1)
    pg.keyboard.press('Escape');check('Esc resumes',pg.evaluate('!S.paused'))
    pg.keyboard.press('p');check('P pauses',pg.evaluate('S.paused')==1);pg.keyboard.press('p')
    # fixed-step: same game time at 60 Hz and 144 Hz
    pg.evaluate("S.p.safe=1e9");pg.evaluate('S.clock=0');T(pg,600,16.667);c1=pg.evaluate('S.clock')
    pg.evaluate('S.clock=0');T(pg,1440,6.944);c2=pg.evaluate('S.clock')
    check('fixed step: 10s of frames at 60 Hz and 144 Hz give the same game time',abs(c1-c2)/c1<.02,(c1,c2))
    pg.evaluate('S.clock=0');T(pg,1,500);check('fixed step: a 500 ms hitch is capped to 5 steps',pg.evaluate('S.clock')<=5/60+1e-6,pg.evaluate('S.clock'))
    # touch device keeps fullscreen + controls, mouse switches it off
    pg=page(b,mobile=True);check('mobile: touch flag is true',pg.evaluate('touch')==True)
    pg.locator('#m button',has_text='BOSS RUSH').tap();pg.locator('#m button',has_text='START').tap();T(pg,3)
    check('mobile: fullscreen still requested on tap',pg.evaluate('__fs')>=1,pg.evaluate('__fs'))
    check('mobile: touch controls visible in game',pg.evaluate("getComputedStyle(document.querySelector('#t')).display")=='block')
    pg.evaluate("document.dispatchEvent(new PointerEvent('pointerdown',{pointerType:'mouse',bubbles:true}))")
    check('mouse event hides touch controls',pg.evaluate('touch')==False and pg.evaluate("getComputedStyle(document.querySelector('#t')).display")=='none')
    pg.evaluate("document.dispatchEvent(new PointerEvent('pointerdown',{pointerType:'touch',bubbles:true}))")
    check('touch event brings them back during a game',pg.evaluate('touch')==True and pg.evaluate("getComputedStyle(document.querySelector('#t')).display")=='block')
    pg.evaluate("gate()");pg.evaluate("document.dispatchEvent(new PointerEvent('pointerdown',{pointerType:'touch',bubbles:true}))")
    check('touch controls stay hidden on the menu',pg.evaluate("getComputedStyle(document.querySelector('#t')).display")=='none')
    # save safety
    pg=page(b,pre="localStorage.sw='{\"__proto__\":{\"polluted\":1},\"constructor\":{\"x\":1},\"un\":3}'");
    check('save with __proto__ key does not pollute',pg.evaluate('save.polluted')==None and pg.evaluate('({}).polluted')==None and pg.evaluate('save.un')==3,pg.evaluate('[save.polluted,save.un]'))
    # bot battle result drives the voice line
    pg=page(b);pg.evaluate('gate();go({quick:1,i:0,n:2,dur:60,lv:1})');T(pg,3)
    pg.evaluate('S.p.k=5;for(const e of S.all)if(e!=S.p)e.k=0;end(0)');check('bot battle: S.won reflects the recomputed result',pg.evaluate('S.won')==True,pg.evaluate('S.won'))
    check('no JS errors',not errs,errs)
print(f'{sum(res)}/{len(res)} desktop checks passed');raise SystemExit(0 if all(res) else 1)
