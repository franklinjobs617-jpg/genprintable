const scene = document.querySelector('.winter-home');
const motion = scene?.querySelector('.winter-motion');
if (motion && new Date().getMonth() === 11) {
    const storageKey = 'genprintable-winter-motion';
    const reduced = matchMedia('(prefers-reduced-motion: reduce)');
    let enabled = true;
    try {
        enabled = localStorage.getItem(storageKey) !== 'off';
    } catch {
        // The control works for this visit even when storage is blocked.
    }
    const render = () => {
        scene.dataset.motion = enabled && !reduced.matches ? 'on' : 'off';
        motion.textContent = enabled ? 'Pause animation' : 'Play animation';
        motion.hidden = reduced.matches;
    };
    render();
    reduced.addEventListener('change', render);
    motion.addEventListener('click', () => {
        enabled = !enabled;
        render();
        try {
            localStorage.setItem(storageKey, enabled ? 'on' : 'off');
        } catch {
            // Keep the current in-page preference.
        }
    });
}
