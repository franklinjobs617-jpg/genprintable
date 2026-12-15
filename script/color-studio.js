// GenPrintable • browser-only region map and numbered stencil.
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const each = (selector, fn) => document.querySelectorAll(selector).forEach(fn);
  const status = text => { $('feedback').textContent = text; };
  const source = $('img-canvas'), sample = $('initial');
  const hex = rgb => '#' + rgb.map(x => x.toString(16).padStart(2,'0')).join('');
  const rgb = str => str.slice(1).match(/../g).map(v => parseInt(v,16));
  let colors = [], revision = 0;
  function show(name) {
    each('.paper canvas', c => c.hidden = c.id !== name+'-canvas');
    each('[data-view]', b => b.setAttribute('aria-pressed', String(b.dataset.view === name)));
    sample.hidden = true;
  }
  function paint(canvas,w,h) {
    canvas.width=w;
    canvas.height=h;
    const ctx=canvas.getContext('2d',{willReadFrequently:canvas===source});
    ctx.fillStyle='white';
    ctx.fillRect(0,0,w,h);
    return ctx;
  }
  function edit() {
    each('[data-save],[data-view]:not([data-view="img"])', b => b.disabled = true);
    show('img');
    $('swatches').replaceChildren();
    colors.forEach((color,i) => {
      const b=document.createElement('button');
      b.textContent=String(i+1);
      b.style.background=color;
      const [r,g,blue]=rgb(color);
      b.style.color=3*r+6*g+blue > 1410 ? '#000' : '#fff';
      b.setAttribute('aria-label','Remove color '+(i+1)+' '+color);
      b.onclick=() => { colors.splice(i,1); edit(); };
      $('swatches').append(b);
    });
    $('generate').disabled=colors.length<2;
    status(colors.length+' colors selected. Choose 2 to 12 colors and generate your sheet.');
  }
  function add(color) {
    if (colors.includes(color)) return status('That color is already in your palette.');
    if (colors.length>=12) return status('Remove a color before adding another.');
    colors.push(color);
    edit();
  }
  function load(img) {
    const scale=Math.min(1,1600/Math.max(img.naturalWidth,img.naturalHeight));
    const w=Math.max(1,Math.round(img.naturalWidth*scale)),h=Math.max(1,Math.round(img.naturalHeight*scale));
    const ctx=paint(source,w,h);
    ctx.drawImage(img,0,0,w,h);
    return ctx;
  }
  function score(a,b) {
    const r=a[0]-b[0], g=a[1]-b[1], blue=a[2]-b[2];
    return 3*r*r+5*g*g+2*blue*blue;
  }

  // Quantize frequent colors first. Favor well-separated secondary shades.
  function suggest(ctx) {
    const {width:w,height:h}=ctx.canvas;
    const data=ctx.getImageData(0,0,w,h).data;
    const counts=new Map();
    for(let i=0;i<data.length;i+=4*Math.max(1,Math.floor(w*h/30000))) {
      const color=hex([data[i],data[i+1],data[i+2]].map(v=>Math.min(255,Math.round(v/24)*24)));
      counts.set(color,(counts.get(color)||0)+1);
    }
    const shades=Array.from(counts,([color,n])=>({color,n,channels:rgb(color),dist:1e6}));
    const chosen=[];
    for(let i=0;i<6;i++){
      let best=null, max=0;
      for(const item of shades) {
        const rank=item.dist*Math.sqrt(item.n);
        if(rank>max){max=rank; best=item;}
      }
      if(!best || best.dist<1750) break;
      chosen.push(best.color);
      for(const item of shades) item.dist=Math.min(item.dist,score(item.channels,best.channels));
    }
    return chosen;
  }
  function mapRegions(w,h) {
    const small=paint(document.createElement('canvas'),w,h);
    small.drawImage(source,0,0,w,h);
    const data=small.getImageData(0,0,w,h).data;
    const palette=colors.map(rgb);
    const map=new Uint8Array(w*h);
    for(let i=0;i<map.length;i++) {
      const v=[data[4*i],data[4*i+1],data[4*i+2]];
      let min=Infinity;
      palette.forEach((color,k)=>{
        const d=score(v,color);
        if(d<min){min=d; map[i]=k;}
      });
    }
    const around=i=>{
      const a=[];
      if(i>=w) a.push(i-w);
      if(i+w<map.length) a.push(i+w);
      if(i%w) a.push(i-1);
      if(i%w<w-1) a.push(i+1);
      return a;
    };
    // Measure the distance to the closest edge of the same region in grid
    // steps. Grow a core outwards to absorb islands too narrow for digits.
    const depth=new Uint16Array(map.length);
    const queue=[];
    for(let i=0;i<map.length;i++) {
      const n=around(i);
      if(n.length<4 || n.some(j=>map[i]!==map[j])) {depth[i]=1; queue.push(i);}
    }
    for(let k=0;k<queue.length;k++) {
      const i=queue[k];
      for(const j of around(i)) if(!depth[j]){depth[j]=depth[i]+1;queue.push(j);}
    }
    const seen=new Uint8Array(map.length), order=[], labels=[];
    const minDepth=colors.length<10 ? 4 : 5;
    for(let i=0;i<map.length;i++) {
      if(seen[i])continue;
      const region=[i];
      seen[i]=1;
      let anchor=i;
      for(let k=0;k<region.length;k++) {
        const at=region[k];
        if(depth[at]>depth[anchor]) anchor=at;
        for(const j of around(at)) if(!seen[j] && map[j]===map[i]){
          seen[j]=1; region.push(j);
        }
      }
      if(depth[anchor]>=minDepth){
        labels.push({anchor,shade:map[anchor]});
        for(const j of region) order.push(j);
      }
    }
    seen.fill(0);
    for(const i of order) seen[i]=1;
    for(let k=0;k<order.length;k++) {
      const at=order[k];
      for(const j of around(at)) if(!seen[j]){
        seen[j]=1;
        map[j]=map[at];
        order.push(j);
      }
    }
    return {labels,map};
  }
  function generate() {
    edit();
    if(colors.length<2) return;
    const width=+$('widthSlider').value, ratio=source.height/source.width;
    const height=Math.round(width*ratio);
    const w=Math.round(174/Math.max(1,ratio)), h=Math.round(w*ratio);
    const {labels,map}=mapRegions(w,h);
    const used=Array.from(new Set(labels.map(l=>l.shade))).sort((a,b)=>a-b);
    if(used.length<2) return status('Only one paintable color remains. Choose a simpler image or more contrasting colors.');
    const outline=paint($('outline-canvas'),width,height), filled=paint($('filled-canvas'),width,height);
    const x=n=>Math.round(n*width/w), y=n=>Math.round(n*height/h);
    const shade=Math.round(225-2.25*Number($('darknessSlider').value));
    outline.strokeStyle='rgb('+[shade,shade,shade].join(',')+')';
    outline.lineWidth=Math.max(1,width/950);
    outline.beginPath();
    for(let i=0;i<map.length;i++) {
      const col=i%w,row=Math.floor(i/w);
      filled.fillStyle=colors[map[i]];
      filled.fillRect(x(col),y(row),x(col+1)-x(col),y(row+1)-y(row));
      if(col && map[i-1]!==map[i]){outline.moveTo(x(col),y(row));outline.lineTo(x(col),y(row+1));}
      if(row && map[i-w]!==map[i]){outline.moveTo(x(col),y(row));outline.lineTo(x(col+1),y(row));}
    }
    outline.stroke();
    outline.strokeRect(0,0,width,height);
    outline.font='bold '+Math.max(8,Math.round(width/w*3.1))+'px Arial';
    outline.textAlign='center';
    outline.textBaseline='middle';
    outline.fillStyle='#20252d';
    for(const {anchor,shade} of labels)
      outline.fillText(String(shade+1),x(anchor%w+.5),y(Math.floor(anchor/w)+.5));
    const key=paint($('key-canvas'),800,125+95*used.length);
    key.fillStyle='#123938';
    key.font='bold 36px Arial';
    key.fillText('GenPrintable   /   Color key',40,66);
    used.forEach((k,row)=>{
      const top=104+95*row;
      key.fillStyle=colors[k];
      key.fillRect(148,top,345,72);
      key.strokeStyle='#556564';
      key.strokeRect(148,top,345,72);
      key.fillStyle='#1c3535';
      key.fillText(String(k+1),53,top+47);
      key.fillText(colors[k].toUpperCase(),544,top+47);
    });
    each('[data-save],[data-view]',b=>b.disabled=false);
    show('outline');
    status(used.length+' colors · '+labels.length+' numbered areas · '+width+' × '+height+' px');
  }
  async function preset(n) {
    const id=++revision;
    try {
      await sample.decode();
      if(id!==revision) return;
      load(sample);
      colors=n===4?['#f9e5ac','#efa75a','#8aa7b6','#293e45']:['#f9e5ac','#efa75a','#8aa7b6','#597d8b','#386071','#5c846f','#293e45'];
      generate();
    } catch { status('The example could not load. Choose your own image to begin.'); }
  }
  async function file(f) {
    if(!f)return;
    const id=++revision;
    const url=URL.createObjectURL(f);
    try {
      const image=new Image();
      image.src=url;
      await image.decode();
      if(id!==revision) return;
      const ratio=image.naturalWidth/image.naturalHeight;
      if(!Number.isFinite(ratio) || ratio>4 || ratio<.25) return status('Crop the long side before using this picture.');
      colors=suggest(load(image));
      edit();
    } catch {status('Cannot read this picture. Choose a JPG, PNG or WebP file.');}
    finally { URL.revokeObjectURL(url); }
  }
  source.onclick=event=>{
    const box=source.getBoundingClientRect();
    const x=Math.min(source.width-1,Math.max(0,Math.floor((event.clientX-box.left)*source.width/box.width)));
    const y=Math.min(source.height-1,Math.max(0,Math.floor((event.clientY-box.top)*source.height/box.height)));
    add(hex(Array.from(source.getContext('2d').getImageData(x,y,1,1).data).slice(0,3)));
  };
  $('choose').onclick=()=>$('fileBrowser').click();
  $('fileBrowser').onchange=e=>{file(e.target.files[0]);e.target.value='';};
  $('drop').ondragover=e=>e.preventDefault();
  $('drop').ondrop=e=>{e.preventDefault();file(e.dataTransfer.files[0]);};
  $('generate').onclick=generate;
  $('add').onclick=()=>add($('paint').value);
  $('clear').onclick=()=>{colors=[];edit();};
  $('reset').onclick=()=>{ $('widthSlider').value='800'; $('darknessSlider').value='72'; settings(); preset(7); };
  function settings(){
    $('pixels').textContent=$('widthSlider').value+' px';
    $('ink').textContent=$('darknessSlider').value+'%';
    edit();
  }
  $('widthSlider').oninput=$('darknessSlider').oninput=settings;
  each('[data-preset]',b=>b.onclick=()=>preset(+b.dataset.preset));
  each('[data-view]',b=>b.onclick=()=>show(b.dataset.view));
  each('[data-save]',b=>b.onclick=()=>{
    const a=document.createElement('a');
    a.download='genprintable-'+b.dataset.save+'.png';
    a.href=$(b.dataset.save+'-canvas').toDataURL('image/png');
    a.click();
  });
  $('theme').onclick=()=>document.documentElement.classList.toggle('night');
  preset(7);
})();
