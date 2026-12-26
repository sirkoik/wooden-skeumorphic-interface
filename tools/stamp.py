"""Woodland UI: version the stylesheet and script links of the demo pages.

Each page links the kit's files with a version taken from their contents:

    <link rel="stylesheet" href="css/woodland.css?v=1a2b3c4d">

A browser may keep a stylesheet or script for a while (GitHub Pages lets it keep one for ten minutes)
and reuse it when a page reloads, while the page itself is fetched afresh. Without a version, a new page
can arrive with an old stylesheet and come apart. With one, a changed file has a new address, so every
page asks for the new copy. Run it after changing anything in css/ or js/:

    python3 tools/stamp.py

It changes only index.html and the pages in demos/, and only <link> and <script> tags that point into
css/ or js/ (not the code shown as text on the gallery page). A second run changes nothing.
"""
import hashlib
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
LINK = re.compile(r'(<(?:link|script)\b[^>]*?\b(?:href|src)=")((?:\.\./)?)((?:css|js)/[\w.-]+\.(?:css|js))(?:\?v=[0-9a-f]*)?(")')
versions = {}


def version(path):
    if path not in versions:
        versions[path] = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()[:8]
    return versions[path]


def main():
    changed = 0
    for page in [ROOT / 'index.html', *sorted((ROOT / 'demos').glob('*.html'))]:
        with open(page, encoding='utf-8', newline='') as f:
            text = f.read()
        stamped = LINK.sub(lambda m: f'{m[1]}{m[2]}{m[3]}?v={version(m[3])}{m[4]}', text)
        if stamped != text:
            with open(page, 'w', encoding='utf-8', newline='') as f:
                f.write(stamped)
            changed += 1
            print('stamped', page.relative_to(ROOT).as_posix())
    if not changed:
        print('every page is up to date')


if __name__ == '__main__':
    main()
