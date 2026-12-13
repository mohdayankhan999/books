const palette = document.querySelector('select');
try { palette.value = localStorage.getItem('palette') || 'paper'; } catch {}
function applyPalette() { document.documentElement.dataset.theme = palette.value; }
applyPalette();
palette.onchange = () => { applyPalette(); try { localStorage.setItem('palette', palette.value); } catch {} };
const search = document.querySelector('input');
if (search) search.oninput = () => {
  for (const link of document.querySelectorAll('nav a')) link.hidden = !link.textContent.toLowerCase().includes(search.value.toLowerCase());
};
const resume = document.querySelector('#resume');
try {
  if (resume && localStorage.readerPosition) {
    const saved = JSON.parse(localStorage.readerPosition);
    const target = new URL(saved.url);
    if (target.origin === location.origin && target.pathname.startsWith('/books/')) {
      resume.href = target.href;
      resume.textContent = 'Continue reading · ' + saved.title;
    }
  }
  if (document.querySelector('article')) {
    const observer = new IntersectionObserver(entries => {
      const page = entries.find(entry => entry.isIntersecting);
      if (page) localStorage.readerPosition = JSON.stringify({url: location.href.split('#')[0] + '#' + page.target.id, title: document.title});
    });
    document.querySelectorAll('article section').forEach(page => observer.observe(page));
  }
} catch {}
