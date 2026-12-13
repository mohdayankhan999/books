"""Compare each source PDF page's extracted text with the corresponding HTML."""
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

class ArticlePages(HTMLParser):
    def __init__(self):
        super().__init__()
        self.pages = {}
        self.page = None
        self.label = False
        self.markers = {}
        self.paragraphs = 0
        self.headings = 0
        self.fallbacks = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'section':
            self.page = int(attrs['id'].removeprefix('page-'))
            assert self.page not in self.pages
            self.pages[self.page] = []
        elif self.page is not None:
            if tag == 'small':
                self.label = True
                self.markers[self.page] = []
            elif self.label and tag == 'a':
                self.markers[self.page].append(attrs['href'])
            self.paragraphs += tag == 'p'
            self.headings += tag in ('h2', 'h3', 'h4', 'h5', 'h6')
        elif tag == 'a' and re.fullmatch(r'#page-[0-9]+', attrs.get('href', '')):
            self.fallbacks += 1

    def handle_endtag(self, tag):
        if tag == 'section':
            self.page = None
        if tag == 'small':
            self.label = False

    def handle_data(self, text):
        if self.page is None:
            return
        if not self.label:
            self.pages[self.page].append(text)
        elif len(self.markers[self.page]) == 1:
            self.markers[self.page].append(text)

def compact(text):
    return ''.join(text.split())

report = {}
for filename, book in sorted(json.load(sys.stdin).items()):
    folder = filename.lower().removeprefix('the-').removesuffix('-interview-guide.pdf')
    reader = ArticlePages()
    for path in sorted(Path(folder).glob('*/index.html')):
        reader.feed(path.read_text())
    pages = book['pages']
    assert set(reader.pages) == set(range(1, len(pages)+1)), folder
    html = [''.join(reader.pages[n]) for n in range(1,len(pages)+1)]
    differences = []
    body = []
    for n, source in enumerate(pages, 1):
        expected = [f'#page-{n}', f'PDF page {n}', f'../../{filename}#page={n}']
        if reader.markers.get(n) != expected:
            raise ValueError(f'Incorrect page link in {folder} on page {n}')
        offset = book['footerOffsets'][n-1]
        if n > 1 and (offset is None or not source.startswith(str(n), offset)):
            raise ValueError(f'Unverified printed number in {folder} on page {n}')
        if offset is not None:
            source = source[:offset] + source[offset+len(str(n)):]
        body.append(source)
        if compact(source) != compact(html[n-1]):
            differences.append(n)
    report[folder] = dict(pages=len(pages),pdf_characters=sum(map(len,pages)),
        pdf_body_characters=sum(map(len,body)),verified_page_links=len(reader.markers),
        html_characters=sum(map(len,html)),pdf_body_nonspace=sum(len(compact(s)) for s in body),
        html_nonspace=sum(len(compact(s)) for s in html),mismatched_pages=differences,
        paragraphs=reader.paragraphs,section_headings=reader.headings,page_level_links=reader.fallbacks)
print(json.dumps(report,indent=2))
sys.exit(any(row['mismatched_pages'] for row in report.values()))
