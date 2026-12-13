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
} catch {}

const pages = Array.from(document.querySelectorAll('article section[id^="page-"]'));
if (pages.length) {
  // The next page can enter the viewport while we're still reading this one.
  // Track the section at the top reading line in either scroll direction.
  let current;
  function rememberPage() {
    const line = Math.min(90, window.innerHeight / 4);
    const page = pages.find(section => section.getBoundingClientRect().bottom > line) || pages.at(-1);
    if (current === page) return;
    current = page;
    const url = new URL(location.href);
    url.hash = page.id;
    try {
      localStorage.readerPosition = JSON.stringify({url: url.href, title: document.title});
    } catch {}
  }
  window.addEventListener('scroll', rememberPage, {passive: true});
  window.addEventListener('pageshow', rememberPage);
  window.addEventListener('resize', rememberPage);
  installPreview();
}

function installPreview() {
  const dialog = document.createElement('dialog');
  if (!dialog.showModal) return;
  dialog.setAttribute('aria-labelledby', 'preview-title');
  dialog.innerHTML = `<form method="dialog"><strong id="preview-title"></strong>
    <button>Close</button></form><p role="status"></p><canvas></canvas>`;
  document.body.append(dialog);
  const status = dialog.querySelector('[role=status]');
  const canvas = dialog.querySelector('canvas');
  let documentPromise;
  let renderTask;
  let request = 0;

  async function loadBook(url) {
    const pdfjs = await import('./vendor/pdfjs-6.5.438/pdf.min.mjs');
    pdfjs.GlobalWorkerOptions.workerSrc = '../../vendor/pdfjs-6.5.438/pdf.worker.min.mjs';
    return pdfjs.getDocument(url).promise;
  }

  dialog.addEventListener('close', () => {
    request++;
    renderTask?.cancel();
    canvas.width = 0;
  });

  for (const section of pages) {
    const button = section.querySelector('.page-marker button');
    if (!button) continue;
    const number = Number(section.id.slice(5));
    button.hidden = false;
    button.setAttribute('aria-label', 'Preview PDF page ' + number);
    button.onclick = async () => {
      const id = ++request;
      dialog.querySelector('strong').textContent = 'PDF page ' + number;
      canvas.hidden = true;
      status.textContent = 'Loading page…';
      dialog.showModal();
      dialog.scrollTop = 0;
      try {
        const url = section.querySelector('.original').href.split('#')[0];
        documentPromise ??= loadBook(url);
        const book = await documentPromise;
        const page = await book.getPage(number);
        if (request !== id) return;
        const viewport = page.getViewport({scale: 2.5});
        canvas.width = Math.ceil(viewport.width);
        canvas.height = Math.ceil(viewport.height);
        renderTask = page.render({canvas, viewport});
        await renderTask.promise;
        if (request !== id) return;
        canvas.hidden = false;
        status.textContent = '';
        page.cleanup();
      } catch {
        if (request !== id) return;
        documentPromise = null;
        status.textContent = 'Preview unavailable. Close this window and use Open PDF to see this page.';
      }
    };
  }
}
