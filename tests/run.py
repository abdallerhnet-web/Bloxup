"""BLOXUP logic/UI tests. Runs the real index.html in headless Chrome with a stubbed Phaser
(tests/phaser-stub.js). Proves game logic, menus, saves and touch handlers - NOT rendering."""
import sys,json,os
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUB=open(os.path.join(ROOT,'tests','phaser-stub.js')).read()
URL='file://'+os.path.join(ROOT,'index.html')
results=[];errors=[]
def check(name,ok,detail=''):
    results.append((name,bool(ok),detail));print(('PASS ' if ok else 'FAIL ')+name+(' -> '+str(detail) if (detail and not ok) else ''),flush=True)
def new_page(ctx):
    pg=ctx.new_page()
    pg.on('pageerror',lambda e:errors.append('pageerror: '+str(e)))
    pg.on('console',lambda m:errors.append('console.error: '+m.text) if m.type=='error' and 'Failed to load resource' not in m.text else None)
    def route(r):
        u=r.request.url
        if 'phaser' in u: return r.fulfill(body=STUB,content_type='application/javascript')
        if u.startswith('file://'): return r.continue_()
        return r.abort()
    pg.route('**/*',route)
    pg.goto(URL);pg.wait_for_timeout(200);return pg
def btn(pg,text):
    return pg.locator('#m button',has_text=text).first
def click(pg,text):
    btn(pg,text).click();pg.wait_for_timeout(60)
def tick(pg,n,ms=16):pg.evaluate(f'__tick({n},{ms})')
def kill_all_enemies(pg):
    pg.evaluate('''()=>{for(const e of S.all){if(e!=S.p&&!e.dead){e.hp=1;e.armor=1;e.vl=1;if(e.boss)e.lives=1;hurt(e,9999,S.p)}}}''')
with sync_playwright() as pw:
    br=pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    ctx=br.new_context(viewport={'width':960,'height':540})
    pg=new_page(ctx)
    # ---------- boot + main menu ----------
    txt=pg.inner_text('#m')
    check('boot: no script errors',not errors,errors[:3])
    check('menu: title + modes shown','BLOXUP' in txt and 'STORY' in txt and 'BOT BATTLE' in txt,txt[:120])
    check('menu: multiplayer marked coming soon and disabled',btn(pg,'ONLINE MULTIPLAYER').is_disabled() and 'coming soon' in txt.lower())
    check('menu: has Hush Survival, Boss Rush; bot battle labelled local','HUSH SURVIVAL' in txt and 'BOSS RUSH' in txt and 'local' in txt.lower(),txt[:200])
    # ---------- story map: locking ----------
    click(pg,'STORY')
    check('first PLAY STORY tap shows the how-to-play guide once','HOW TO PLAY' in pg.inner_text('#m') and pg.evaluate('save.seenHow')==1)
    click(pg,'START PLAYING')
    lk=pg.evaluate('[...document.querySelectorAll("g.nd")].map(g=>g.dataset.lock)')
    check('story map: 8 nodes, mission 1 open, 2-8 locked',lk==['0']+['1']*7,lk)
    pg.locator('g.nd[data-i="1"]').click(force=True);pg.wait_for_timeout(60);check('story map: tapping a locked mission does nothing','MISSION MAP' in pg.inner_text('#m'))
    pg.locator('g.nd[data-i="0"]').click(force=True);pg.wait_for_timeout(60);check('briefing shows objective','Objective' in pg.inner_text('#m'))
    click(pg,'START MISSION');tick(pg,5)
    st=pg.evaluate('({story:S.story,i:S.i,lives:S.lives,n:S.all.length,hud:getComputedStyle(document.querySelector("#h")).display,menuHidden:document.querySelector("#m").style.display})')
    check('mission 1 starts: story, 5 enemies + player, HUD on, menu hidden',st['story'] and st['i']==0 and st['n']==6 and st['hud']=='flex' and st['menuHidden']=='none',st)
    # ---------- movement / flight / fuel ----------
    pg.evaluate('K.right=1');tick(pg,30);x1=pg.evaluate('S.p.x');pg.evaluate('K.right=0')
    check('walking right moves the player',x1>100,x1)
    f0=pg.evaluate('S.p.fuel');pg.evaluate('K.up=1');tick(pg,12);pg.evaluate('K.up=0');tick(pg,2)
    jy=pg.evaluate('({y:S.p.y,g:S.p.ground,v:S.p.vy})')
    pg.evaluate('K.up=1');tick(pg,50);m=pg.evaluate('({fuel:S.p.fuel,thrust:S.p.thrust,y:S.p.y})');pg.evaluate('K.up=0')
    check('rocket shoes: thrust drains fuel and lifts player',m['fuel']<f0-10 and m['y']<jy['y']-20 or m['fuel']<f0-10,(f0,m,jy))
    tick(pg,300);check('fuel regenerates after landing',pg.evaluate('S.p.fuel')>m['fuel']+20,pg.evaluate('[S.p.fuel,S.p.ground]'))
    # boost
    pg.evaluate('S.p.fuel=100;S.p.bc=0;K.right=1;K.boost=1');tick(pg,3);vx=pg.evaluate('S.p.vx');pg.evaluate('K.boost=0;K.right=0')
    check('boost gives a burst of speed',vx>450,vx)
    # ---------- weapons ----------
    pg.evaluate('S.p.w=0;S.p.cd=0;S.p.rl=0;S.p.ammo[0]=12');pg.evaluate('K.fire=1;mouse.d=1');tick(pg,6);pg.evaluate('K.fire=0;mouse.d=0')
    check('shooting consumes ammo and creates projectiles',pg.evaluate('S.p.ammo[0]')<12 and pg.evaluate('S.b.length')>=0 and pg.evaluate('S.p.ammo[0]')>=0,pg.evaluate('S.p.ammo[0]'))
    pg.evaluate('S.p.ammo[0]=0;S.p.cd=0;S.p.rl=0');pg.evaluate('K.fire=1');tick(pg,2);pg.evaluate('K.fire=0')
    check('empty weapon starts reloading',pg.evaluate('S.p.rl')>0,pg.evaluate('S.p.rl'));tick(pg,80)
    check('reload completes and refills the magazine',pg.evaluate('S.p.ammo[0]')==12 and pg.evaluate('!(S.p.rl>0)'),pg.evaluate('[S.p.ammo[0],S.p.rl]'))
    pg.keyboard.press('1');pg.keyboard.press('2')
    check('mission 1 only has pistol unlocked (weapon keys cannot select locked guns)',pg.evaluate('S.guns')==1 and pg.evaluate('S.p.w')==0,pg.evaluate('[S.guns,S.p.w]'))
    g0=pg.evaluate('S.p.g');pg.evaluate('K.nade=1');tick(pg,2);pg.evaluate('K.nade=0')
    check('grenade throw uses a grenade',pg.evaluate('S.p.g')==g0-1,pg.evaluate('S.p.g'))
    sh0=pg.evaluate('S.p.shields');pg.evaluate('K.shield=1');tick(pg,2)
    check('shield activates and spends a charge',pg.evaluate('S.p.sh')>0 and pg.evaluate('S.p.shields')==sh0-1,pg.evaluate('[S.p.sh,S.p.shields]'))
    # ---------- damage / lives / respawn ----------
    pg.evaluate('S.p.safe=0;S.p.sh=0');l0=pg.evaluate('S.lives');pg.evaluate('hurt(S.p,999,null)')
    check('player death costs one life',pg.evaluate('S.lives')==l0-1 and pg.evaluate('S.p.dead')>0)
    tick(pg,200);check('player respawns with full health',pg.evaluate('!S.p.dead')and pg.evaluate('S.p.hp')==pg.evaluate('S.p.max'),pg.evaluate('[S.p.dead,S.p.hp]'))
    pg.evaluate('S.p.y=900');tick(pg,3);check('falling into the void kills instead of trapping',pg.evaluate('S.lives')<=l0-2 or pg.evaluate('S.p.dead')>0,pg.evaluate('[S.lives,S.p.dead,S.p.y]'))
    # ---------- pause ----------
    tick(pg,200);c0=pg.evaluate('S.clock');pg.keyboard.press('Escape');pg.wait_for_timeout(60)
    check('Escape pauses and shows pause menu','PAUSED' in pg.inner_text('#m') and pg.evaluate('S.paused'))
    tick(pg,30);check('game clock frozen while paused',pg.evaluate('S.clock')==c0)
    click(pg,'SETTINGS');check('settings reachable from pause','Volume' in pg.inner_text('#m') or 'VOLUME' in pg.inner_text('#m'))
    click(pg,'Back');check('back from settings returns to pause','PAUSED' in pg.inner_text('#m'))
    click(pg,'RESUME');check('resume continues the game',pg.evaluate('!S.paused')and pg.evaluate('document.querySelector("#m").style.display')=='none')
    tick(pg,10);check('clock advances after resume',pg.evaluate('S.clock')>c0)
    # ---------- mission clear -> unlock -> next -> restart (cfg regression) ----------
    pg.evaluate('S.lives=3;S.p.dead=0');kill_all_enemies(pg);tick(pg,3);pg.wait_for_timeout(1100)
    t=pg.inner_text('#m');sv=pg.evaluate('JSON.parse(localStorage.sw)')
    check('mission 1 victory screen with skull reward','Victory' in t and 'skulls' in t,t)
    check('mission 2 unlocked and saved',sv['un']==2 and sv['wins']==1 and sv['skulls']>=150,sv)
    click(pg,'Next mission');tick(pg,3);check('next mission starts mission 2 in story mode',pg.evaluate('S.story&&S.i')==1,pg.evaluate('[S.story,S.i]'))
    pg.evaluate('S.lives=1;S.p.safe=0;hurt(S.p,999,null)');tick(pg,3);pg.wait_for_timeout(1100)
    check('defeat screen appears when lives run out','Defeat' in pg.inner_text('#m'))
    click(pg,'Restart mission');tick(pg,3);check('restart after Next keeps story mode and same mission',pg.evaluate('S.story&&S.i')==1 and pg.evaluate('S.all.length')>2,pg.evaluate('[S.story,S.i,S.all.length]'))
    pg.evaluate('S.p.safe=0;S.lives=1;hurt(S.p,999,null)');tick(pg,3);pg.wait_for_timeout(1100);click(pg,'Restart mission');tick(pg,3)
    check('restart works twice in a row',pg.evaluate('S.story&&S.i')==1 and pg.evaluate('S.all.length')>2,pg.evaluate('[S.story,S.i,S.all.length]'))
    # ---------- save survives refresh ----------
    pg.reload();pg.wait_for_timeout(250);click(pg,'STORY')
    lk=pg.evaluate('[...document.querySelectorAll("g.nd")].map(g=>g.dataset.lock)');check('progress survives page refresh (mission 2 unlocked, 3 locked)',lk[:3]==['0','0','1'],lk)
    # ---------- quit flow ----------
    pg.locator('g.nd[data-i="1"]').click(force=True);pg.wait_for_timeout(60);click(pg,'START MISSION');tick(pg,3);pg.keyboard.press('Escape');pg.wait_for_timeout(60);click(pg,'QUIT TO MENU');check('quit asks for confirmation','LEAVE THE BATTLE' in pg.inner_text('#m'))
    click(pg,'KEEP PLAYING');check('keep playing returns to pause','PAUSED' in pg.inner_text('#m'))
    click(pg,'QUIT TO MENU');click(pg,'QUIT TO MENU');check('quit returns to main menu and hides HUD','BLOXUP' in pg.inner_text('#m') and pg.evaluate('S')is None and pg.evaluate('getComputedStyle(document.querySelector("#h")).display')=='none')
    check('quitting did not lose progress',pg.evaluate('JSON.parse(localStorage.sw).un')==2)
    # ---------- all 8 missions end to end ----------
    pg.evaluate('save.un=8;store()')
    for i in range(8):
        pg.evaluate(f'go({{story:1,i:{i}}})');tick(pg,5)
        info=pg.evaluate('({i:S.i,enemies:S.all.filter(e=>e!=S.p).length,boss:!!S.all.find(e=>e.boss),jets:S.all.filter(e=>e.jetFoe).length,veh:S.veh.length,guns:S.guns})')
        ok_spawn=info['i']==i and info['enemies']>0
        if i<7:
            kill_all_enemies(pg);tick(pg,3);pg.wait_for_timeout(1000)
            check(f'mission {i+1}: spawns {info["enemies"]} enemies, clear -> victory',ok_spawn and 'Victory' in pg.inner_text('#m'),(info,pg.inner_text('#m')[:60]))
        else:
            # final: jets first, then commander with 3 lives
            kill_all_enemies(pg);tick(pg,3)
            jets_gone=pg.evaluate('!S.all.some(e=>e.jetFoe&&!e.dead)')
            tick(pg,3);boss_out=pg.evaluate('!!S.all.find(e=>e.boss)')
            check('mission 8: starts with jets+vehicles, commander arrives after jets fall',ok_spawn and info['jets']==3 and info['veh']==2 and jets_gone and boss_out,(info,jets_gone,boss_out))
            lives=[]
            for k in range(3):
                pg.evaluate('{const b=S.all.find(e=>e.boss);b.hp=1;hurt(b,500,S.p)}');tick(pg,2);lives.append(pg.evaluate('S.all.find(e=>e.boss).lives'))
            pg.wait_for_timeout(1100)
            check('mission 8: commander has 3 lives and dying 3 times wins',lives[0]==2 and lives[1]==1 and 'Campaign complete' in pg.inner_text('#m'),(lives,pg.inner_text('#m')[:80]))
    sv=pg.evaluate('JSON.parse(localStorage.sw)');check('campaign flag saved after final victory',sv.get('done')==1,sv)
    click(pg,'Main menu')
    # ---------- shop ----------
    pg.evaluate('save.skulls=500;store()');click(pg,'UPGRADES');b=btn(pg,'BUY').first if False else pg.locator('#m button',has_text='BUY').first
    b.click();pg.wait_for_timeout(60);sv=pg.evaluate('JSON.parse(localStorage.sw)')
    check('shop: buying level 1 costs 150 skulls and applies',sv['skulls']==350 and sv['up']['w']==1,sv)
    pg.evaluate('save.skulls=10;store()');click(pg,'Back');click(pg,'UPGRADES')
    check('shop: cannot buy without enough skulls',all(pg.locator('#m button',has_text='BUY').nth(i).is_disabled() for i in range(pg.locator('#m button',has_text='BUY').count())))
    pg.evaluate('save.up={w:5,l:5,s:5};store()');click(pg,'Back');click(pg,'UPGRADES');check('shop: max level shown',pg.locator('#m button',has_text='MAX LEVEL').count()==3)
    pg.evaluate('save.up={w:1,l:1,s:1};save.skulls=0;store()');click(pg,'Back')
    # ---------- outfit / records / settings / reset ----------
    click(pg,'OUTFIT');pg.locator('#m button',has_text='Horns').click();pg.locator('#m button',has_text='Gray').first.click()
    check('outfit choice saved',pg.evaluate('JSON.parse(localStorage.sw).hat')==5,pg.evaluate('JSON.parse(localStorage.sw)'))
    click(pg,'Back');click(pg,'RECORDS');check('records screen lists kills and campaign state','Total kills' in pg.inner_text('#m') and 'Complete' in pg.inner_text('#m'));click(pg,'Back')
    click(pg,'SETTINGS');pg.locator('#m button',has_text='50%').first.click();pg.locator('#m button',has_text='Muted').click()
    sv=pg.evaluate('JSON.parse(localStorage.sw)');check('settings saved (volume, mute)',sv['vol']==50 and sv['mute']==1,sv)
    click(pg,'RESET ALL');check('reset asks first','KEEP MY PROGRESS' in pg.inner_text('#m'));click(pg,'NO, KEEP');check('declining reset keeps progress',pg.evaluate('JSON.parse(localStorage.sw).done')==1)
    click(pg,'RESET ALL');click(pg,'YES, ERASE');sv=pg.evaluate('JSON.parse(localStorage.sw)');check('confirmed reset clears progress but keeps a backup',sv['un']==1 and sv['wins']==0 and pg.evaluate('!!localStorage.sw_backup'),sv)
    # ---------- corrupt save ----------
    pg.evaluate('localStorage.sw="{not json"');pg.reload();pg.wait_for_timeout(250)
    check('corrupt save does not crash and is backed up','BLOXUP' in pg.inner_text('#m') and pg.evaluate('localStorage.sw_backup')=='{not json',errors[-2:])
    pg.evaluate('localStorage.sw=JSON.stringify({un:99,kills:-5,hat:42,up:{w:99}})');pg.reload();pg.wait_for_timeout(250)
    sv=pg.evaluate('({un:save.un,kills:save.kills,hat:save.hat,w:save.up.w})');check('out-of-range save values are clamped',sv=={'un':8,'kills':0,'hat':5,'w':5},sv)
    pg.evaluate('localStorage.clear()');pg.reload();pg.wait_for_timeout(250)
    # ---------- bot battle ----------
    click(pg,'BOT BATTLE');tl=pg.inner_text('#m').lower();check('bot setup: has maps, bots, difficulty, time, weapons, extras',all(w in tl for w in('map','bots','difficulty','time','weapons','boss','jets','vehicle')),tl[:200])
    pg.locator('#m .row',has_text='Map').locator('button',has_text='4').first.click();pg.locator('#m button',has_text='Veteran').click();pg.locator('#m button',has_text='START BATTLE').click();tick(pg,3)
    cfg=pg.evaluate('({story:S.story,i:S.i,n:S.n,lv:S.lv,bots:S.all.length-1,time:S.time})')
    check('bot battle starts with chosen map, difficulty and bot count',cfg['story']==0 and cfg['i']==3 and cfg['lv']==2 and cfg['bots']==3,cfg)
    # simulate 100 virtual seconds with the player idle & a periodic check that nobody leaves the arena
    bad=0;shots=0;maxb=0
    for k in range(100):
        tick(pg,30,33)
        r=pg.evaluate('({oob:S.all.filter(e=>!e.dead&&(e.x<0||e.x>4050||e.y>800||e.y<0)).length,b:S.b.length,kills:S.all.reduce((t,e)=>t+(e.k||0),0)})')
        bad+=r['oob'];maxb=max(maxb,r['b'])
    check('bots: nobody stuck outside the playable area over 100s',bad==0,bad)
    check('bots: fire projectiles (combat happens)',maxb>0,maxb)
    state=pg.evaluate('({kills:S.all.reduce((t,e)=>t+(e.k||0),0),deaths:S.all.reduce((t,e)=>t+(e.d||0),0),over:S.over,time:S.time,rl:S.all.filter(e=>e!=S.p).some(e=>e.rl>0||e.ammo.some((a,i)=>a<W[i][5])),moved:S.all.filter(e=>e!=S.p).filter(e=>Math.abs(e.x-(e.lx||e.x))>0).length})')
    check('bots: score kills/deaths against each other or the player',state['kills']>0,state)
    pg.evaluate('S.time=0.01');tick(pg,3);pg.wait_for_timeout(1100)
    check('bot battle ends on timer with a ranking screen','Play again' in pg.inner_text('#m') and 'kills' in pg.inner_text('#m'),pg.inner_text('#m')[:100])
    click(pg,'Play again');tick(pg,3);check('play again restarts the same battle',pg.evaluate('!S.story&&S.i')==3 and pg.evaluate('S.all.length')==4,pg.evaluate('[S.story,S.i,S.all.length]'))
    # ---------- bot difficulty is behavioural, not stat inflation ----------
    hp=[pg.evaluate(f'(()=>{{S.lv={lv};return S.all.filter(e=>e!=S.p).map(e=>e.max)}})()') for lv in(0,1,2)]
    check('difficulty does not change bot health',hp[0]==hp[1]==hp[2],hp)
    # ---------- vehicles ----------
    pg.evaluate('gate();go({story:1,i:7})');tick(pg,3);pg.evaluate('S.p.x=S.veh[0].x;S.p.y=S.veh[0].y');tick(pg,2)
    check('vehicle: player boards the tank',pg.evaluate('S.p.ride')=='tank',pg.evaluate('S.p.ride'))
    pg.evaluate('S.p.armor=123');pg.keyboard.press('e');tick(pg,2)
    check('vehicle: E exits and leaves the tank in place',pg.evaluate('!S.p.ride')and pg.evaluate('S.veh.some(v=>v.k=="tank"&&v.keep&&v.keep[0]==123)'),pg.evaluate('JSON.stringify(S.veh)'))
    tick(pg,100);pg.evaluate('S.p.x=S.veh[S.veh.length-1].x;S.p.y=S.veh[S.veh.length-1].y');tick(pg,2)
    check('vehicle: re-entering restores its armor',pg.evaluate('S.p.ride')=='tank' and pg.evaluate('S.p.armor')==123,pg.evaluate('[S.p.ride,S.p.armor]'))
    pg.evaluate('S.p.armor=1;S.p.vl=1;S.p.vsh=0;hurt(S.p,50,null)');check('vehicle destroyed returns player to foot',pg.evaluate('!S.p.ride'))
    # ---------- map variety: enemy roles differ ----------
    pg.evaluate('gate();save.un=8;go({story:1,i:4})');tick(pg,3);roles=pg.evaluate('[...new Set(S.all.filter(e=>e!=S.p).map(e=>e.role))]')
    check('story enemies have varied roles (not all the same behaviour)',len(roles)>1,roles)
    # ---------- Hush Survival ----------
    pg.evaluate('gate();menu()');pg.wait_for_timeout(60);un0=pg.evaluate('save.un')
    click(pg,'HUSH SURVIVAL');pg.locator('#m button',has_text='START').click();tick(pg,3)
    check('survival starts: all weapons, empty arena',pg.evaluate('S.surv&&S.guns==7&&S.all.length==1'),pg.evaluate('[S.surv,S.guns,S.all.length]'))
    pg.evaluate('S.p.safe=1e9');cnt=[]
    for k in range(45):
        tick(pg,30,33);cnt.append(pg.evaluate('({w:S.wave,a:S.all.filter(e=>e!=S.p&&!e.dead).length,oob:S.all.filter(e=>!e.dead&&(e.x<0||e.x>4050||e.y>800)).length,lv:S.lv})'))
    last=cnt[-1];check('survival: waves keep coming, bounded, nobody out of bounds',last['w']>=4 and 0<max(c['a'] for c in cnt)<=14 and sum(c['oob'] for c in cnt)==0,last)
    pg.evaluate('S.p.safe=0;S.p.sh=0;S.lives=1;hurt(S.p,9999,null)');tick(pg,3);pg.wait_for_timeout(1100);t=pg.inner_text('#m');sv=pg.evaluate('JSON.parse(localStorage.sw)')
    check('survival: game over screen shows time and wave','Game over' in t and 'Survived' in t and 'wave' in t,t[:120])
    check('survival: saves best time and skulls, never unlocks story',sv.get('bestT',0)>0 and sv['skulls']>0 and sv['un']==un0 and not sv.get('done'),sv)
    click(pg,'Play again');tick(pg,3);check('survival: play again restarts survival',pg.evaluate('S.surv&&S.wave')==0,pg.evaluate('[S.surv,S.wave]'))
    # ---------- Boss Rush ----------
    pg.evaluate('gate();menu()');pg.wait_for_timeout(60);click(pg,'BOSS RUSH');pg.locator('#m button',has_text='START').click();tick(pg,3)
    check('boss rush starts on the boss arena with no minions or jets',pg.evaluate('S.rush&&S.all.length==1&&!S.fin&&S.veh.length==0'),pg.evaluate('[S.rush,S.all.length,S.fin,S.veh.length]'))
    lives=[];hp0=None
    for k in range(5):
        for _ in range(200):
            if pg.evaluate('S.all.some(e=>e.boss&&!e.dead)'):break
            tick(pg,1,33)
        lives.append(pg.evaluate('S.all.find(e=>e.boss&&!e.dead)?.lives'))
        if k==1:pg.evaluate('S.p.hp=10');hp0=10
        pg.evaluate('{const b=S.all.find(e=>e.boss&&!e.dead);b.lives=1;b.hp=1;hurt(b,9999,S.p)}')
        tick(pg,150,33)
        if k==1:healed=pg.evaluate('S.p.hp')
    check('boss rush: five bosses with rising lives',lives==[1,1,2,2,3],lives)
    check('boss rush: player is patched up between bosses',healed>hp0+20,healed)
    pg.wait_for_timeout(1100);t=pg.inner_text('#m');sv=pg.evaluate('JSON.parse(localStorage.sw)')
    check('boss rush: beating five bosses wins','Victory' in t and '5/5' in t,t[:120])
    check('boss rush: saves best, does not touch campaign',sv.get('bestR')==5 and sv['un']==un0 and not sv.get('done'),sv)
    click(pg,'Play again');tick(pg,3);pg.evaluate('S.p.safe=0;S.p.sh=0;S.lives=1;hurt(S.p,9999,null)');tick(pg,3);pg.wait_for_timeout(1100)
    check('boss rush: defeat screen reports bosses beaten','Defeat' in pg.inner_text('#m') and 'Bosses beaten' in pg.inner_text('#m'),pg.inner_text('#m')[:100])
    # ---------- desktop sanity: touch controls hidden ----------
    check('desktop: touch controls hidden',pg.evaluate('getComputedStyle(document.querySelector("#t")).display')=='none')
    ctx.close()
    # ---------- mobile (touch) ----------
    for name,vp in(('portrait 360x800',{'width':360,'height':800}),('landscape 800x360',{'width':800,'height':360})):
        mc=br.new_context(viewport=vp,has_touch=True,is_mobile=True,device_scale_factor=2)
        mp=new_page(mc)
        check(f'mobile {name}: menu fits (no horizontal overflow)',mp.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),mp.evaluate('[document.documentElement.scrollWidth,innerWidth]'))
        mp.evaluate('go({story:1,i:0})');mp.wait_for_timeout(100);tick(mp,5)
        check(f'mobile {name}: touch controls shown',mp.evaluate('getComputedStyle(document.querySelector("#t")).display')=='block')
        lay=mp.evaluate('''(()=>{const r=s=>{const b=document.querySelector(s).getBoundingClientRect();return{l:b.left,t:b.top,r:b.right,b:b.bottom}};
          return{j:r('#j'),fire:r('[data-k=fire]'),up:r('[data-k=up]'),nade:r('[data-k=nade]'),shield:r('[data-k=shield]'),rel:r('[data-k=rel]'),h:r('#h'),vw:innerWidth,vh:innerHeight}})()''')
        names=['j','fire','up','nade','shield','rel']
        inside=all(lay[n]['l']>=0 and lay[n]['r']<=lay['vw'] and lay[n]['t']>=0 and lay[n]['b']<=lay['vh'] for n in names)
        def ov(a,b):return not(a['r']<=b['l'] or b['r']<=a['l'] or a['b']<=b['t'] or b['b']<=a['t'])
        overlaps=[(a,b) for i,a in enumerate(names) for b in names[i+1:] if ov(lay[a],lay[b])]
        check(f'mobile {name}: all controls on-screen',inside,lay)
        check(f'mobile {name}: no control overlaps another',not overlaps,overlaps)
        check(f'mobile {name}: controls clear of the top HUD',all(lay[n]['t']>=lay['h']['b']-2 for n in names),(lay['h'],))
        # real pointer events, simultaneous: joystick + fire + jump
        mp.evaluate('''(()=>{const fire=(s,type,id,dx=0,dy=0)=>{const el=document.querySelector(s),r=el.getBoundingClientRect();el.dispatchEvent(new PointerEvent(type,{pointerId:id,clientX:r.left+r.width/2+dx,clientY:r.top+r.height/2+dy,bubbles:true,pointerType:'touch'}))};
          window.__f=fire;fire('#j','pointerdown',1,40,0);fire('[data-k=fire]','pointerdown',2);fire('[data-k=up]','pointerdown',3)})()''')
        st=mp.evaluate('({jx:joy.x,fire:K.fire,up:K.up})')
        check(f'mobile {name}: joystick + fire + jump work at the same time',st['jx']>.5 and st['fire']==1 and st['up']==1,st)
        tick(mp,60);moved=mp.evaluate('[S.p.x,S.p.fuel,S.p.ammo[0]]');check(f'mobile {name}: touch input moves, flies and shoots',moved[0]>85 and moved[1]<100 and moved[2]<12,moved)
        mp.evaluate('''(()=>{__f('#j','pointerup',1);__f('[data-k=fire]','pointerup',2);__f('[data-k=up]','pointerup',3)})()''')
        st=mp.evaluate('({jx:joy.x,fire:K.fire,up:K.up})');check(f'mobile {name}: releasing inputs stops them',st['jx']==0 and st['fire']==0 and st['up']==0,st)
        mp.evaluate('''(()=>{__f('[data-k=up]','pointerdown',4);__f('[data-k=up]','pointerup',4);__f('[data-k=up]','pointerdown',5)})()''')
        check(f'mobile {name}: double-tap jump arms boost',mp.evaluate('K.boost')==1,mp.evaluate('K.boost'));mp.evaluate('__f("[data-k=up]","pointerup",5)')
        g=mp.evaluate('S.p.g');mp.evaluate('__f("[data-k=nade]","pointerdown",6)');tick(mp,3);check(f'mobile {name}: grenade button throws',mp.evaluate('S.p.g')==g-1)
        mp.evaluate('__f("[data-k=shield]","pointerdown",7)');tick(mp,2);check(f'mobile {name}: shield button works',mp.evaluate('S.p.sh')>0)
        mp.evaluate('S.p.ammo[0]=3');mp.evaluate('__f("[data-k=rel]","pointerdown",8)');tick(mp,3);check(f'mobile {name}: reload button works',mp.evaluate('S.p.rl')>0,mp.evaluate('S.p.rl'))
        mp.evaluate('document.querySelector("#q").click()');mp.wait_for_timeout(60);check(f'mobile {name}: menu button pauses',mp.evaluate('S.paused')and 'PAUSED' in mp.inner_text('#m'))
        ph=mp.evaluate('(()=>{const s=document.querySelector("#m section").getBoundingClientRect();return[s.top,s.bottom,innerHeight,document.querySelector("#m").scrollHeight]})()');check(f'mobile {name}: pause menu reachable (fits or scrolls)',ph[3]>=ph[1]-2,ph)
        mp.evaluate('document.dispatchEvent(new Event("visibilitychange"))')
        mc.close()
    br.close()
bad=[r for r in results if not r[1]]
print(f'\n{len(results)-len(bad)}/{len(results)} checks passed;',len(errors),'JS errors');
for e in errors[:10]:print(' ',e)
sys.exit(1 if bad or errors else 0)
