const {chromium}=require('playwright'),{spawn}=require('child_process'),http=require('http'),fs=require('fs'),path=require('path');
const [,,l,mode,...a]=process.argv,FPS=30,TALL=!!process.env.TALL,O=l+(TALL?'-tall':'');process.chdir(__dirname);
(async()=>{const srv=http.createServer((q,r)=>{const p='.'+decodeURI(q.url.split('?')[0]);fs.readFile(p,(e,b)=>{if(e){r.writeHead(404);return r.end()}r.setHeader('content-type',{'.html':'text/html','.js':'text/javascript','.json':'application/json','.png':'image/png','.jpg':'image/jpeg'}[path.extname(p)]||'');r.end(b)})}).listen(0);
const u=`http://127.0.0.1:${srv.address().port}/stage.html?l=${l}${TALL?'&tall=1':''}`;const b=await chromium.launch();
const open=async()=>{const p=await b.newPage({viewport:TALL?{width:1080,height:1920}:{width:1920,height:1080}});p.on('pageerror',e=>console.log('ERR',e.message));await p.goto(u);const d=await p.evaluate(()=>init());return[p,d]};
if(mode=='shot'){const[p]=await open();for(const t of a){await p.evaluate(t=>seek(t),+t);await p.screenshot({path:`o/${O}-${t}.jpg`,type:'jpeg',quality:80})}}
else{const N=+a[0]||4,i=+a[1];const[p,d]=await open();const tot=Math.round(d*FPS),s=Math.floor(tot*i/N),e=Math.floor(tot*(i+1)/N);
const ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-framerate',FPS,'-c:v','mjpeg','-i','-','-c:v','libx264','-crf','17','-preset','veryfast','-pix_fmt','yuv420p','-r',FPS,`o/${O}-part${i}.mp4`],{stdio:['pipe','inherit','inherit']});
for(let f=s;f<e;f++){await p.evaluate(t=>seek(t),f/FPS);const j=await p.screenshot({type:'jpeg',quality:93});if(!ff.stdin.write(j))await new Promise(r=>ff.stdin.once('drain',r))}
ff.stdin.end();await new Promise(r=>ff.on('close',r))}
await b.close();srv.close()})()
