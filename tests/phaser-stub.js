// Minimal stand-in for Phaser 3 so the game LOGIC can run headless where the CDN is unreachable.
// It does NOT render anything: tests using it prove logic/UI behaviour, not pixels.
(function(){
  const calls={};
  const GMETHODS=['fillStyle','fillRect','fillPoints','lineStyle','strokePoints','fillTriangle','strokeTriangle','fillCircle','strokeCircle','strokeEllipse','lineBetween','strokeRect','fillRoundedRect','beginPath','arc','strokePath','fillGradientStyle'];
  class Gfx{constructor(){this.draws=0}clear(){this.draws=0;return this}setScrollFactor(){return this}}
  for(const m of GMETHODS)Gfx.prototype[m]=function(){this.draws++;return this};
  class Cam{constructor(){this.zoom=1;this.w=960;this.h=540;this.cx=0;this.cy=0;this.shakes=0;this.sync()}
    sync(){const vw=this.w/this.zoom,vh=this.h/this.zoom;this.worldView={x:this.cx-vw/2,y:this.cy-vh/2,width:vw,height:vh}}
    setBounds(){return this}setSize(w,h){this.w=w;this.h=h;this.sync();return this}setZoom(z){this.zoom=z;this.sync();return this}
    centerOn(x,y){this.cx=x;this.cy=y;this.sync();return this}getWorldPoint(x,y){return{x:this.worldView.x+x/this.zoom,y:this.worldView.y+y/this.zoom}}shake(){this.shakes++}}
  window.Phaser={AUTO:0,Game:function(cfg){
    const host=document.getElementById(cfg.parent),canvas=document.createElement('canvas');canvas.width=cfg.width;canvas.height=cfg.height;host.appendChild(canvas);
    this.canvas=canvas;this.scale={resize:(w,h)=>{canvas.width=w;canvas.height=h}};
    const scene=Object.create(cfg.scene);scene.game=this;scene.cameras={main:new Cam()};scene.add={graphics:()=>new Gfx()};
    window.__scene=scene;window.__game=this;
    // manual stepping: tests call __tick(n,ms)
    window.__tick=(n,ms=16)=>{for(let i=0;i<n;i++)scene.update(0,ms)};
    scene.create();
  }};
})();
