"""Run with the JSON produced by extract.swift on stdin from the repository root."""
import json, sys, re, subprocess
from fde_format import format_page
from pathlib import Path
from html import escape as e

books = json.load(sys.stdin)
def slug(s):
    return re.sub('[^a-z0-9]+', '-', s.lower()).strip('-')
def link(url, label):
    return f'<a href="{e(url)}">{e(label)}</a>'
def write(path, title, body, root):
    path.parent.mkdir(parents=True, exist_ok=True)
    options = ''.join(f'<option value="{x.lower()}">{x}</option>' for x in ['Paper','Forest','Ocean','Plum','Night'])
    path.write_text(f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{e(title)}</title><link rel="stylesheet" href="{root}reader.css"><header>{link(root+"index.html","Ayan Khan / Books")}<label>Palette <select>{options}</select></label></header><main>{body}</main><script src="{root}reader.js"></script></html>')
cards = []
for filename, book in sorted(books.items()):
    name = filename.removeprefix('The-').removesuffix('-Interview-Guide.pdf').replace('-',' ').replace('AI ML','AI/ML')
    folder = Path(slug(name))
    layout = json.loads(subprocess.check_output(['swift', 'tools/layout.swift', filename]))
    rows = book['headings']
    chapters = [h for h in rows if h['depth']==0 and h['title'].startswith('Chapter ')]
    by_page = {}
    for j,h in enumerate(rows):
        if h['depth']:
            by_page.setdefault(h['page'], []).append((j,h))
    urls = [slug(h['title'])+'/' for h in chapters]
    toc = ''.join(link(url,h['title']) for url,h in zip(urls,chapters))
    cards.append(f'<a class="card" href="{folder}/"><small>{len(chapters)} chapters · {len(book["pages"]):,} pages</small><h2>{e(name)}</h2>Open guide →</a>')
    write(folder/'index.html',name,f'<small>Interview guide</small><h1>{e(name)}</h1><input aria-label="Find a chapter" placeholder="Find a chapter"><nav><a href="front-matter/">Front matter and contents</a>{toc}</nav>', '../')
    front = {"page": 1, "title": "Front matter and contents"}
    chapters.insert(0, front)
    urls.insert(0, "front-matter/")
    for i,ch in enumerate(chapters):
        start = ch['page']
        stop = chapters[i+1]['page'] if i+1<len(chapters) else len(book['pages'])+1
        sections = []
        menu = []
        for p in range(start,stop):
            txt = book['pages'][p-1]
            offset = book['footerOffsets'][p-1]
            if offset is not None:
                if not txt.startswith(str(p), offset):
                    raise ValueError(f'Unexpected footer in {filename} on page {p}')
                txt = txt[:offset] + txt[offset+len(str(p)):]
            pos = 0
            fragments = []
            for j,h in by_page.get(p, []):
                anchor = slug(h['title'])+'-'+str(j)
                depth = h['depth']
                level = min(6, depth+1)
                menu.append(link('#'+anchor,h['title']).replace('<a ', f'<a data-depth="{depth}" ', 1))
                match = re.search(r'\s+'.join(map(re.escape,h['title'].split())),txt[pos:])
                if match:
                    fragments.append('<p>'+e(txt[pos:pos+match.start()])+'</p>')
                    pos += match.end()
                else:
                    menu[-1] = link(f'#page-{p}',h['title'])
                    continue
                fragments.append(f'<h{level} id="{anchor}">{e(match[0])}</h{level}>')
            fragments.append('<p>'+e(txt[pos:])+'</p>')
            if str(p) in layout:
                fragments = [format_page(''.join(fragments),layout[str(p)])]
            marker = (
                f'<small class="page-marker"><a href="#page-{p}">PDF page {p}</a>'
                f'<button type="button" hidden>Preview page</button>'
                f'<a class="original" href="../../{e(filename)}#page={p}" '
                f'target="_blank" rel="noopener">Open PDF ↗</a></small>'
            )
            sections.append(f'<section id="page-{p}">{marker}' + ''.join(fragments) + '</section>')
        prev = link('../'+urls[i-1],'← Previous chapter') if i else ''
        nxt = link('../'+urls[i+1],'Next chapter →') if i+1<len(urls) else ''
        sidebar = '<aside><details open><summary>In this chapter</summary><input aria-label="Filter sections" placeholder="Find a section"><nav>'+''.join(menu)+'</nav></details></aside>'
        body = link('../',name+' · All chapters')+'<h1>'+e(ch['title'])+'</h1>'+'<hr><div class="layout">'+sidebar+'<article>'+''.join(sections)+f'<footer>{prev}{nxt}</footer></article></div>'
        write(folder/urls[i]/'index.html',ch['title'],body,'../../')
write(Path('index.html'),'Technical interview library','<small>Technical library</small><h1>Interview guides</h1><p><a id="resume"></a></p><div class="cards">'+''.join(cards)+'</div>','./')
