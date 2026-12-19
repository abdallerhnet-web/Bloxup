"""Little Menace voice tests: real index.html, stubbed Phaser. Every assets/voice/*.mp3 request is answered with a silent clip
(or refused, for the missing-file cases). Proves triggers, priorities, cooldowns, volume and failure handling - NOT how the voice sounds."""
import os
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUB=open(os.path.join(ROOT,'tests','phaser-stub.js')).read();MP3=open(os.path.join(ROOT,'tests','silent.mp3'),'rb').read()
URL='file://'+os.path.join(ROOT,'index.html');res=[];errs=[]
def check(n,ok,d=''):res.append(bool(ok));print(('PASS ' if ok else 'FAIL ')+n+(' -> '+str(d) if d and not ok else ''),flush=True)
# fake playback: logs every play(), tracks "currently playing" so overlap rules can be tested; __finish() ends the current clip
LOG="""window.__plays=[];window.__cur=null;
HTMLAudioElement.prototype.play=function(){__plays.push(this.src.split('/').pop().replace('.mp3','')+'@'+this.volume.toFixed(2));
Object.defineProperty(this,'paused',{get:()=>!!this.__done,configurable:true});Object.defineProperty(this,'ended',{value:false,configurable:true});this.__done=false;window.__cur=this;return Promise.resolve()};
window.__finish=()=>{const c=window.__cur;if(!c)return;c.__done=true;Object.defineProperty(c,'ended',{value:true,configurable:true});c.onended&&c.onended()};"""
def page(b,files=True):
    pg=b.new_context(viewport={'width':844,'height':390}).new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
    def r(q):
        u=q.request.url
        if 'phaser' in u:return q.fulfill(body=STUB,content_type='application/javascript')
        if u.endswith('.mp3'):return q.fulfill(body=MP3,content_type='audio/mpeg') if files else q.abort()
        return q.continue_() if u.startswith('file://') else q.abort()
    pg.route('**/*',r);pg.add_init_script(LOG);pg.goto(URL);pg.wait_for_timeout(500);return pg
plays=lambda pg:pg.evaluate('__plays.splice(0)')
RND=lambda pg,v:pg.evaluate(f'window.__R0=window.__R0||Math.random;Math.random=()=>{v}')
def fresh(pg,mode="go({story:1,i:0})"):   # start a game, then clear voice state so each check starts clean
    pg.evaluate(mode);pg.evaluate('__tick(5,16)');pg.evaluate('S.clock=10;S.p.safe=1e9;for(const k in vlastK)delete vlastK[k];vcur=null;vq=null;vend=0');plays(pg)
T=lambda pg,n:pg.evaluate(f'__tick({n},16.667)')
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    # --- 8. missing files
    pg=page(b,files=False);check('missing files: replay button hidden',pg.evaluate('document.querySelector(".rp").hidden'))
    pg.evaluate('go({story:1,i:0})');T(pg,30);pg.evaluate('{const e=add(1,100,0);hurt(e,9999,S.p);hurt(S.p,99999,null);end(1)}');T(pg,10)
    check('missing files: start, kill, death and victory all run without errors',pg.evaluate('!!S')and not errs,errs)
    # --- replay + 1 start
    pg=page(b);check('files present: replay button appears',not pg.evaluate('document.querySelector(".rp").hidden'))
    pg.locator('.rp').click(force=True);p=plays(pg);check('replay button plays the signature line',p and p[0].startswith('menace_hush_signature'),p)
    pg=page(b);RND(pg,.1);pg.evaluate('go({story:1,i:0})');p=plays(pg);check('1. game start plays the quiet giggle (menace_surprise)',p and p[0].startswith('menace_surprise'),p)
    # --- 2 enemy spotted
    fresh(pg);RND(pg,.1);pg.evaluate('window.__e=add(1,100,0);__e.x=S.p.x+6000;__e.seen=0');T(pg,60);before=plays(pg)
    pg.evaluate('__e.x=S.p.x+150;__e.dead=0');T(pg,60);p=plays(pg)
    check('2. enemy coming into view plays I SEE YOU (and not while off screen)',not any('spotted' in x for x in before) and any(x.startswith('menace_enemy_spotted') for x in p),(before,p))
    # --- 3 confirmed elimination only
    fresh(pg);RND(pg,.1);pg.evaluate('window.__e=add(1,100,0);__e.x=S.p.x+100');pg.evaluate('hurt(__e,1,S.p)');check('3a. damaging an enemy does NOT play the kill line',plays(pg)==[],plays(pg))
    pg.evaluate('hurt(__e,0,S.p)');check('3b. a hit of 0 damage (miss) does NOT play the kill line',plays(pg)==[])
    pg.evaluate('{const o=add(1,100,0);hurt(__e,9999,o)}');check('3c. an enemy killed by another bot does NOT play the kill line',plays(pg)==[])
    fresh(pg);RND(pg,.1);pg.evaluate('{const e=add(1,100,0);hurt(e,9999,S.p)}');p=plays(pg);check('3d. player kill plays OOPSIE! GOTCHA! (menace_kill)',p and p[0].startswith('menace_kill'),p)
    fresh(pg);RND(pg,.99);pg.evaluate('{const e=add(1,100,0);hurt(e,9999,S.p)}');check('3e. kill line is not played on every kill (random gate)',plays(pg)==[])
    # --- 4 player eliminated
    fresh(pg);RND(pg,.1);pg.evaluate('S.p.safe=0;S.p.sh=0;hurt(S.p,99999,null)');p=plays(pg);check('4. player elimination plays Awww bye bye (menace_eliminated)',p and p[0].startswith('menace_eliminated'),p)
    # --- 5 victory
    fresh(pg);pg.evaluate('S.p.safe=0;end(1)');p=plays(pg);check('5a. winning plays THAT WAS EASY (menace_victory)',p and p[0].startswith('menace_victory'),p)
    fresh(pg);pg.evaluate('S.p.safe=0;end(0)');check('5b. losing a mission does not play the victory line',not any('victory' in x for x in plays(pg)))
    # --- 6 signature rare
    fresh(pg);RND(pg,.1);pg.evaluate('pop("The commander arrives!")');p=plays(pg);check('6a. rare surprise (boss arrives) can play the signature line',p and p[0].startswith('menace_hush_signature'),p)
    pg.evaluate('__finish()');pg.evaluate('pop("The commander arrives!")');check('6b. signature has a long cooldown (not twice in a row)',plays(pg)==[])
    fresh(pg);RND(pg,.99);pg.evaluate('pop("The commander arrives!")');check('6c. signature is rare (random gate can skip it)',plays(pg)==[])
    fresh(pg);RND(pg,.1);pg.evaluate('S.p.streak=0;for(let i=0;i<5;i++){const e=add(1,100,0);S.p.streak=4;hurt(e,9999,S.p)}');p=plays(pg);check('6d. a 5-kill streak can also trigger it',any(x.startswith('menace_hush_signature') for x in p),p)
    # --- random line + chat reaction
    fresh(pg,'go({story:1,i:0,surv:1,quick:1})');RND(pg,.1);pg.evaluate('S.all=[S.p];S.waveT=1e9');T(pg,1700);p=plays(pg);check('random line plays after a long quiet moment with no enemies near',any(x.startswith('menace_random') for x in p),p)
    fresh(pg);RND(pg,.1);pg.evaluate('{const e=add(1,100,0);S.p.streak=2;hurt(e,9999,S.p)}');p=plays(pg);check('triple kill plays the chat reaction',p and p[0].startswith('menace_chat_reaction'),p)
    # --- 9 repeat prevention and 10 overlap
    fresh(pg);RND(pg,.1);pg.evaluate('{const e=add(1,100,0);hurt(e,9999,S.p)}');plays(pg);pg.evaluate('__finish()');pg.evaluate('{const e=add(1,100,0);S.p.streak=0;hurt(e,9999,S.p)}')
    check('9a. a second kill line right after the first is blocked (cooldown)',plays(pg)==[])
    fresh(pg);RND(pg,.1);pg.evaluate('{const e=add(1,100,0);hurt(e,9999,S.p)}');plays(pg)
    pg.evaluate('vlastK.spotted=-1e9');pg.evaluate('window.__e=add(1,100,0);__e.x=S.p.x+100;__e.seen=0');T(pg,60);check('9b. a low-priority line is dropped while another clip is playing',plays(pg)==[])
    pg.evaluate('S.p.safe=0;S.p.sh=0;hurt(S.p,99999,null)');check('10a. a high-priority line never overlaps; it waits',plays(pg)==[])
    pg.evaluate('__finish()');p=plays(pg);check('10b. the waiting high-priority line plays when the clip ends',p and p[0].startswith('menace_eliminated'),p)
    # --- 7 mute and volume
    pg=page(b);pg.evaluate('save.vvol=40;vox("signature",2)');p=plays(pg);check('7a. voice volume scales playback (40%)',p and p[0].endswith('@0.40'),p)
    pg.evaluate('save.vvol=0;vox("signature",2)');check('7b. voice volume 0 is silent',plays(pg)==[])
    pg.evaluate('save.vvol=80;save.mute=1;vox("signature",2)');check('7c. master mute silences voice',plays(pg)==[])
    pg.evaluate('save.mute=0;settings(0)');check('7d. settings has a Voice volume row','VOICE VOLUME' in pg.inner_text('#m').upper())
    pg.locator('#m button',has_text='25%').nth(1).click();check('7e. voice volume is saved',pg.evaluate('JSON.parse(localStorage.sw).vvol')==25)
    pg.reload();pg.wait_for_timeout(400);check('7f. voice volume survives a reload',pg.evaluate('save.vvol')==25)
    # --- 11 existing sound untouched
    check('11. voice code does not replace the sound-effect function or settings',pg.evaluate('/SND\\[n\\]/.test(String(sfx))&&typeof sfx=="function"'))
    fresh(pg);pg.evaluate('save.vvol=80');T(pg,900);check('11b. 15 s of play with voice files present: no errors, game still running',pg.evaluate('!!S&&!S.over')and not errs,errs)
    check('no JS errors',not errs,errs)
print(f'{sum(res)}/{len(res)} voice checks passed');raise SystemExit(0 if all(res) else 1)
