"""Soak test: an invulnerable AI-driven player plays each story mission for up to 300 virtual seconds.
Detects missions that stall (enemies that can never be reached/killed). Not a balance test."""
import os,sys
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUB=open(os.path.join(ROOT,'tests','phaser-stub.js')).read()
with sync_playwright() as pw:
    br=pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);ctx=br.new_context(viewport={'width':960,'height':540});pg=ctx.new_page()
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.route('**/*',lambda r:r.fulfill(body=STUB,content_type='application/javascript') if 'phaser' in r.request.url else (r.continue_() if r.request.url.startswith('file://') else r.abort()))
    pg.goto('file://'+os.path.join(ROOT,'index.html'));pg.wait_for_timeout(200)
    pg.evaluate('save.un=8')
    for i in range(8):
        r=pg.evaluate('''(i)=>{go({story:1,i});const out={};let t=0;const p=S.p;p.safe=1e9;
          for(;t<300&&!S.over;t+=.033){const i2=ai(p,.033),cam=scene.cameras.main;K.right=i2.x>0?1:0;K.left=i2.x<0?1:0;K.up=!!i2.up;K.down=!!i2.down;
            const tx=p.x+Math.cos(p.a)*500,ty=p.y-30+Math.sin(p.a)*500,wv=cam.worldView;mouse.x=(tx-wv.x)*cam.zoom;mouse.y=(ty-wv.y)*cam.zoom;mouse.d=1;
            p.hp=p.max;S.lives=3;__tick(1,33)}
          mouse.d=0;K.right=K.left=K.up=K.down=0;
          const left=S.all.filter(e=>e!=p&&!e.dead).map(e=>({x:e.x|0,y:e.y|0,jet:!!e.jetFoe,boss:!!e.boss}));
          return{over:S.over,secs:Math.round(t),left:left.length,sample:left.slice(0,3),kills:p.k}}''',i)
        print(f"mission {i+1}: {'CLEARED' if r['over'] else 'NOT cleared'} after {r['secs']}s virtual, kills {r['kills']}, enemies left {r['left']} {r['sample'] if not r['over'] else ''}",flush=True)
    print('JS errors:',errs[:3]);br.close()
