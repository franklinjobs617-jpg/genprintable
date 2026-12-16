// Keep settings within the editor. A hidden mobile panel must not intercept tab focus.
(() => {
    const panel = document.getElementById('sidebar-drawer');
    const shade = document.getElementById('backdrop');
    const toggle = document.getElementById('settings-toggle');
    const done = panel.querySelector('.sheet-done');
    const wide = matchMedia('(min-width: 1024px)');
    const background = document.querySelectorAll('body > header, main');
    function display(open) {
        panel.classList.toggle('mobile-drawer-open', open);
        panel.classList.toggle('mobile-drawer-closed', !open);
        panel.inert = !wide.matches && !open;
        shade.classList.toggle('hidden', !open);
        toggle.setAttribute('aria-expanded', String(open));
        for (const region of background) region.inert = open;
    }
    window.toggleDrawer = () => {
        if (wide.matches) return;
        const open = toggle.getAttribute('aria-expanded') !== 'true';
        display(open);
        (open ? done : toggle).focus({preventScroll:true});
    };
    panel.addEventListener('keydown', event => {
        if (event.key === 'Escape' && !wide.matches) window.toggleDrawer();
    });
    wide.addEventListener('change', () => display(false));
    display(false);
})();
