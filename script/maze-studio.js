// GenPrintable. Each newly visited square has exactly one parent. The path
// from the exit back to the root is also the solution on the printed sheet.
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const canvas = $('maze'), status = $('maze-status');
  const outputs = document.querySelectorAll('[data-export], #solve, #show-route');
  let board, showing = false, ready = false;
  function make(cols, rows, entry) {
    const total = cols * rows, vertical = entry === 'vertical';
    const left = entry === 'horizontal' ? Math.floor(rows / 2) * cols : 0;
    const start = vertical ? Math.floor(cols / 2) : left;
    const end = vertical ? total - cols + start : entry === 'horizontal' ? left + cols - 1 : total - 1;
    const parents = new Int32Array(total).fill(-1);
    const stack = [start];
    parents[start] = start;
    let visited = 1;
    while (stack.length) {
      const at = stack[stack.length - 1], x = at % cols;
      const candidates = [at - cols, at + cols];
      if (x) candidates.push(at - 1);
      if (x < cols - 1) candidates.push(at + 1);
      const next = candidates.filter(i => parents[i] === -1);
      if (!next.length) { stack.pop(); continue; }
      const pick = next[Math.floor(Math.random() * next.length)];
      parents[pick] = at;
      stack.push(pick);
      visited++;
    }
    const route = [end];
    while (route[route.length - 1] !== start && route.length <= total)
      route.push(parents[route[route.length - 1]]);
    if (visited !== total || route.length > total) throw Error('Try generating a new maze.');
    return {cols, rows, entry, vertical, start, end, route, parents};
  }

  function paint(c, solved) {
    const {cols, rows, vertical, start, end, route, parents} = board;
    c.width = 2100;
    c.height = 2970;
    const ctx = c.getContext('2d');
    ctx.fillStyle = '#fff';
    ctx.fillRect(0, 0, c.width, c.height);
    const cell = Math.min(1570 / cols, 2200 / rows);
    const w = cell * cols, h = cell * rows;
    function text(label, x, y, size, width = 1830, color = '#183947') {
      ctx.fillStyle = color;
      ctx.font = 'bold ' + size + 'px Arial, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(label, x, y, width);
    }
    text('GENPRINTABLE     /     ' + (solved ? 'ANSWER KEY' : 'MAZE STUDIO'), 1050, 155, 38);
    text($('input-title').value.trim() || 'Maze Challenge', 1050, 275, 89);
    text($('input-subtitle').value.trim(), 1050, 353, 45);
    text(cols + ' × ' + rows + '     /     genprintable.com', 1050, 2830, 38);
    ctx.translate((2100 - w) / 2, (3080 - h) / 2);
    const x = i => (i % cols + .5) * cell;
    const y = i => (Math.floor(i / cols) + .5) * cell;
    const open = (i, j) => parents[i] === j || parents[j] === i;
    const line = (u, v, a, b) => { ctx.moveTo(u, v); ctx.lineTo(a, b); };
    ctx.lineCap = 'square';
    ctx.lineWidth = Math.min(cell * .29, Math.max(2, +$('wall-size').value));
    ctx.strokeStyle = $('color').value;
    ctx.beginPath();
    for (let i = 0; i < parents.length; i++) {
      const a = (i % cols) * cell, b = Math.floor(i / cols) * cell;
      if (i < cols && !(vertical && i === start)) line(a,b,a+cell,b);
      if (!(i % cols) && !(!vertical && i === start)) line(a,b,a,b+cell);
      if (i % cols === cols - 1 ? vertical || i !== end : !open(i,i+1))
        line(a+cell,b,a+cell,b+cell);
      if (i >= parents.length - cols ? !vertical || i !== end : !open(i,i+cols))
        line(a,b+cell,a+cell,b+cell);
    }
    ctx.stroke();
    const head = vertical ? [x(start), -24] : [-24, y(start)];
    const tail = vertical ? [x(end), h+24] : [w+24, y(end)];
    if (solved) {
      ctx.lineCap = ctx.lineJoin = 'round';
      ctx.strokeStyle = $('solveColor').value;
      ctx.lineWidth = Math.min(cell * .28, 16);
      ctx.beginPath();
      ctx.moveTo(...tail);
      for (const i of route) ctx.lineTo(x(i), y(i));
      ctx.lineTo(...head);
      ctx.stroke();
    }
    text(vertical ? 'START ↓' : 'START →', vertical ? x(start) : -96, vertical ? -51 : y(start)+12, 35, 140);
    text(vertical ? '↓ END' : '→ END', vertical ? x(end) : w+96, vertical ? h+80 : y(end)+12, 35, 142);
  }

  function refresh(force = false) {
    ready = false;
    outputs.forEach(b => b.disabled = true);
    try {
      const cols = +$('width').value, rows = +$('height').value, entry = $('entry').value;
      if (!['width','height','wall-size'].every(id => $(id).value && $(id).checkValidity()))
        throw Error('Choose 3–200 whole rows and columns and a positive wall thickness.');
      for (const id of ['color','solveColor']) {
        const hex = $(id).value;
        if (!/^#[0-9a-f]{6}$/i.test(hex) || [1,3,5].every(n => parseInt(hex.slice(n,n+2),16) > 215))
          throw Error('Use a darker six-digit hex color so the page prints clearly.');
      }
      if (force || !board || cols !== board.cols || rows !== board.rows || entry !== board.entry) {
        board = make(cols, rows, entry);
        showing = false;
      }
      paint(canvas, showing);
      ready = true;
      for (const b of outputs) b.disabled = b.dataset.export?.includes('pdf') && !window.jspdf;
      $('solve').textContent = showing ? 'Hide' : 'Solve';
      $('show-route').textContent = showing ? 'Hide route' : 'Solve';
      $('show-route').setAttribute('aria-pressed', String(showing));
      status.textContent = 'A4 · ' + cols + ' × ' + rows + (showing ? ' · Previewing answer' : ' · Puzzle ready') +
        (Math.max(cols, rows) > 65 ? ' · Very fine lines. Use a smaller grid for pencil work.' : '') +
        (window.jspdf ? '' : ' · PDF library unavailable. Save PNG or reload.');
    } catch (error) { status.textContent = error.message + ' Export paused.'; }
    $('settings-status').textContent = status.textContent;
  }

  function save(kind) {
    if (!ready) return;
    if (kind === 'png') {
      const link = document.createElement('a');
      link.download = showing ? 'maze-answer.png' : 'maze.png';
      link.href = canvas.toDataURL();
      link.click();
      return;
    }
    if (!window.jspdf) return;
    const doc = new window.jspdf.jsPDF({unit:'mm', format:'a4', compress:true});
    const paper = document.createElement('canvas');
    for (const [i, answer] of (kind === 'pdf-pair' ? [false,true] : [kind === 'pdf-key']).entries()) {
      if (i) doc.addPage();
      paint(paper, answer);
      doc.addImage(paper.toDataURL('image/png'), 'PNG', 0, 0, 210, 297);
    }
    doc.save(kind === 'pdf-pair' ? 'maze-with-answer.pdf' : kind === 'pdf-key' ? 'maze-answer.pdf' : 'maze.pdf');
  }
  document.querySelectorAll('[data-export]').forEach(b => b.onclick = () => save(b.dataset.export));
  for (const id of ['solve','show-route']) $(id).onclick = () => { showing = !showing; refresh(); };
  $('easy-maze').onclick = () => {
    $('width').value = $('height').value = '8';
    $('entry').value = 'horizontal';
    refresh(true);
  };
  for (const id of ['create-maze','quick-generate']) $(id).onclick = () => refresh(true);
  for (const id of ['input-title','input-subtitle','height','width','wall-size','entry','color','solveColor','picker-wall','picker-path'])
    $(id).addEventListener('input', () => refresh());
  refresh(true);
})();
