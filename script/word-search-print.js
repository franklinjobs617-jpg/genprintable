(() => {
    function makePage(pdf, puzzle, showAnswers) {
        const { grid, words, caseType, paths, directions, title } = puzzle;
        const width = pdf.internal.pageSize.getWidth();
        const height = pdf.internal.pageSize.getHeight();
        const margin = 38;
        const inner = width - margin * 2;
        const display = word => caseType === 'lowercase' ? word.toLowerCase() : word;
        const rows = grid.length;
        const cols = grid[0].length;

        pdf.setTextColor(20, 25, 32);
        pdf.setFont('helvetica', 'bold');
        pdf.setFontSize(9);
        pdf.text(showAnswers ? 'ANSWER KEY' : 'WORD SEARCH', margin, 43);
        pdf.setFontSize(24);
        const titleLines = pdf.splitTextToSize(title, inner).slice(0, 3);
        pdf.text(titleLines, margin, 74, { lineHeightFactor: 1.12 });
        const infoY = 96 + (titleLines.length - 1) * 27;
        pdf.setFont('helvetica', 'normal');
        pdf.setFontSize(10);
        pdf.text(showAnswers ? 'Check the marked words against the worksheet.' : directions, margin, infoY);
        if (!showAnswers) pdf.text('Name: ___________________________', margin, infoY + 18);

        const gridY = infoY + (showAnswers ? 19 : 36);
        pdf.setFontSize(11);
        const longest = Math.max(0, ...words.map(word => pdf.getTextWidth(display(word))));
        const bankCols = Math.min(4, Math.max(2, Math.floor(inner / (longest + 16))));
        const bankHeight = 35 + Math.ceil(words.length / bankCols) * 14;
        const cell = Math.min(inner / cols, (height - 60 - gridY - bankHeight) / rows, 46);
        const gridX = (width - cols * cell) / 2;
        const fontSize = Math.min(32, Math.floor(cell * 0.72));

        pdf.setDrawColor(145, 152, 159);
        pdf.setLineWidth(0.55);
        pdf.rect(gridX, gridY, cols * cell, rows * cell);
        if (showAnswers) {
            pdf.setDrawColor(220, 227, 232);
            pdf.setLineWidth(cell * 0.71);
            pdf.setLineCap(1);
            paths.forEach(({ r, c, endR, endC }) => {
                pdf.line(gridX + (c + 0.5) * cell, gridY + (r + 0.5) * cell,
                    gridX + (endC + 0.5) * cell, gridY + (endR + 0.5) * cell);
            });
        }
        pdf.setFont('courier', 'bold');
        pdf.setFontSize(fontSize);
        grid.forEach((row, r) => row.forEach(({ letter }, c) => {
            pdf.text(display(letter), gridX + (c + 0.5) * cell,
                gridY + (r + 0.5) * cell + fontSize * 0.33, { align: 'center' });
        }));

        const bankY = gridY + rows * cell + 24;
        pdf.setFont('helvetica', 'bold');
        pdf.setFontSize(9);
        pdf.text('WORD BANK', margin, bankY);
        pdf.setFont('helvetica', 'normal');
        pdf.setFontSize(11);
        words.forEach((word, index) => {
            const label = display(word);
            pdf.setFontSize(11);
            const labelWidth = pdf.getTextWidth(label);
            if (labelWidth > inner / bankCols - 12) pdf.setFontSize(11 * (inner / bankCols - 12) / labelWidth);
            pdf.text(label, margin + (index % bankCols) * (inner / bankCols),
                bankY + 18 + Math.floor(index / bankCols) * 14);
        });
        pdf.setTextColor(82, 91, 101);
        pdf.setFontSize(8);
        pdf.text('GenPrintable.com  /  Word Search Generator', margin, height - 25);
    }

    window.saveWordSearchPdf = (puzzle, format, contents) => {
        const pdf = new window.jspdf.jsPDF({ orientation: 'portrait', unit: 'pt', format });
        pdf.setProperties({ title: puzzle.title, creator: 'GenPrintable.com' });
        makePage(pdf, puzzle, contents === 'key');
        if (contents === 'pack') {
            pdf.addPage();
            makePage(pdf, puzzle, true);
        }
        const name = puzzle.title.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'word-search';
        pdf.save(`${name}-${format}-${contents}.pdf`);
    };
})();
