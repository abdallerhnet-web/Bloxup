"""Voice system tests: real index.html, stubbed Phaser, every assets/voice/*.mp3 request answered with a silent clip.
Proves triggers, cooldown, volume and the replay button - NOT how the voice sounds."""
import os,json
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUB=open(os.path.join(ROOT,'tests','phaser-stub.js')).read();MP3=open(os.path.join(ROOT,'tests','silent.mp3'),'rb').read()
URL='file://'+os.path.join(ROOT,'index.html');res=[];errs=[]
def check(n,ok,d=''):res.append(bool(ok));print(('PASS ' if ok else 'FAIL ')+n+(' -> '+str(d) if d and not ok else ''),flush=True)
LOG="window.__plays=[];HTMLAudioElement.prototype.play=function(){__plays.push(this.src.split('/').pop()+'@'+this.volume.toFixed(2));return Promise.resolve()}"
def page(b,files=True,pre=''):
    pg=b.new_context(viewport={'width':844,'height':390}).new_page()
    pg.on('pageerror',lambda e:errs.append(str(e)))
    def r(q):
        u=q.request.url
        if 'phaser' in u:return q.fulfill(body=STUB,content_type='application/javascript')
        if u.endswith('.mp3'):return q.fulfill(body=MP3,content_type='audio/mpeg') if files else q.abort()
        return q.continue_() if u.startswith('file://') else q.abort()
    pg.route('**/*',r);pg.add_init_script(LOG+pre);pg.goto(URL);pg.wait_for_timeout(500);return pg
plays=lambda pg:pg.evaluate('__plays.splice(0)')
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    pg=page(b,files=False);check('no voice files: replay button hidden, no errors',pg.evaluate('document.querySelector(".rp").hidden')and not errs,errs)
    pg.evaluate('go({story:1,i:0})');pg.evaluate('__tick(5,16)');check('no voice files: game still starts',pg.evaluate('!!S&&S.story'))
    pg=page(b);check('replay button appears when files exist',not pg.evaluate('document.querySelector(".rp").hidden'))
    pg.locator('.rp').click(force=True);p=plays(pg);check('replay plays the catchphrase',p and p[0].startswith('catchphrase.mp3'),p)
    pg=page(b);pg.evaluate('go({story:1,i:0})');pg.evaluate('__tick(3,16)');p=plays(pg);check('first mission start plays the catchphrase',p and p[0].startswith('catchphrase'),p)
    # kills: with probability .28 each, cooldown 3.5s, never the same line twice in a row
    pg.evaluate('vlast=-9;vh.length=0');pg.evaluate("S.p.safe=1e9");seen=[]
    for k in range(60):
        pg.evaluate('vlast=-9;{const e=add(1,300,0);hurt(e,9999,S.p)}')
        pg.evaluate('S.p.streak=0')
        for x in plays(pg):seen.append(x.split('@')[0])
    pool={'not-today.mp3','wrong-neighbourhood.mp3','favourite.mp3','hehehe-next.mp3'}
    check('kills trigger varied pool lines occasionally (not every kill)',0<len(seen)<60 and set(seen)<=pool and len(set(seen))>=2,(len(seen),set(seen)))
    check('no line repeats back-to-back',all(a!=b for a,b in zip(seen,seen[1:])),seen[:8])
    pg.evaluate('vlast=Date.now()/1e3');pg.evaluate('vox("oopsie")');check('global cooldown blocks a second line within 3.5s',plays(pg)==[])
    pg.evaluate('vlast=-9;S.p.safe=0;S.p.sh=0;vlow=0;S.p.hp=100;S.p.max=100;hurt(S.p,75,null)');p=plays(pg);check('low health plays RUNNN',p and p[0].startswith('runnn'),p)
    pg.evaluate('vlast=-9;vhits=[];vh.length=0;S.p.hp=100;S.p.max=100;S.p.safe=0;vlow=1;const R0=Math.random;Math.random=()=>0.1;for(let i=0;i<3;i++)hurt(S.p,5,null);Math.random=R0');p=plays(pg)
    check('three quick hits play Bro, relax',any(x.startswith('bro-relax') for x in p),p)
    pg.evaluate('vlast=-9;S.p.safe=0;S.p.lives=1;hurt(S.p,99999,null)');p=plays(pg);check('player death plays Oopsie',any(x.startswith('oopsie') for x in p),p)
    pg=page(b);pg.evaluate('save.vvol=40;vlast=-9;vox("catch",1)');p=plays(pg);check('voice volume setting scales playback',p and p[0].endswith('@0.40'),p)
    pg.evaluate('save.vvol=0;vlast=-9;vox("catch",1)');check('voice volume 0 is silent',plays(pg)==[])
    pg.evaluate('save.vvol=80;save.mute=1;vlast=-9;vox("catch",1)');check('master mute silences voice',plays(pg)==[])
    pg.evaluate('save.mute=0;settings(0)');check('settings has Voice volume row','VOICE VOLUME' in pg.inner_text('#m').upper())
    pg.locator('#m button',has_text='25%').nth(1).click();check('voice volume saved',pg.evaluate('JSON.parse(localStorage.sw).vvol')==25)
    pg=page(b);pg.evaluate('save.mute=0;vlast=-9;save.vvol=80;go({story:1,i:7});__tick(3,16);vlast=-9;pop("The commander arrives!")');p=plays(pg)
    check('boss arrival plays Who invited this guy',any(x.startswith('who-invited') for x in p),p)
    pg.evaluate('vlast=-9;S.p.safe=0;end(1)');p=plays(pg);check('winning plays Built different',any(x.startswith('built-different') for x in p),p)
    check('no JS errors',not errs,errs)
print(f'{sum(res)}/{len(res)} voice checks passed');raise SystemExit(0 if all(res) else 1)
