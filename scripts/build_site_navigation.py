"""Refresh the initial HTML navigation for GenPrintable's public browse pages.

Run from any directory with python3 scripts/build_site_navigation.py after
editing the link groups or announcement below. Use --check for drift checks.
"""
import argparse
from datetime import datetime, timezone
from html import escape
from pathlib import Path
import re
from urllib.parse import urlsplit
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
TOOLS = (
    ('Connect the Dots Generator', '/tools/connect-the-dots.html'),
    ('Name Tracing Generator', '/tools/tracing-generator.html'),
    ('Maze Generator', '/tools/maze-generator.html'),
    ('Word Search Generator', '/tools/word-search-generator.html'),
    ('Color by Number Generator', '/tools/color-by-number.html'),
    ('Cut and Paste Crafts', '/tools/cut-and-paste-crafts.html'),
)
CHRISTMAS = (
    ('Printable Advent Calendar', '/christmas/advent-calendar-printable.html'),
    ('Christmas Mazes', '/maze/theme/christmas-printable.html'),
    ('Christmas Word Search', '/word-search/theme/christmas-printable.html'),
)
PRINTABLES = (
    ('Free Dot-to-Dot for Adults', '/dots/adults/free-printable.html'),
    ('Printable Dot-to-Dot Art', '/dots/adults/printable.html'),
    ('Hard Dot-to-Dot', '/dots/difficulty/hard-printable.html'),
    ('Extreme Dot-to-Dot', '/dots/difficulty/extreme-printable.html'),
    ('Alphabet Dot-to-Dot', '/dots/topic/alphabet-printable.html'),
    ('Name Tracing Worksheets', '/tracing/preschool/name-tracing.html'),
)
SEASONAL = CHRISTMAS + (
    ('Halloween Dot-to-Dot', '/dots/theme/halloween-printable.html'),
    ('Halloween Mazes', '/maze/theme/halloween-printable.html'),
    ('Valentine Mazes', '/maze/theme/valentine-printable.html'),
)
ABOUT = (('About', '/about.html'), ('Contact', '/contact.html'), ('Pricing', '/pricing.html'))
LEGAL = (('Privacy Policy', '/privacy.html'), ('Terms of Service', '/terms.html'))
ANNOUNCE_ON = {'/', *(url for _, url in (PRINTABLES + SEASONAL[len(CHRISTMAS):])),
               '/dots/adults/for-adults-printable.html', '/tools/cut-and-paste-crafts.html'}
START = '<!-- Shared site header -->'
END = '<!-- End shared site header -->'
HEAD = '<link rel="stylesheet" href="/styles/site-navigation.css">\n    <script src="/script/site-navigation.js" defer></script>'


def link(label, href, route, css=''):
    current = ' aria-current="page"' if href == route else ''
    style = f' class="{css}"' if css else ''
    return f'<a href="{href}"{style}{current}>{escape(label)}</a>'


def group(title, entries, route):
    links = ''.join(f'<li>{link(label, href, route)}</li>' for label, href in entries)
    return f'<div class="gp-nav-group"><p class="gp-nav-title">{title}</p><ul>{links}</ul></div>'


def disclosure(label, content, css=''):
    return f'<details class="gp-disclosure {css}"><summary>{label}</summary><div class="gp-panel">{content}</div></details>'


def header(route):
    tool_menu = group('Create a worksheet', TOOLS, route)
    christmas_menu = group('Christmas printables', CHRISTMAS, route)
    printable_menu = group('Ready to print', PRINTABLES, route)
    desktop = disclosure('Tools', tool_menu) + disclosure('Printables', printable_menu + christmas_menu, 'gp-wide')
    mobile = disclosure('Menu', christmas_menu + tool_menu + printable_menu + group('About GenPrintable', ABOUT, route), 'gp-wide')
    featured = ('All 6 tools', '#generators') if route == '/' else CHRISTMAS[0]
    links = (('Name sheets by learner', TOOLS[1][1]), ('Student maze PDFs', TOOLS[2][1])) if route == '/' else CHRISTMAS[:2]
    announcement = ''
    if route in ANNOUNCE_ON:
        announcement = f'''
    <aside class="gp-announcement" aria-label="New printables">
        <div class="gp-wrap gp-announcement-inner">
            <strong>{'New for class' if route == '/' else 'New for December'}</strong>
            {link(*links[0], route)}
            {link(*links[1], route)}
        </div>
    </aside>'''
    return f'''{START}
    <header class="gp-site-header">
        <div class="gp-wrap gp-header-inner">
            <a class="gp-brand" href="/"{' aria-current="page"' if route == '/' else ''}><span class="gp-brand-mark" aria-hidden="true"></span>GenPrintable</a>
            <nav class="gp-desktop-nav" aria-label="Main navigation">
                {desktop}
                {link(*featured, route, 'gp-seasonal-link')}
                {link('About', '/about.html', route, 'gp-about-link')}
            </nav>
            <div class="gp-header-actions">
                <nav class="gp-mobile-nav" aria-label="Main navigation">{mobile}</nav>
                <button type="button" class="gp-theme" aria-label="Dark mode" aria-pressed="false" hidden><span aria-hidden="true">◐</span></button>
            </div>
        </div>
    </header>{announcement}
    {END}'''


def footer(route, year):
    featured = (('Landmark Dot-to-Dot', '/dots/adults/for-adults-printable.html'),)
    about = ABOUT + (('How we make the printables', '/#difference'),)
    menu = (group('Tools', TOOLS, route) + group('Printables', PRINTABLES + featured, route)
            + group('Seasonal printables', SEASONAL, route) + group('GenPrintable', about, route))
    return f'''<footer class="gp-site-footer">
        <div class="gp-wrap">
            <nav class="gp-footer-directory" aria-label="Explore GenPrintable">{menu}</nav>
            <div class="gp-footer-bottom">
                <p>&copy; <span data-gp-year>{year}</span> GenPrintable</p>
                <nav aria-label="Site policies">{''.join(link(label, href, route) for label, href in LEGAL)}</nav>
            </div>
        </div>
    </footer>'''


def refresh(source, route, year):
    if START in source:
        start = source.index(START)
        end = source.index(END, start) + len(END)
    else:
        start = source.index('<header')
        end = source.index('</header>', start) + len('</header>')
    source = source[:start] + header(route) + source[end:]
    source = re.sub(r'<footer\b[^>]*>.*?</footer>', lambda _: footer(route, year), source, count=1, flags=re.S)
    if '/styles/site-navigation.css' not in source and '/script/site-navigation.js' not in source:
        source = source.replace('</head>', f'    {HEAD}\n</head>', 1)
    return source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--year', type=int, default=datetime.now(timezone.utc).year)
    args = parser.parse_args()
    routes = ElementTree.parse(ROOT / 'sitemap.xml').findall('.//{*}loc')
    modified = []
    for url in routes:
        route = urlsplit(url.text).path
        path = ROOT / (route.lstrip('/') or 'index.html')
        source = path.read_text()
        # Standalone tool editors have their own header and controls.
        if '<footer' not in source or route == '/tools/color-by-number.html':
            continue
        updated = refresh(source, route, args.year)
        if updated != source:
            modified.append(path.relative_to(ROOT))
            if not args.check:
                path.write_text(updated)
    if modified:
        print('\n'.join(map(str, modified)))
    if args.check and modified:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
