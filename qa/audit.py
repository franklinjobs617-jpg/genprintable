"""Repository checks. Run python qa/audit.py before a preview deployment.
Requires lxml, PyMuPDF and Pillow. No production credentials or network calls.
"""
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote
from lxml import html, etree
from PIL import Image
import fitz

ROOT = Path(__file__).resolve().parents[1]
QA = ROOT/'qa'
SITE='https://genprintable.com/'
MEDIA={'.png','.jpg','.jpeg','.webp','.svg','.pdf','.ico','.gif','.avif','.tif','.bmp','.mov','.zip','.mp4','.woff','.woff2','.ttf'}
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def seo(file):
    d=html.parse(str(file))
    fields=['//title/text()','//meta[@name="description"]/@content','//h1',
            '//link[@rel="canonical"]/@href','//meta[@name="google-adsense-account"]/@content',
            '//script[@type="application/ld+json"]/text()','//meta[@name="robots"]/@content']
    values=[[' '.join((i if isinstance(i,str) else i.text_content()).split()) for i in d.xpath(field)] for field in fields]
    return hashlib.sha256(json.dumps(values).encode()).hexdigest()
def check():
    inventory=json.loads((QA/'assets.json').read_text())
    baseline=json.loads((QA/'routes.json').read_text())
    paths={p.relative_to(ROOT).as_posix():p for p in ROOT.rglob('*') if p.is_file()
           and not set(p.relative_to(ROOT).parts)&{'.git','qa','out','__pycache__','.github','node_modules','.vercel'}}
    media={s for s,f in paths.items() if f.suffix.lower() in MEDIA or s.startswith(('images/','printable-pdf/','downloads/'))}
    assert media==inventory.keys(), ('Review every new, missing or renamed file',media^inventory.keys())
    for s in ['sitemap.xml','robots.txt','ads.txt']:
        assert digest(paths[s])==baseline[s],s
    sitepages={urlsplit(u).path.lstrip('/') or 'index.html' for u in etree.parse(str(ROOT/'sitemap.xml')).xpath('//*[local-name()="loc"]/text()')}
    assert sitepages==set(baseline['indexed'])
    pages={s:html.parse(str(f)) for s,f in paths.items() if f.suffix=='.html'}
    assert pages.keys()==sitepages|{'404.html','tools/cut-and-paste-crafts2.html'},'Review legacy and unlinked pages'
    ads=set()
    ga=set()
    linked=set()
    for s,d in pages.items():
        if s in sitepages:
            assert seo(paths[s])==baseline['indexed'][s],('SEO or verification change',s)
        raw=paths[s].read_text()
        if s == 'privacy.html':
            # Keep the policy readable before visitors make their consent choices.
            scripts = ' '.join(d.xpath('//script/@src|//script/text()'))
            assert not re.search(r'googletagmanager|google-analytics|gtag\s*\(|adsbygoogle|fundingchoicesmessages', scripts, re.I),s
        if 'adsbygoogle.js' in raw:ads.add(s)
        if 'googletagmanager.com' in raw:
            assert raw.count('googletagmanager.com')==1 and raw.count("gtag('config'")==1,s
            assert 'allow_google_signals: false' in raw and 'allow_ad_personalization_signals: false' in raw,s
            ga.add(s)
        assert not d.xpath('//img[starts-with(@src,"http") or starts-with(@src,"//")]'),s
        for ref in d.xpath('//a/@href|//img/@src|//link/@href|//script/@src|//source/@src|//video/@poster'):
            target=urlsplit(urljoin(SITE+s,ref))
            if target.hostname!='genprintable.com':continue
            dest=unquote(target.path).lstrip('/') or 'index.html'
            assert dest in paths,('Broken internal reference',s,ref)
            if target.fragment and dest in pages:
                assert pages[dest].xpath('//*[@id=$anchor]',anchor=unquote(target.fragment)),(s,ref)
            if dest.endswith('.pdf'):linked.add(dest)
    assert ads=={'dots/adults/'+s+'.html' for s in ['for-adults-printable','free-printable','printable']},ads
    assert ga==ads|{'dots/difficulty/hard-printable.html','dots/difficulty/extreme-printable.html',
                    'about.html','terms.html','contact.html','pricing.html'},ga
    for s,p in paths.items():
        if p.suffix in ('.html','.css','.js','.svg','.py','.json','.cjs'):
            text=p.read_text()
            assert not re.search(r'clarity[.]ms|ui3yobacy1|mazesforfun|pbnify|scikit-image|r2[.]dev/image/',text,re.I),s
            if p.suffix=='.js':assert not re.search(r'adsbygoogle|googletagmanager',text),s
    redirects=json.loads(paths['vercel.json'].read_text())['redirects']
    assert len({r['source'] for r in redirects})==len(redirects)
    for r in redirects:
        dest=r['destination'][1:]
        assert r['permanent'] and dest in paths and r['source'][1:] not in paths,r
        assert Path(r['source']).suffix==paths[dest].suffix,r
    for old,dest in baseline['recovered'].items():
        assert any(r['source']==old and r['destination']==dest for r in redirects),old
    assert linked=={s for s in media if s.endswith('.pdf')},'Resolve orphan PDFs'
    total=0
    for s in sorted(media):
        entry=inventory[s]
        f=paths[s]
        assert entry['source'] and entry['sha256']==digest(f),('Source or revision needs review',s)
        if f.suffix=='.svg':etree.parse(str(f))
        if f.suffix in ('.png','.jpg','.webp','.ico'):
            with Image.open(f) as im: im.load()
        if f.suffix!='.pdf':continue
        with fitz.open(f) as doc:
            assert not doc.needs_pass and len(doc)==entry['pages'] and doc.metadata['author']=='GenPrintable',s
            total+=len(doc)
            for p in doc:
                factor=min(.55,850/p.rect.height)
                pix=p.get_pixmap(matrix=fitz.Matrix(factor,factor),colorspace=fitz.csGRAY)
                assert sum(v < 213 for v in pix.samples)>400,('Inspect blank page',s,p.number)
                assert not re.search('mazesforfun|personal use only',p.get_text(),re.I),s
                assert not any(l.get('uri') and urlsplit(l['uri']).hostname!='genprintable.com' for l in p.get_links()),s
            if 'points' in entry:
                points=entry['points']
                trace=doc[0].get_texttrace()
                labels=[''.join(chr(c[0]) for c in span['chars']) for span in trace if span['size']<10]
                assert labels==[str(i) for i in range(1,points+1)],s
                assert len(doc[0].get_drawings())==points,s
                assert len(doc)==2 and 'ANSWER' in doc[1].get_text(),s
    print(f'{len(sitepages)} sitemap routes, {len(pages)} HTML, {len(media)} reviewed assets, {len(linked)} PDFs / {total} pages, {len(redirects)} redirects, {len(ga)} analytics, {len(ads)} ad loaders')
if __name__=='__main__':
    check()
