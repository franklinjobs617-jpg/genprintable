// Layout in print pixels. Keep the original order and prioritize tightly
// spaced dots so that isolated labels have room to move out of their way.
window.DotLayout = (() => {
  const distance = (a,b) => Math.hypot(a.x-b.x,a.y-b.y);
  function spread(points, target, gap) {
    const kept = [];
    for (const p of points) {
      if (kept.every(q => distance(p,q) >= gap)) kept.push(p);
    }
    while (kept.length > target) {
      // Discard the least significant bend, retaining sharp corners.
      let best = Infinity, at = 0;
      kept.forEach((p,i) => {
        const a = kept[(i+kept.length-1)%kept.length], b = kept[(i+1)%kept.length];
        const loss = distance(a,p) + distance(b,p) - distance(a,b);
        if (loss < best) { best = loss; at = i; }
      });
      kept.splice(at,1);
    }
    while (kept.length >= 3 && kept.length < target) {
      let longest = 0, at = -1, mid;
      kept.forEach((p,i) => {
        const q = kept[(i+1)%kept.length], len = distance(p,q);
        if (len < gap * 2 || len <= longest) return;
        const half = { x:(p.x+q.x)/2, y:(p.y+q.y)/2 };
        if (kept.every(r => distance(r,half) >= gap)) {
          longest = len; at = i+1; mid = half;
        }
      });
      if (at === -1) break;
      kept.splice(at,0,mid);
    }
    return kept;
  }

  function place(ctx, dots, center, size, radius, label) {
    const queue = dots.map((p,i) => ({
      p, i, near: dots.reduce((min,q,j) => i === j ? min : Math.min(min,distance(p,q)), Infinity)
    })).sort((a,b) => a.near-b.near);
    ctx.save();
    ctx.font = 'bold ' + size + 'px Arial, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    const boxes = [], blocked = [];
    for (const {p,i,near} of queue) {
      const text = label(i), m = ctx.measureText(text);
      const w = Math.max(m.width/2, m.actualBoundingBoxLeft, m.actualBoundingBoxRight) + 9;
      const h = Math.max(size*.52, m.actualBoundingBoxAscent, m.actualBoundingBoxDescent) + 9;
      const start = Math.atan2(p.y-center.y,p.x-center.x);
      let found;
      // Require a clear border, gap from every dot and an unambiguous pairing.
      for (const extra of [0, 14, 30]) {
        if (found || near < 2*radius + 12) break;
        for (let k=0;k<32;k++) {
          const a = start + Math.ceil(k/2) * (k%2 ? 1 : -1) * Math.PI/16;
          const dx = Math.cos(a), dy = Math.sin(a);
          const offset = radius + 7 + Math.abs(dx)*w + Math.abs(dy)*h + extra;
          const x = p.x + dx*offset, y = p.y + dy*offset;
          if (x-w<142 || x+w>2338 || y-h<489 || y+h>3208) continue;
          if (boxes.some(b => Math.abs(b.x-x) < b.w+w && Math.abs(b.y-y) < b.h+h)) continue;
          if (dots.some(q => Math.hypot(Math.max(0,Math.abs(x-q.x)-w),Math.max(0,Math.abs(y-q.y)-h)) < radius+3
            || (q !== p && Math.hypot(x-q.x,y-q.y) <= offset+3))) continue;
          found = {x,y,w,h,text,i};
          break;
        }
      }
      if (found) boxes.push(found);
      else blocked.push(i);
    }
    ctx.lineJoin = 'round';
    ctx.lineWidth = 10;
    ctx.strokeStyle = '#fff';
    ctx.fillStyle = '#101820';
    for (const {text,x,y} of boxes) {
      ctx.strokeText(text,x,y);
      ctx.fillText(text,x,y);
    }
    ctx.strokeStyle = '#d03512';
    ctx.lineWidth = 6;
    for (const i of blocked) {
      ctx.beginPath();
      ctx.arc(dots[i].x,dots[i].y,radius+10,0,2*Math.PI);
      ctx.stroke();
    }
    ctx.restore();
    return blocked;
  }
  return {spread, place};
})();
