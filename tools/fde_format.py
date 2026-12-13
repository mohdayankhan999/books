"""Restore paragraph breaks and code indentation using the FDE PDF's line positions."""
import re
from collections import defaultdict, deque
from html import escape, unescape

def format_page(markup, lines):
    positions = defaultdict(deque)
    for line in lines:
        positions[line['text'].strip()].append(line)
    def paragraph(match):
        blocks = []
        group = []
        previous_y = None
        previous_kind = None
        def flush():
            if not group:
                return
            if previous_kind == 'code':
                blocks.append('<pre class="fde-code"><code>' + '\n'.join(group) + '</code></pre>')
            else:
                blocks.append('<p>' + ' '.join(group) + '</p>')
            group.clear()
        for raw in unescape(match[1]).splitlines():
            text = raw.strip()
            if not text:
                flush()
                continue
            line = positions[text].popleft() if positions[text] else None
            # Code starts 10 points inside the prose margin, on a 4.64pt grid.
            column = (line['x'] - 58.3) / 4.64 if line else -1
            code = line and column >= -0.2 and abs(column-round(column)) < 0.22 and abs(line['height']-8.96) < 0.03
            kind = 'code' if code else 'prose'
            gap = previous_y-line['y'] if line and previous_y is not None else 0
            if kind != previous_kind or (not code and (gap > 18 or re.match(r'^(?:[•▪]|\d+[.)])\s',text))):
                flush()
            if code and group and gap > 17:
                group.append('')
            group.append((' '*max(0,round(column)) if code else '') + escape(text))
            previous_kind = kind
            previous_y = line['y'] if line else None
        flush()
        return ''.join(blocks)
    return re.sub(r'<p>(.*?)</p>',paragraph,markup,flags=re.S)
