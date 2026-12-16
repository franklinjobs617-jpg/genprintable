(() => {
    const theme = document.getElementById('theme-toggle');
    const root = document.documentElement;
    if (localStorage.theme === 'dark' || (!('theme' in localStorage) && matchMedia('(prefers-color-scheme: dark)').matches)) {
        root.classList.add('dark');
    }
    theme.addEventListener('click', () => {
        localStorage.theme = root.classList.toggle('dark') ? 'dark' : 'light';
    });

    const drawer = document.getElementById('sidebar-drawer');
    const backdrop = document.getElementById('backdrop');
    const editButton = document.getElementById('trace-edit');
    const desktop = matchMedia('(min-width: 1024px)');
    const text = document.getElementById('inputText');
    function updateDrawer(open) {
        drawer.classList.toggle('translate-y-full', !open);
        backdrop.classList.toggle('hidden', !open);
        drawer.inert = !desktop.matches && !open;
        for (const region of document.querySelectorAll('header,main')) region.inert = open;
        editButton.setAttribute('aria-expanded', String(open));
    }
    window.toggleDrawer = () => {
        const open = drawer.classList.contains('translate-y-full');
        updateDrawer(open);
        if (open) drawer.querySelector('[aria-label="Close worksheet settings"]').focus();
        else editButton.focus();
    };
    drawer.addEventListener('keydown', event => {
        if (event.key === 'Escape' && !desktop.matches) window.toggleDrawer();
    });
    desktop.addEventListener('change', () => updateDrawer(false));
    updateDrawer(false);

    const preview = document.getElementById('tracingCanvas');
    const copy = document.getElementById('lineCopies');
    const split = document.getElementById('perLearner');
    const together = document.getElementById('together');
    const summary = document.getElementById('layoutSummary');
    const learner = document.getElementById('learnerPreview');
    const paperInput = document.getElementById('paperSize');
    const sizeInput = document.getElementById('fontSizeRange');
    const sizeLabel = document.getElementById('sizeLabel');
    const markInput = document.getElementById('letterMarks');
    const empty = document.getElementById('addCopyLine');
    const status = document.getElementById('worksheetStatus');
    const previous = document.getElementById('pagePrev');
    const next = document.getElementById('pageNext');
    const download = document.getElementById('downloadBtn');
    const exportStatus = document.getElementById('export-status');
    const retry = document.getElementById('retry-export');

    const papers = {
        a4: { label: 'A4', width: 794, height: 1123, format: 'a4' },
        letter: { label: 'US Letter', width: 816, height: 1056, format: 'letter' }
    };
    const fonts = {
        print: '"Andika", sans-serif',
        modern: '"Edu SA Beginner", sans-serif',
        cursive: '"Edu VIC WA NT Beginner", cursive'
    };
    const maxPages = 12;
    let fontStyle = 'print';
    let guideType = 'three';
    let layout;
    let pageIndex = 0;
    let ready = false;
    let exporting = false;

    function setButtonState(buttons, selected) {
        for (const button of buttons) {
            button.classList.toggle('active', button === selected);
            button.classList.toggle('bg-brand-100', button === selected);
            button.classList.toggle('text-brand-700', button === selected);
            button.setAttribute('aria-pressed', String(button === selected));
        }
    }
    window.setOption = (key, value, button) => {
        if (key === 'fontStyle') fontStyle = value;
        else guideType = value;
        for (const b of button.parentElement.querySelectorAll('button')) {
            b.classList.remove('bg-white', 'text-brand-600', 'shadow-sm', 'dark:bg-slate-700', 'dark:text-white', 'border-brand-500', 'bg-brand-50', 'dark:bg-slate-900/30', 'dark:text-brand-300');
        }
        setButtonState(button.parentElement.querySelectorAll('button'), button);
        update();
        if (key === 'fontStyle') loadHandwritingFont();
    };
    document.querySelectorAll('.font-btn,.guide-btn').forEach(button => {
        button.setAttribute('aria-pressed', String(button.classList.contains('active')));
    });
    window.quickFill = type => {
        const examples = { name: 'Avery', words: 'look\nplay\nwith', blank: '\n\n\n\n' };
        text.value = examples[type];
        (type === 'name' ? split : together).checked = true;
        pageIndex = 0;
        copy.value = type === 'name' ? '3' : '1';
        update();
    };

    function loadHandwritingFont() {
        return document.fonts.load(`64px ${fonts[fontStyle]}`).then(update, update);
    }

    function buildLayout() {
        const paper = papers[paperInput.value];
        const size = Number(sizeInput.value);
        const font = fonts[fontStyle];
        const margin = 58;
        const available = paper.width - 2 * margin;
        const ctx = preview.getContext('2d');
        ctx.font = `${size}px ${font}`;
        const copies = Math.max(1, Math.min(10, Math.trunc(Number(copy.value)) || 1));
        const rows = [], pages = [], learners = [];
        const separate = split.checked;
        let problem = '';
        const rowHeight = Math.max(69, Math.ceil(size * (guideType === 'four' ? 1.79 : 1.58)));
        let fit = false;
        function wrap(line) {
            if (!line.trim()) return [''];
            const result = [];
            let row = '';
            for (const word of line.trim().split(/\s+/u)) {
                const joined = row ? row + ' ' + word : word;
                if (row && ctx.measureText(joined).width > available) {
                    result.push(row);
                    row = word;
                } else row = joined;
            }
            result.push(row);
            return result;
        }
        for (const source of text.value.split('\n')) {
            if (separate && !source.trim()) continue;
            const lines = wrap(source);
            for (let repetition = 0; repetition < copies; repetition++) {
                for (const line of lines) {
                    const width = ctx.measureText(line).width;
                    const reduced = width > available ? Math.max(22, Math.floor(size * available / width)) : size;
                    if (width > available) fit = true;
                    rows.push({ text: line, size: reduced });
                }
            }
            if (empty.checked && source.trim()) rows.push({ text: '', size });
            if (separate) {
                learners.push(source.trim());
                pages.push(rows.splice(0));
            }
        }
        const pageRows = Math.max(1, Math.floor((paper.height - 142) / rowHeight));
        if (separate) {
            if (!pages.length) {
                problem = 'Enter a nickname or choose Blank lines for handwriting practice.';
                pages.push([]);
            } else if (pages.some(group => group.length > pageRows)) {
                problem = 'A learner needs more than one sheet. Reduce copies or font size to fit ' + pageRows + ' rows.';
            }
        } else {
            for (let i = 0; i < rows.length; i += pageRows) pages.push(rows.slice(i, i + pageRows));
        }
        if (pages.length > maxPages) problem = 'Split your list into batches of up to ' + maxPages + ' pages.';
        if (!separate && guideType === 'none' && !text.value.trim()) problem = 'Choose writing guides or enter a word.';
        return { paper, size, font, margin, available, rowHeight, pages, fit, marks: markInput.value, guide: guideType,
                 learners, separate, problem };
    }

    let mask;
    let dotTile;
    function drawPage(canvas, current, index, density = 1) {
        const { paper, margin, available, rowHeight, font, guide, marks, size } = current;
        canvas.width = paper.width * density;
        canvas.height = paper.height * density;
        const ctx = canvas.getContext('2d');
        ctx.scale(density, density);
        ctx.fillStyle = '#fff';
        ctx.fillRect(0, 0, paper.width, paper.height);
        ctx.fillStyle = '#253a35';
        ctx.font = 'bold 22px sans-serif';
        ctx.fillText('Name tracing practice', margin, 49);
        ctx.font = '12px sans-serif';
        ctx.fillText('Trace the letters slowly. Use an empty row to try on your own.', margin, 72, available);
        if (!mask) mask = document.createElement('canvas');
        mask.width = available * density;
        mask.height = Math.ceil(size * 1.48) * density;
        const pattern = mask.getContext('2d');
        pattern.scale(density, density);
        for (const [i, row] of current.pages[index].entries()) {
            const top = 92 + i * rowHeight;
            const baseline = top + size;
            if (guide !== 'none') {
                for (const [offset, dashed] of [[0, false], [.52, true], [1, false], ...(guide === 'four' ? [[1.30, false]] : [])]) {
                    const y = top + offset * size;
                    ctx.strokeStyle = offset === 1 ? '#66746e' : '#b4c0bc';
                    ctx.setLineDash(dashed ? [5, 5] : []);
                    ctx.beginPath();
                    ctx.moveTo(margin, y);
                    ctx.lineTo(margin + available, y);
                    ctx.stroke();
                }
                ctx.setLineDash([]);
            }
            if (!row.text.trim()) continue;
            if (marks === 'light') {
                ctx.font = `${row.size}px ${font}`;
                ctx.fillStyle = '#9ba6a2';
                ctx.fillText(row.text, margin, baseline, available);
            } else {
                pattern.clearRect(0, 0, available, mask.height / density);
                pattern.font = `${row.size}px ${font}`;
                pattern.fillText(row.text, 0, size, available);
                pattern.globalCompositeOperation = 'source-in';
                if (!dotTile) dotTile = document.createElement('canvas');
                const period = Math.round(Math.max(3, Math.min(5, row.size / 12)) * density);
                if (dotTile.width !== period || dotTile.height !== period) {
                    dotTile.width = dotTile.height = period;
                    const dots = dotTile.getContext('2d');
                    dots.fillStyle = '#667771';
                    dots.beginPath();
                    dots.arc(period / 2, period / 2, period * .31, 0, 2 * Math.PI);
                    dots.fill();
                }
                pattern.save();
                pattern.setTransform(1, 0, 0, 1, 0, 0);
                pattern.fillStyle = pattern.createPattern(dotTile, 'repeat');
                pattern.fillRect(0, 0, mask.width, mask.height);
                pattern.restore();
                pattern.globalCompositeOperation = 'source-over';
                ctx.drawImage(mask, margin, top, available, mask.height / density);
            }
        }
        ctx.fillStyle = '#53625c';
        ctx.font = '11px sans-serif';
        ctx.fillText(`GenPrintable.com   •   ${index + 1} / ${current.pages.length}`, margin, paper.height - 34);
    }

    function render() {
        preview.parentElement.hidden = Boolean(layout.problem);
        if (!layout.problem) drawPage(preview, layout, pageIndex);
        learner.textContent = layout.problem ? '' : layout.separate
            ? 'Learner ' + (pageIndex + 1) + ' · ' + layout.learners[pageIndex]
            : 'Shared practice sheet';
        document.querySelector('.trace-preview-title').hidden = Boolean(layout.problem);
        preview.parentElement.style.setProperty('--trace-paper-ratio', layout.paper.width / layout.paper.height);
        previous.disabled = pageIndex === 0;
        next.disabled = pageIndex >= layout.pages.length - 1;
        status.textContent = `Page ${pageIndex + 1} of ${layout.pages.length}` + (layout.fit ? ' · Long text resized' : '');
        download.disabled = !ready || exporting || Boolean(layout.problem);
    }
    function update() {
        layout = buildLayout();
        pageIndex = Math.min(pageIndex, layout.pages.length - 1);
        sizeLabel.textContent = layout.size;
        render();
        const count = layout.pages.length;
        const info = (layout.separate ? layout.learners.length + (count === 1 ? ' learner · ' : ' learners · ') : 'Shared practice · ')
            + count + (count === 1 ? ' page' : ' pages');
        summary.textContent = layout.problem || (layout.separate ? info + ' · Blank lines skipped.' : 'Entries will print together. Use this for word lists.');
        if (ready && !exporting) exportStatus.textContent = layout.problem || layout.paper.label + ' PDF · ' + info;
    }
    [text, copy, paperInput, sizeInput, empty, markInput, split, together].forEach(field =>
        field.addEventListener('input', () => {
            if (field === text || field === split || field === together) pageIndex = 0;
            update();
        }));
    previous.addEventListener('click', () => { pageIndex--; render(); });
    next.addEventListener('click', () => { pageIndex++; render(); });

    function prepareExport() {
        retry.hidden = true;
        exportStatus.textContent = 'Preparing PDF export…';
        const library = document.createElement('script');
        library.src = '/script/vendor/jspdf-2.5.1.umd.min.js';
        let finished = false;
        function complete(success) {
            if (finished) return;
            finished = true;
            clearTimeout(timeout);
            ready = success;
            retry.hidden = success;
            if (success) update();
            else {
                library.remove();
                exportStatus.textContent = 'PDF export could not load. Your worksheet is still here.';
            }
        }
        const timeout = setTimeout(() => complete(false), 15000);
        library.onload = () => complete(typeof window.jspdf?.jsPDF === 'function');
        library.onerror = () => complete(false);
        document.head.appendChild(library);
    }

    retry.addEventListener('click', prepareExport);
    download.addEventListener('click', async () => {
        exporting = true;
        download.disabled = true;
        exportStatus.textContent = 'Creating your PDF…';
        try {
            await loadHandwritingFont();
            const current = buildLayout();
            if (current.problem) throw new Error(current.problem);
            const pdf = new window.jspdf.jsPDF({ orientation: 'portrait', unit: 'pt', format: current.paper.format, compress: true });
            const image = document.createElement('canvas');
            for (let i = 0; i < current.pages.length; i++) {
                if (i > 0) pdf.addPage(current.paper.format);
                drawPage(image, current, i, 2);
                pdf.addImage(image.toDataURL('image/png'), 'PNG', 0, 0, pdf.internal.pageSize.getWidth(), pdf.internal.pageSize.getHeight(), undefined, 'FAST');
                await new Promise(resolve => requestAnimationFrame(resolve));
            }
            pdf.save(`genprintable-name-tracing-${current.paper.format}.pdf`);
            exportStatus.textContent = `${current.paper.label} worksheet downloaded.`;
        } catch {
            exportStatus.textContent = 'Could not create the PDF. Review your page count and try again.';
        } finally {
            exporting = false;
            render();
        }
    });
    update();
    loadHandwritingFont();
    prepareExport();
})();
