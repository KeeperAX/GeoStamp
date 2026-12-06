const menu = document.querySelector('.paper-menu');
const papers = menu.querySelectorAll('input[name="paper"]');
const paperKey = 'geostamp.paper.' + document.body.dataset.profile;

try {
    const savedPaper = localStorage.getItem(paperKey);
    for (const paper of papers) {
        if (paper.value === savedPaper) paper.checked = true;
    }
} catch {
    // Paper selection also works through CSS when storage is disabled.
}

menu.addEventListener('change', (event) => {
    try {
        localStorage.setItem(paperKey, event.target.value);
    } catch {
        // Keep the selected paper for this page.
    }
});

document.addEventListener('click', (event) => {
    if (!menu.contains(event.target)) menu.open = false;
});

menu.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') {
        menu.open = false;
        menu.querySelector('summary').focus();
    }
});
