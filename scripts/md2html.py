#!/usr/bin/env python3
"""Turn a teasers Markdown file into a self-contained, branded HTML page next to it.

usage: python3 md2html.py <kit>/fr/teasers.md [more.md ...]

Language comes from the file name: x.md is French, x-en.md English, x-ar.md Arabic (right to left).
Sibling languages (same folder or ../fr, ../en, ../ar) get a FR / EN / عربي switcher.
A page whose .html carries <meta name="generator" content="handmade"> is never overwritten.

The page always shows the workshop-diy logo (inlined), the document title and
"powered by workshop-diy.org", in the header and the footer.
"""
import html
import pathlib
import os
import re
import sys

import markdown

SKILL = pathlib.Path(__file__).resolve().parent.parent
LOGO = (SKILL / 'assets' / 'logo_wdiy.svg').read_text(encoding='utf-8')
LOGO = re.sub(r'<\?xml[^>]*\?>', '', LOGO)
LOGO = re.sub(r'\s(width|height)="[^"]*"', '', LOGO, count=2)
LOGO = LOGO.replace('fill:#000000', 'fill:currentColor').replace('<svg ', '<svg role="img" aria-label="workshop-diy" ', 1)

CSS = """
:root{--ink:#141414;--soft:#5b5b5b;--line:#d6d6d6;--bg:#ececec;--panel:#f7f7f7;--acc:#ffd400;color-scheme:light}
main{background:#fff;border-radius:18px;margin-top:20px!important;padding-bottom:28px!important;box-shadow:0 2px 14px #0000000d}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
header.brand,footer.brand{display:flex;align-items:center;gap:20px;padding:18px max(5vw,20px);border-bottom:1px solid var(--line)}
footer.brand{border-top:1px solid var(--line);border-bottom:0;margin-top:56px;font-size:15px;color:var(--soft)}
.brand svg{height:64px;width:auto;flex:none;color:var(--ink)}
footer.brand svg{height:44px}
.brand .sep{width:2px;align-self:stretch;background:var(--line)}
.brand .pt{font-weight:700;font-size:22px;line-height:1.15}
.brand .pb{font-size:15px;color:var(--soft)}
.brand a{color:inherit;font-weight:600;text-decoration:none;border-bottom:3px solid var(--acc)}
main{max-width:860px;margin:0 auto;padding:28px max(5vw,20px) 0}
h1{font-size:clamp(28px,4.5vw,42px);line-height:1.1;margin:8px 0 18px;letter-spacing:-.01em}
h2{font-size:26px;line-height:1.2;margin:44px 0 12px;padding-top:8px;border-top:4px solid var(--acc);display:inline-block}
h3{font-size:20px;margin:28px 0 8px}
p,li{max-width:72ch}
a{color:inherit;text-decoration-color:var(--acc);text-decoration-thickness:3px;text-underline-offset:3px}
blockquote{margin:16px 0;padding:14px 18px;background:var(--panel);border-inline-start:4px solid var(--acc);border-start-end-radius:10px;border-end-end-radius:10px}
blockquote p{margin:6px 0}
hr{border:0;border-top:1px solid var(--line);margin:32px 0}
table{border-collapse:collapse;width:100%;margin:12px 0 20px;font-size:15.5px;display:block;overflow-x:auto}
th,td{text-align:start;vertical-align:top;padding-block:8px;padding-inline:0 12px;border-bottom:1px solid var(--line)}
th{color:var(--soft);font-weight:600}
code{font:14.5px/1.4 ui-monospace,SFMono-Regular,Menlo,monospace;background:var(--panel);padding:1px 5px;border-radius:5px}
html[dir=rtl] body{font-family:"Noto Kufi Arabic","Noto Sans Arabic","Segoe UI",Tahoma,"Geeza Pro",system-ui,sans-serif;line-height:1.8}
html[dir=rtl] h1,html[dir=rtl] h2{letter-spacing:0;line-height:1.4}
html[dir=rtl] code,html[dir=rtl] pre,html[dir=rtl] .brand .pb{direction:ltr;unicode-bidi:isolate}
.langs{margin-inline-start:auto;display:flex;gap:4px;flex:none;direction:ltr}
.langs a{text-decoration:none;font-weight:700;font-size:14px;line-height:1;padding:8px 11px;border-radius:999px;border:2px solid var(--line);background:#fff;color:var(--ink)}
.langs a[aria-current]{background:var(--acc);border-color:var(--acc)}
@media print{.langs{display:none}}
@media (max-width:600px){header.brand{flex-wrap:wrap}.langs{flex-basis:100%;margin-inline-start:0;justify-content:flex-end}}
pre.mermaid{direction:ltr;background:var(--panel);border-radius:12px;padding:16px;overflow-x:auto;text-align:center;font-size:14px}
pre:not(.mermaid){background:var(--panel);padding:12px;border-radius:10px;overflow-x:auto}
video{display:block;width:min(100%,360px);aspect-ratio:9/16;border-radius:14px;background:#000;margin:14px 0}
.page-break{break-before:page}
@media print{
  :root{--ink:#000;--soft:#444;--line:#bbb;--bg:#fff;--panel:#f3f3f3}
  body{font-size:11pt}
  header.brand,footer.brand{padding:8px 0}
  main{max-width:none;padding:10px 0 0}
  h2{break-after:avoid}
  table,blockquote,tr{break-inside:avoid}
  video{display:none}
  a{text-decoration:none}
}
"""


def siblings(md_path):
    """The same document in French, English and Arabic: x.md / x-en.md / x-ar.md,
    in the same folder or in sibling language folders (../fr, ../en, ../ar).
    Returns the relative link to each language's .html page."""
    base = re.sub(r'-(en|ar)$', '', md_path.stem)
    out = {}
    for l, n in (('fr', base), ('en', base + '-en'), ('ar', base + '-ar')):
        for d in (md_path.parent, md_path.parent.parent / l):
            if (d / (n + '.md')).exists():
                out[l] = os.path.relpath(d / (n + '.html'), md_path.parent)
                break
    return out


def lang_nav(md_path, lang):
    names = siblings(md_path)
    if len(names) < 2:
        return ''
    links = ''.join(f'<a href="{names[l]}" hreflang="{l}" lang="{l}"' + (' aria-current="page"' if l == lang else '') + f'>{t}</a>'
                    for l, t in (('fr', 'FR'), ('en', 'EN'), ('ar', 'عربي')) if l in names)
    return f'<nav class="langs" aria-label="Langue · Language · اللغة">{links}</nav>'


def brand(title, tag, nav=''):
    return (f'<{tag} class="brand">{LOGO}<div class="sep"></div><div>'
            f'<div class="pt">{html.escape(title)}</div>'
            f'<div class="pb">powered by <a href="https://workshop-diy.org">workshop-diy.org</a></div></div>{nav}</{tag}>')


def convert(md_path):
    md_path = pathlib.Path(md_path).resolve()
    src = md_path.read_text(encoding='utf-8')
    # the page header already carries the logo and the credit: drop the Markdown copies at the top
    src = re.sub(r'\A\s*<img [^>]*logo_wdiy[^>]*>\s*', '', src)
    src = re.sub(r'^\*\*powered by \[workshop-diy\.org\]\([^)]*\)\*\*\s*$\n?', '', src, count=1, flags=re.M)
    m = re.search(r'^# (.+)$', src, re.M)
    title = m.group(1).strip() if m else md_path.stem
    project = title.split(' — ')[0]
    # inner logos (e.g. on the participant sheet) point at the shared SVG: inline it instead
    src = re.sub(r'<img [^>]*logo_wdiy[^>]*>', '<div class="brand" style="padding:0;border:0">' + LOGO + '</div>', src)
    # Mermaid diagrams: keep the source as-is for mermaid.js to draw in the browser
    mermaid = []
    def keep(m):
        mermaid.append(m.group(1))
        return f'\n<div class="mermaid-slot">MERMAID{len(mermaid) - 1}</div>\n'
    src = re.sub(r'^```mermaid\s*\n(.*?)^```\s*$', keep, src, flags=re.M | re.S)
    body = markdown.markdown(src, extensions=['tables', 'nl2br', 'sane_lists', 'attr_list', 'md_in_html', 'fenced_code'], output_format='html5')
    for i, code in enumerate(mermaid):
        body = body.replace(f'<div class="mermaid-slot">MERMAID{i}</div>', f'<pre class="mermaid">{html.escape(code)}</pre>')
    # a linked .mp4 also gets an inline player
    body = re.sub(r'(<a href="([^"]+\.mp4)">[^<]*</a>)',
                  r'\1<video src="\2" controls playsinline preload="metadata"></video>', body)
    # printed handouts start on their own page
    body = re.sub(r'<h2>([^<]*Fiche participant[^<]*)</h2>', r'<h2 class="page-break">\1</h2>', body)
    lang = 'ar' if md_path.stem.endswith('ar') else 'en' if md_path.stem.endswith('en') else 'fr'
    dir_ = ' dir="rtl"' if lang == 'ar' else ''
    # mermaid.js draws the diagrams when online; offline, the diagram source stays readable
    script = ('<script type="module">import m from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";'
              'm.initialize({startOnLoad:true,theme:"neutral"});</script>\n') if mermaid else ''
    page = f"""<!DOCTYPE html>
<html lang="{lang}"{dir_}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} · workshop-diy.org</title>
<style>{CSS}</style>
</head>
<body>
{brand(project, 'header', lang_nav(md_path, lang))}
<main>
{body}
</main>
{brand(project, 'footer')}
{script}</body>
</html>
"""
    out = md_path.with_suffix('.html')
    if out.exists() and 'name="generator" content="handmade"' in out.read_text(encoding='utf-8', errors='ignore')[:2000]:
        print(f'skip {out}: handmade interactive page, edit it directly')
        return
    out.write_text(page, encoding='utf-8')
    print(out)


if __name__ == '__main__':
    for p in sys.argv[1:] or sys.exit(__doc__):
        convert(p)
