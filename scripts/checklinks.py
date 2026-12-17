#!/usr/bin/env python3
"""Check that every local link in a kit resolves to a file.

usage: python3 checklinks.py <dir or file>... [--exclude part]... [-v]

Reads href/src in .html files and ](target) / <img src> in .md files, skips web links (http, https, mailto,
tel, data, javascript) and bare #anchors, drops ?query and #fragment, URL-decodes, resolves the target
against the file's folder, and reports each one that does not exist. A link to a folder passes if the
folder has an index.html. Exit code 1 when something is broken.
--exclude video_src skips files whose path contains that text (render-source pages under
coulisses/video_src/ point to assets that only exist in the render work folder).
"""
import pathlib
import re
import sys
from urllib.parse import unquote

SKIP = re.compile(r'^(?:[a-z][a-z0-9+.-]*:|//|#|\$\{|\{\{)', re.I)
HTML_LINK = re.compile(r'''\b(?:href|src|poster)\s*=\s*(["'])(.*?)\1''', re.I | re.S)
MD_LINK = re.compile(r'\]\(\s*<?([^)\s>]+)>?(?:\s+"[^"]*")?\s*\)')
CODE = re.compile(r'```.*?```|`[^`\n]*`', re.S)
SCRIPT = re.compile(r'<script\b.*?</script>', re.I | re.S)


def targets(path: pathlib.Path):
    text = path.read_text(encoding='utf-8', errors='replace')
    if path.suffix == '.md':
        text = CODE.sub('', text)
        yield from MD_LINK.findall(text)
        yield from (m[1] for m in HTML_LINK.findall(text))
    else:
        # links built in scripts are often templates ("${x}.html"): only static markup is checked
        yield from (m[1] for m in HTML_LINK.findall(SCRIPT.sub('', text)))


def main():
    argv, args, excl = sys.argv[1:], [], []
    while argv:
        a = argv.pop(0)
        if a == '--exclude':
            excl.append(argv.pop(0))
        elif not a.startswith('-'):
            args.append(a)
    if not args:
        sys.exit(__doc__)
    files = []
    for a in args:
        p = pathlib.Path(a)
        files += sorted(p.rglob('*.html')) + sorted(p.rglob('*.md')) if p.is_dir() else [p]
    files = [f for f in files if '_work_' not in str(f) and 'node_modules' not in f.parts
             and not any(x in str(f) for x in excl)]
    n = broken = 0
    for f in files:
        for t in targets(f):
            t = t.strip()
            if not t or SKIP.match(t):
                continue
            n += 1
            rel = unquote(t.split('#')[0].split('?')[0])
            if not rel:
                continue
            dest = (f.parent / rel) if not rel.startswith('/') else pathlib.Path(rel)
            ok = dest.exists() and (dest.is_file() or (dest / 'index.html').exists())
            if not ok:
                broken += 1
                print(f'✗ {f}: {t}')
            elif '-v' in sys.argv:
                print(f'✓ {f}: {t}')
    print(f'{n} local links in {len(files)} files, {broken} broken')
    sys.exit(1 if broken else 0)


if __name__ == '__main__':
    main()
