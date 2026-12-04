const winterScene = document.querySelector('.winter-home');
if (winterScene && new Date().getMonth() === 11) {
    winterScene.dataset.motion = 'intro';
}
