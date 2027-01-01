"""Export the knowledge base to a single-file static HTML site."""
from __future__ import annotations

import html
import re
from pathlib import Path

from .core import KnowledgeBase, Note, slugify


def md_to_html(text: str) -> str:
    """A deliberately small markdown subset: headings, lists, code, bold, links."""
    out, in_list, in_code = [], False, False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            out.append("</code></pre>" if in_code else "<pre><code>")
            in_code = not in_code
            continue
        if in_code:
            out.append(html.escape(line))
            continue
        if line.startswith("- "):
            if not in_list:
                out.append("<ul>"); in_list = True
            out.append(f"<li>{_inline(line[2:])}</li>")
            continue
        if in_list:
            out.append("</ul>"); in_list = False
        m = re.match(r"(#{1,3}) (.*)", line)
        if m:
            level = len(m.group(1))
            out.append(f"<h{level}>{_inline(m.group(2))}</h{level}>")
        elif line.strip():
            out.append(f"<p>{_inline(line)}</p>")
    if in_list:
        out.append("</ul>")
    if in_code:
        out.append("</code></pre>")
    return "\n".join(out)


def _inline(text: str) -> str:
    text = html.escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"`(.+?)`", r"<code>\1</code>", text)
    text = re.sub(r"\[(.+?)\]\((https?://[^)]+)\)", r'<a href="\2">\1</a>', text)
    text = re.sub(r"\[\[([^\]]+)\]\]",
                  lambda m: f'<a href="#{slugify(m.group(1))}">{m.group(1)}</a>', text)
    return text


_CSS = """
body{font-family:system-ui,-apple-system,'Segoe UI',sans-serif;max-width:760px;
margin:2rem auto;padding:0 1rem;line-height:1.7;color:#1a1a1a;background:#fafafa}
h1{font-size:1.8rem} article{background:#fff;border:1px solid #e5e5e5;
border-radius:12px;padding:1.2rem 1.5rem;margin:1rem 0}
.tag{display:inline-block;background:#eef2ff;color:#3730a3;border-radius:999px;
padding:.1rem .6rem;font-size:.8rem;margin-right:.3rem}
time{color:#888;font-size:.85rem} #search{width:100%;box-sizing:border-box;
padding:.7rem 1rem;font-size:1rem;border:1px solid #ccc;border-radius:10px;margin:.5rem 0}
nav.tags{margin:.5rem 0 1rem} button.tag{border:0;cursor:pointer;font:inherit}
button.tag[aria-pressed="true"]{background:#3730a3;color:#fff}
#empty{color:#888} pre{background:#111;color:#eee;padding:1rem;
border-radius:8px;overflow-x:auto} code{background:#f0f0f0;padding:.1rem .3rem;border-radius:4px}
pre code{background:none;padding:0}
@media(prefers-color-scheme:dark){body{background:#111;color:#eee}
article{background:#1b1b1b;border-color:#333}code{background:#2a2a2a}
#search{background:#1b1b1b;color:#eee;border-color:#444}}
"""


_JS = """
const q=document.getElementById('search'),cards=[...document.querySelectorAll('article')],
count=document.getElementById('count'),empty=document.getElementById('empty');
let activeTag='';
function apply(){const needle=q.value.trim().toLowerCase();let shown=0;
for(const c of cards){const ok=(!needle||c.dataset.search.includes(needle))&&
(!activeTag||c.dataset.tags.split(' ').includes(activeTag));
c.hidden=!ok;if(ok)shown++}
count.textContent=shown+' note(s)';empty.hidden=shown>0}
q.addEventListener('input',apply);
for(const b of document.querySelectorAll('button.tag'))b.addEventListener('click',()=>{
activeTag=activeTag===b.dataset.tag?'':b.dataset.tag;
for(const x of document.querySelectorAll('button.tag'))
x.setAttribute('aria-pressed',x.dataset.tag===activeTag?'true':'false');apply()});
"""


def export_html(kb: KnowledgeBase, out: Path, title: str = "Knowledge Base") -> Path:
    notes: list[Note] = kb.all_notes()
    tag_counts: dict[str, int] = {}
    for n in notes:
        for t in n.tags:
            tag_counts[t] = tag_counts.get(t, 0) + 1
    # Tag "pages" in a single file: a tag cloud that filters the list in place.
    cloud = "".join(
        f'<button class="tag" data-tag="{slugify(t)}" '
        f'aria-pressed="false">#{html.escape(t)} ({c})</button>'
        for t, c in sorted(tag_counts.items(), key=lambda x: (-x[1], x[0].lower())))
    cards = []
    for n in notes:
        tags = "".join(f'<span class="tag">{html.escape(t)}</span>' for t in n.tags)
        search_text = html.escape(
            " ".join(f"{n.title} {n.body} {' '.join(n.tags)}".lower().split()), quote=True)
        data_tags = " ".join(slugify(t) for t in n.tags)
        cards.append(
            f'<article id="{n.slug}" data-tags="{data_tags}" '
            f'data-search="{search_text}"><h2>{html.escape(n.title)}</h2>'
            f"<time>{html.escape(n.created)}</time> {tags}"
            f"{md_to_html(n.body)}</article>"
        )
    page = (f"<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\">"
            f"<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            f"<title>{html.escape(title)}</title><style>{_CSS}</style></head>"
            f"<body><h1>{html.escape(title)}</h1>"
            f'<p><span id="count">{len(notes)} note(s)</span> · generated by aleph-kb</p>'
            f'<input id="search" type="search" placeholder="Search notes…" '
            f'aria-label="Search notes">'
            f'<nav class="tags" aria-label="Filter by tag">{cloud}</nav>'
            + "\n".join(cards)
            + '<p id="empty" hidden>No notes match.</p>'
            + f"<script>{_JS}</script></body></html>")
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    return out
