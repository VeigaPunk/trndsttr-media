// Films one scene of the Studio, signed out: node film.js SCENE OUT_DIR. Frames come from the CDP screencast with their times.
const {chromium}=require(process.env.PW||'playwright');const fs=require('fs'),path=require('path'),{execFileSync}=require('child_process');
const S='https://open-design.ai/studio/',[,,scene,out]=process.argv;
const W=1440,H=900;
const CUR=`(()=>{const c=document.createElement('div');c.id='__cur';c.style.cssText='position:fixed;z-index:2147483647;left:0;top:0;pointer-events:none;width:26px;height:26px;transform:translate(-100px,-100px)';c.innerHTML='<svg width="26" height="26" viewBox="0 0 24 24"><path d="M4 2l15 11-7 1-4 7z" fill="#fff" stroke="#000" stroke-width="1.4" stroke-linejoin="round"/></svg>';const add=()=>document.documentElement.appendChild(c);document.documentElement?add():addEventListener('DOMContentLoaded',add);addEventListener('mousemove',e=>{c.style.transform='translate('+(e.clientX-3)+'px,'+(e.clientY-2)+'px)'},true)})()`;
(async()=>{const b=await chromium.launch({args:['--enable-unsafe-swiftshader']});const c=await b.newContext({viewport:{width:W,height:H},deviceScaleFactor:1.5});await c.addInitScript('if(top===self)'+CUR);const p=await c.newPage();
let pos=[700,500];const w=ms=>p.waitForTimeout(ms);
const to=async(x,y,n=22)=>{const[a,d]=pos;for(let i=1;i<=n;i++){const t=i/n,e=t*t*(3-2*t);await p.mouse.move(a+(x-a)*e,d+(y-d)*e);await w(14)}pos=[x,y]};
const click=async(l,o={})=>{l=l.locator('visible=true').first();await l.waitFor({timeout:15000});await l.scrollIntoViewIfNeeded().catch(()=>{});const q=await l.boundingBox();await to(q.x+(o.dx??q.width/2),q.y+(o.dy??q.height/2));await w(180);if(!o.hover){await p.mouse.click(...pos)}await w(o.after??900)};
const type=async(t,d=32)=>{for(const ch of t){await p.keyboard.type(ch);await w(d)}};
const scroll=async(px,ms=1500)=>{const n=Math.round(ms/30);for(let i=0;i<n;i++){await p.mouse.wheel(0,px/n);await w(30)}};
const T=(t,o)=>p.getByText(t,{exact:true,...o});
const open=async u=>{await p.goto(S+u,{waitUntil:'domcontentloaded'});await w(6000);await p.keyboard.press('Escape');await w(400);await p.evaluate(()=>{const x=[...document.querySelectorAll('button')].find(e=>/close|dismiss/i.test(e.getAttribute('aria-label')||'')&&e.getBoundingClientRect().top<44);x&&x.click()});await w(700)};
const dir=path.join(out,scene);fs.rmSync(dir,{recursive:true,force:true});fs.mkdirSync(dir,{recursive:true});let cdp,frames=[],marks=[];const t0=()=>Date.now()/1000;
const rec=async()=>{cdp=await c.newCDPSession(p);cdp.on('Page.screencastFrame',f=>{const n=`f${String(frames.length).padStart(5,'0')}.jpg`;fs.writeFileSync(path.join(dir,n),Buffer.from(f.data,'base64'));frames.push([n,f.metadata.timestamp]);cdp.send('Page.screencastFrameAck',{sessionId:f.sessionId}).catch(()=>{})});await cdp.send('Page.startScreencast',{format:'jpeg',quality:92,maxWidth:2160,maxHeight:1350})};
const mark=n=>{marks.push([n,t0()])};
const scenes={
 home:async()=>{await open('agent');await rec();mark('type');await click(p.locator('.om-sa-composer-editor'));await type('A landing page for a tiny night bakery in Lisbon');await w(700);mark('studios');for(const s of ['Marketing & Ads','Film & Drama','Motion Studio','Design Studio','Game Studio'])await click(T(s),{after:1900})},
 system:async()=>{await open('design/');await rec();await click(T('Design system'),{after:1100});for(const s of ['Linear','Spotify','Airbnb','Stripe'])await click(T(s),{hover:true,after:700});await click(T('Use system'),{after:900});await click(T('Style & Theme'),{after:900});await click(T('Editorial'),{after:600});await click(T('Dark'),{after:600});await click(T('Expressive'),{after:900})},
 model:async()=>{await open('design/');await rec();await click(p.getByText('deepseek-v4.1-flash'),{after:1000});await click(T('deepseek-v4.1-flash-1214'),{after:1800})},
 templates:async()=>{await open('design/');await rec();await scroll(700,1500);await click(T('Slide deck (PPT)'),{after:1800});await scroll(700,1500);await scroll(-400,600);await click(T('WebGL'),{after:2500});await scroll(400,1000)},
 dashboard:async()=>{await open('design/');await rec();await click(T('Dashboard'),{after:3500});await click(T('Mobile'),{after:2500});await click(T('Desktop'),{after:1200})},
 community:async()=>{await open('html-explore');await rec();await scroll(900,2500);await scroll(-300,600);await click(T('Luminous Mesh Gradient Shader'),{after:7000})},
 game:async()=>{await open('game/');await rec();await scroll(500,1200);const t=T('Zuma Marble Blast');await click(t,{hover:true,after:500});await click(p.getByText('Try game').locator('visible=true'),{after:14000})},
 motion:async()=>{await open('motion/');await rec();await click(T('Many possible futures'),{hover:true,after:4500});await click(T('Figma — Figma Motion'),{hover:true,after:3500});await click(T('Connected Tools Evidence Chain'),{hover:true,after:3500})},
};
let err;try{await scenes[scene]()}catch(e){err=e.message.slice(0,300)}
if(cdp){await cdp.send('Page.stopScreencast').catch(()=>{});await w(300)}
await p.screenshot({path:path.join(out,scene+'.end.png')}).catch(()=>{});
if(frames.length>1){let l='';frames.forEach(([n,t],i)=>{l+=`file '${n}'\nduration ${((frames[i+1]?.[1]??t+.5)-t).toFixed(4)}\n`});l+=`file '${frames.at(-1)[0]}'\n`;fs.writeFileSync(path.join(dir,'list'),l);
execFileSync('ffmpeg',['-y','-v','error','-f','concat','-safe','0','-i',path.join(dir,'list'),'-vf','fps=30,scale=2160:1350:flags=lanczos,format=yuv420p','-c:v','libx264','-crf','16','-preset','veryfast',path.join(out,scene+'.mp4')])}
console.log(scene,frames.length,'frames',frames.length>1?(frames.at(-1)[1]-frames[0][1]).toFixed(1)+'s':'',p.url(),err||'ok');await b.close()})()
