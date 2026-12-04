(() => {
    const html = document.documentElement;
    const theme = document.querySelector('.gp-theme');
    const disclosures = [...document.querySelectorAll('.gp-disclosure')];
    let preference;
    try {
        preference = localStorage.getItem('theme');
    } catch {
        // Site navigation works with storage disabled.
    }
    const setTheme = (dark) => {
        html.classList.toggle('dark', dark);
        theme.setAttribute('aria-pressed', String(dark));
    };
    setTheme(preference ? preference === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches);
    theme.hidden = false;
    theme.addEventListener('click', () => {
        const dark = !html.classList.contains('dark');
        setTheme(dark);
        try {
            localStorage.setItem('theme', dark ? 'dark' : 'light');
        } catch {
            // Apply the session's choice even without storage.
        }
    });

    for (const disclosure of disclosures) {
        disclosure.addEventListener('toggle', () => {
            if (!disclosure.open) return;
            for (const other of disclosures) {
                if (other !== disclosure) other.open = false;
            }
        });
        disclosure.addEventListener('keydown', (event) => {
            if (event.key !== 'Escape' || !disclosure.open) return;
            disclosure.open = false;
            disclosure.querySelector('summary').focus();
        });
    }
    document.addEventListener('pointerdown', (event) => {
        for (const disclosure of disclosures) {
            if (disclosure.open && !disclosure.contains(event.target)) disclosure.open = false;
        }
    });
    const year = document.querySelector('[data-gp-year]');
    if (year) year.textContent = String(Math.max(Number(year.textContent), new Date().getFullYear()));
})();
