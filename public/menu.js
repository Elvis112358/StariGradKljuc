// Meni na telefonu; na širem ekranu su linkovi stalno vidljivi.
const button = document.querySelector('.menu'), nav = document.getElementById('nav');
const set = (open) => { nav.classList.toggle('open', open); button.setAttribute('aria-expanded', open); button.textContent = open ? 'Zatvori' : 'Meni'; };
button.onclick = () => set(!nav.classList.contains('open'));
nav.addEventListener('click', (e) => { if (e.target.closest('a')) set(false); });
document.addEventListener('pointerdown', (e) => { if (!e.target.closest('.top')) set(false); });
document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && nav.classList.contains('open')) { set(false); button.focus(); } });
