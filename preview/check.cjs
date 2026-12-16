// Exercise the offline preview at a deterministic clock with an in-memory display.
const fs=require('node:fs'),assert=require('node:assert/strict');
const html=fs.readFileSync('preview/index.html','utf-8');
const script=html.match(/<script>([\s\S]*?)<\/script>/)[1];
const [,width,height]=html.match(/<canvas id="lcd" width="(\d+)" height="(\d+)"/).map(Number);
assert.deepEqual([width,height],[320,240]);
let frame=null, pending=[],id=1, paints=0;
function E(name){
  this.events={};this.name=name;this.classes=new Set();
  this.style={setProperty:(k,v)=>this[k]=v};
  this.classList={toggle:(n,b)=>{if(b)this.classes.add(n);else this.classes.delete(n)}};
  this.addEventListener=(n,f)=>this.events[n]=f;
  this.fire=(n,event={})=>this.events[n]({target:this,preventDefault:()=>{},...event});
  this.setAttribute=(n,v)=>this[n]=v;
  this.appendChild=child=>child;
  this.setPointerCapture=(p)=>this.capture=p;
  this.querySelector=(n)=>el(this.name+n);
  this.closest=()=>['shift','layer','nap','type','display'].includes(name);
  this.getBoundingClientRect=()=>({x:0,y:0,width:160,height:160});
  this.getContext=()=>({
    createImageData:(w,h)=>({data:new Uint8ClampedArray(4*w*h)}),
    putImageData:im=>{paints++;frame=im.data}
  });
}
const elems={},el=name=>elems[name]||=new E(name);
Object.assign(el('lcd'),{width,height});
const song=el('song');
song.play=async()=>{song.paused=false};
song.pause=()=>{song.paused=true};
let demo, level=0, gain=0;
class TestAudio {
  get currentTime(){return t/1000}
  sampleRate=44100;
  async resume(){}
  createAnalyser(){
    return {connect(){},frequencyBinCount:1024,getByteFrequencyData:bins=>bins.fill(level)};
  }
  createMediaElementSource(media){assert.equal(media,song);return {connect(){}}}
  createGain(){return {connect(){},gain:{setTargetAtTime:value=>gain=value}}}
  createBufferSource(){return {connect(){},start(){},stop(){},disconnect(){}}}
  createBuffer(channels,length,rate){
    demo=new Float32Array(length);
    return {duration:length/rate,getChannelData:()=>demo};
  }
}
const w=el('window');
let tick,t=0;
const ctx={
  window:w,document:{getElementById:el,querySelector:el,createElement:n=>new E(n)},
  performance:{now:()=>t},
  Math:Object.assign(Object.create(Math),{random:()=>.5}),
  AudioContext:TestAudio,URL:{createObjectURL:()=>'blob:track',revokeObjectURL(){}},
  matchMedia:()=>({matches:false}),
  requestAnimationFrame:f=>tick=f,
  setTimeout:(f,n)=>{pending.push({time:t+n,id:id,f});return id++},
  clearTimeout:id=>{pending=pending.filter(p=>p.id!==id)},
  console
};
require('node:vm').runInNewContext(script,ctx);
const pip=w.Pip;
function advance(ms){
  const final=t+ms;
  while(t<final){
    t+=Math.min(10,final-t);
    let expired=pending.filter(p=>p.time<=t);
    pending=pending.filter(p=>p.time>t);
    expired.forEach(p=>p.f());
    tick(t);
  }
}
function snap(mood) {
  assert.equal(pip.state().mood,mood);
  const bytes=pip.snapshot();
  assert.equal(bytes.length,width*height*2);
  assert.equal(frame.length,width*height*4);
  assert(new Set(new Uint32Array(frame.buffer)).size>=16);
  for(let i=0;i<width*height;i++){
    const r=frame[4*i],g=frame[4*i+1],b=frame[4*i+2];
    assert.equal(bytes[2*i],(r&248)|(g>>5));
    assert.equal(bytes[2*i+1],((g&28)<<3)|(b>>3));
    assert.equal(frame[4*i+3],255);
  }
  return Buffer.from(bytes);
}
const rgbAt=(bytes,x,y)=>bytes.readUInt16BE(2*(x+y*width));
function countPupil(bytes){
  let count=0;
  for(let y=55;y<164;y++)for(let x=55;x<265;x++){
    if(rgbAt(bytes,x,y)===0x0884)count++;
  }
  return count;
}
const idle=snap('Curious');
// The initial frame has two fully open eyes, each with a white catchlight.
assert.equal(rgbAt(idle,0,0),0x10a5);
assert.equal(rgbAt(idle,103,97),0xffff);
assert.equal(rgbAt(idle,193,97),0xffff);
assert(countPupil(idle)>0);
pip.snapshot().fill(0);
assert.deepEqual(Buffer.from(pip.snapshot()),idle);

function headphonePixels(bytes,side){
  let count=0;
  const start=side?260:0;
  for(let y=72;y<155;y++)for(let x=start;x<start+60;x++){
    if(rgbAt(bytes,x,y)===0x77fc)count++;
  }
  return count;
}
pip.music(true,108);
advance(200);
const musicFrame=snap('Grooving');
assert.equal(pip.state().source,'host');
assert.equal(pip.state().bpm,108);
assert.equal(el('play')['aria-label'],'Stop following external player');
for(let s of [0,1]){
  assert(headphonePixels(idle,s)<200);
  assert(headphonePixels(musicFrame,s)>350);
}
pip.music(false);
advance(120);
assert(!pip.state().playing);
assert(headphonePixels(snap('Curious'),0)<200);

const start=t;
const before=paints;
for(let i=1;i<=600;i++){
  t=start+i*1000/60;
  tick(t);
}
assert.equal(paints-before,250);
snap('Curious');
advance(4600);
const drowsy=snap('Drowsy');
assert(countPupil(drowsy)>0&&countPupil(drowsy)<countPupil(idle));
advance(11500);
assert.equal(countPupil(snap('Asleep')),0);

w.fire('keydown',{key:'a'});
advance(100);
const typing=snap('Typing');
assert.equal(rgbAt(typing,222,215),0x77fc); // Highlighted right key.
w.fire('keydown',{key:'a',repeat:true});
advance(130);
assert.equal(el('telemetry').textContent,'BASE · 4 WPM');
w.fire('keydown',{key:'Shift'});
advance(180);
const surprised=snap('Surprised');
assert(countPupil(surprised)>countPupil(idle));
for(let y=10;y<31;y++)for(let x=11;x<72;x++){
  assert.equal(rgbAt(surprised,x,y),rgbAt(idle,x,y),'ear must clear layer label');
}
w.fire('keyup',{key:'Shift'});
for(const key of ['Control','Alt','Meta']){
  w.fire('keydown',{key});
  advance(120);
  assert(countPupil(snap('Focused'))<countPupil(idle));
  w.fire('keyup',{key});
}
w.fire('keydown',{key:'F2'});
advance(60);
snap('Switching layers');
assert.equal(pip.state().layer,'NAV');

el('.device').fire('wheel',{deltaY:-100});
advance(220);
snap('Listening');
assert.equal(pip.state().volume,50);
el('dial').fire('pointerdown',{button:0,pointerId:1,clientX:80,clientY:100});
el('dial').fire('pointermove',{pointerId:1,clientX:80,clientY:40});
el('dial').fire('pointerup',{pointerId:1});
advance(50);
assert.equal(pip.state().volume,89);
w.fire('keydown',{target:el('dial'),key:'End'});
advance(100);
assert.equal(pip.state().volume,100);
const fullMeter=snap('Listening').subarray(195*width*2);
pip.tap(0);
advance(80);
assert.deepEqual(snap('Listening').subarray(195*width*2),fullMeter,'wing must clear meter');
advance(1650);
pip.tap(0);
advance(80);
assert.equal(rgbAt(snap('Typing'),131,215),0x77fc); // Highlighted left key.
el('type').fire('pointerdown',{button:0,pointerId:2});
advance(2800);
assert.equal(countPupil(snap('Flying')),0);
el('type').fire('lostpointercapture');
advance(3750);
assert.equal(el('telemetry').textContent,'NAV · 0 WPM');
el('nap').onclick();
advance(200);
assert.equal(pip.state().sleeping,true);
el('nap').onclick();
advance(200);
assert.equal(pip.state().sleeping,false);
el('layer').onclick();
advance(200);
assert.equal(pip.state().layer,'FN');
el('pause').onclick();
advance(200);
assert(pip.state().paused);
const old=snap('Paused');
advance(3000);
assert.deepEqual(old,Buffer.from(pip.snapshot()));
el('pause').onclick();
advance(250);
assert(!pip.state().paused);

for(const [key,face] of [['Enter','Winking'],[' ','Smitten'],['Backspace','Oops!'],['Escape','Dizzy']]){
  w.fire('keydown',{key});
  advance(120);
  const pic=snap(face);
  if(face==='Winking')assert(countPupil(pic)>0&&countPupil(pic)<countPupil(idle));
  else assert.equal(countPupil(pic),0);
  advance(960);
  snap('Curious');
}
for(const [button,face] of [[0,'Winking'],[1,'Dizzy'],[2,'Oops!']]){
  pip.click(button);
  advance(80);
  snap(face);
}
pip.sleep(true);
advance(80);
pip.point(-1,0);
advance(80);
snap('Curious');
pip.music(true,120);
advance(240);
const up=snap('Grooving');
pip.beat();
advance(40);
const down=snap('Grooving');
assert(!up.equals(down),'a beat must move Pip');
advance(27000);
assert(!pip.state().sleeping);
snap('Grooving');
pip.tap(0,' ');
advance(120);
assert(headphonePixels(snap('Smitten'),0)>350);
pip.sleep(true);
advance(120);
assert(!pip.state().playing);
snap('Asleep');

async function checkPlayer(){
  await el('play').onclick();
  advance(120);
  snap('Grooving');
  assert.equal(pip.state().source,'demo');
  const peak=demo.reduce((a,b)=>Math.max(a,Math.abs(b)),0);
  assert(peak>.1&&peak<=1,'loop must contain sound without clipping');
  pip.volume(24);
  assert.equal(gain,.24);
  el('play').onclick();
  assert(!pip.state().playing);
  await el('file').onchange({target:{files:[{name:'Test.wav'}]}});
  assert.equal(pip.state().source,'file');
  assert(!song.paused);
  level=180;
  advance(120);
  assert(!pip.state().sleeping);
  song.fire('ended');
  assert(!pip.state().playing);
  await el('demo').onclick();
  assert.equal(pip.state().source,'demo');
  pip.pause(true);
  assert(!pip.state().playing);
}
checkPlayer().then(()=>{
  // Two bars at 108 BPM, captured from the same packed LCD buffer as the
  // studio still. Trigger the Space reaction on the third beat.
  if(process.env.PIP_LOOP){
    pip.pause(false);
    pip.layer(0);
    pip.sleep(false);
    pip.music(true,108);
    const frames=[];
    for(let i=0;i<Math.round(8*60*25/108);i++){
      if(i===28)pip.tap(1,' ');
      advance(40);
      frames.push(Buffer.from(pip.snapshot()));
    }
    fs.writeFileSync(process.env.PIP_LOOP,Buffer.concat(frames));
    pip.music(false);
  }
  if(process.env.PIP_FRAME) fs.writeFileSync(process.env.PIP_FRAME,idle);
  if(process.env.PIP_MUSIC_FRAME) fs.writeFileSync(process.env.PIP_MUSIC_FRAME,musicFrame);
  console.log('Frame cadence, RGB565 byte mapping, keyboard, pointer, music and sleep behavior passed.');
}).catch(error=>{console.error(error);process.exitCode=1});
