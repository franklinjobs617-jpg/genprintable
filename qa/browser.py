"""Exercise the served build. SITE should point to a test server. Synthetic inputs only."""
import os, re, sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
import fitz

site = os.getenv('SITE','http://127.0.0.1:8767').rstrip('/')
out = Path(os.getenv('PROOF','out'))
out.mkdir(exist_ok=True)
root = Path(__file__).resolve().parents[1]
tags = re.compile('googlesyndication|googletagmanager|google-analytics|clarity[.]ms|doubleclick|googleadservices|/collect')
def run(browser,w):
    ctx = browser.new_context(viewport={'width':w,'height':860},is_mobile=w<700,has_touch=w<700,ignore_https_errors=bool(os.getenv('TEST_PROXY')))
    page = ctx.new_page()
    page.set_default_timeout(10500)
    bad,errors = [],[]
    page.on('pageerror',lambda e: errors.append(str(e)[:180]))
    def request(r):
        url = r.request.url
        if tags.search(url) or '/api/' in url or b'Zivoryqa' in (url.encode()+(r.request.post_data_buffer or b'')):
            bad.append(url[:68])
            return r.abort()
        cache = os.getenv('CACHE')
        if cache and urlsplit(url).hostname!=urlsplit(site).hostname:
            key = 'tw' if 'cdn.tailwindcss.com' in url else 'cv' if 'opencv.js' in url else ''
            if key: return r.fulfill(path=str(Path(cache)/key),content_type='text/javascript')
            if 'html2canvas' in url and (Path(cache)/'html2canvas').exists(): return r.fulfill(path=str(Path(cache)/'html2canvas'),content_type='text/javascript')
            if 'html2canvas' not in url: return r.abort()
        return r.continue_()
    page.route('**/*',request)
    def go(path):
        res = page.goto(site+'/tools/'+path+'.html',wait_until='domcontentloaded',timeout=35000)
        assert res.status == 200
        page.wait_for_timeout(400)
        page.evaluate("""async()=>{for (const img of document.images) { if(img.getAttribute('src')) { img.loading='eager'; await img.decode(); } }}""")
        assert page.evaluate('document.documentElement.scrollWidth')<=w, 'overflow '+path
    def shot(label):
        page.screenshot(path=str(out/f'{w}-{label}.png'))
    def download(btn,name,ext='pdf',pages=1):
        dst=out/f'{w}-{name}.{ext}'
        with page.expect_download(timeout=20000) as d:
            page.locator(btn).first.click()
        d.value.save_as(dst)
        assert dst.stat().st_size > 400
        if ext=='pdf':
            with fitz.open(dst) as doc:
                assert len(doc)==pages
                for i,p in enumerate(doc):
                    pic=p.get_pixmap(matrix=fitz.Matrix(.85,.85),colorspace=fitz.csGRAY)
                    data=pic.samples
                    assert sum(v<190 for v in data)>1500,(name,'blank page')
                    pic.save(out/f'{w}-{name}-{i}.png')
        print(w,name,dst.stat().st_size,flush=True)
    def maze():
        go('maze-generator')
        shot('maze')
        download('.maze-actions [data-export="pdf"]','first')
        download('[data-export="pdf-pair"]','pair',pages=2)
        page.click('#show-route')
        download('.maze-actions [data-export="pdf-key"]','answer')
        download('#btn-pdf-header' if w>=1024 else '.maze-actions [data-export="pdf"]','student')
        assert (out/f'{w}-student-0.png').read_bytes()==(out/f'{w}-first-0.png').read_bytes()
        page.click('#easy-maze')
        assert '8 × 8' in page.inner_text('#maze-status')
        assert page.locator('#entry').input_value() == 'horizontal'
        assert (out/f'{w}-pair-0.png').read_bytes()==(out/f'{w}-first-0.png').read_bytes()
        assert (out/f'{w}-pair-1.png').read_bytes()==(out/f'{w}-answer-0.png').read_bytes()
        assert (out/f'{w}-pair-0.png').read_bytes()!=(out/f'{w}-answer-0.png').read_bytes()
        if w<1024:page.locator('button[aria-controls="sidebar-drawer"]:visible').last.click()
        page.fill('#width','0')
        assert page.is_disabled('#btn-pdf-sidebar')
        page.fill('#width','8')
        page.select_option('#entry','vertical')
        page.click('#create-maze')
        download('#download','vertical','png')
        page.fill('#color','#ffffff')
        assert page.is_disabled('#btn-pdf-sidebar')
    def dots():
        go('connect-the-dots')
        page.click('#try-fish')
        page.locator('#download-pdf-btn:enabled').wait_for(timeout=30000)
        print(w,page.inner_text('#edit-status'),flush=True)
        assert '25' in page.inner_text('#points-counter')
        shot('fish')
        if w<1024:
            page.click('#settings-toggle')
            page.click('.sheet-done')
            assert page.get_attribute('#settings-toggle','aria-expanded') == 'false'
        download('#download-png-btn','fish-worksheet','png')
        from PIL import Image
        with Image.open(out/f'{w}-fish-worksheet.png') as image:
            assert image.size == (2480,3508) and image.convert('L').getextrema()[0] < 90
        assert page.locator('[name="hint-type"]:checked').input_value()=='no'
        # Check actual ink bounds of the exported fish labels, not just the count.
        shapes=page.evaluate("""() => {
            const proto=CanvasRenderingContext2D.prototype;
            const orig=proto.fillText, arc=proto.arc;
            const boxes=[],dots=[];
            proto.fillText=function(t,x,y,...rest) {
                if (/^[0-9]+$/.test(t)) {
                    const m=this.measureText(t);
                    boxes.push([+t,x-m.actualBoundingBoxLeft,y-m.actualBoundingBoxAscent,x+m.actualBoundingBoxRight,y+m.actualBoundingBoxDescent]);
                }
                return orig.call(this,t,x,y,...rest);
            };
            proto.arc=function(x,y,r,...rest) {dots.push([x,y,r]);return arc.call(this,x,y,r,...rest);};
            try {document.querySelector('#font-size-slider').dispatchEvent(new Event('input'));}
            finally {proto.fillText=orig;proto.arc=arc;}
            return {boxes,dots};
        }""")
        assert sorted(b[0] for b in shapes['boxes'])==list(range(1,26))
        assert len(shapes['dots'])==25
        for i,x1,y1,x2,y2 in shapes['boxes']:
            for j,u1,v1,u2,v2 in shapes['boxes']:
                assert i==j or x2<u1 or u2<x1 or y2<v1 or v2<y1,('labels overlap',i,j)
            for x,y,r in shapes['dots']:
                assert max(x1-x,0,x-x2)**2 + max(y1-y,0,y-y2)**2 > r*r,('dot collision',i)
        download('#download-pdf-btn','fish')
        assert page.evaluate('''() => {
          const el=document.createElement("canvas"), ctx=el.getContext("2d");
          return DotLayout.place(ctx,[{x:800,y:1000},{x:808,y:1002}],{x:804,y:1001},70,17.5,String).length===2;
        }''')
        for n in range(4):
            go('connect-the-dots')
            page.locator('#examples-content img').nth(n).click()
            page.locator('#download-pdf-btn:enabled').wait_for(timeout=25000)
            assert not page.inner_text('#layout-warning')
        for button in ['edit-coffee','edit-lamp','try-kite']:
            go('connect-the-dots')
            page.click('#'+button)
            page.locator('#download-pdf-btn:enabled').wait_for(timeout=25000)
            download('#download-pdf-btn',button)
    def privacy():
        go('connect-the-dots')
        page.click('#ai-choice-card')
        page.fill('#ai-prompt-input','Zivoryqa')
        page.click('#generate-ai-image-btn')
        page.wait_for_timeout(200)
        page.click('#pick-image')
        page.set_input_files('#image-loader', {'name':'Zivoryqa.png','mimeType':'image/png','buffer':(root/'images/fish-outline.png').read_bytes()})
        page.click('#btn-select-photo')
        assert page.is_visible('#image-type-modal')
        assert not page.is_checked('#allow-photo')
        page.click('#btn-select-manual')
        page.locator('#draw-canvas').wait_for()
        go('tracing-generator')
        page.evaluate("""() => {
            const size = document.querySelector('#fontSizeRange');
            size.value = 92;
            document.querySelector('#addCopyLine').checked = true;
            size.dispatchEvent(new Event('input'));
        }""")
        for fmt in ['a4','letter']:
            page.select_option('#paperSize',fmt)
            download('#downloadBtn','avery-'+fmt)
            with fitz.open(out/f'{w}-avery-{fmt}.pdf') as fresh, fitz.open(root/'printable-pdf/worksheets'/f'avery-dotted-name-{fmt}.pdf') as original:
                assert fresh[0].rect.width==original[0].rect.width
                print(w,fmt,'Avery raster match',fresh[0].get_pixmap().samples==original[0].get_pixmap().samples,flush=True)
        page.select_option('#paperSize','a4')
        if w<1024:page.click('#trace-edit')
        page.fill('#inputText','Zivoryqa')
        page.wait_for_timeout(700)
        if w<1024:page.click('[aria-label="Close worksheet settings"]')
        download('#downloadBtn','name')
        if w<1024: page.click('#trace-edit')
        page.fill('#inputText','Milo\n  \nAvery\nSam')
        if w<1024:page.click('[aria-label="Close worksheet settings"]')
        assert '3 learners' in page.inner_text('#export-status')
        download('#downloadBtn','class',pages=3)
        with fitz.open(out/f'{w}-class.pdf') as doc, fitz.open(out/f'{w}-avery-a4.pdf') as one:
            # The footer page number changes, but the learner's rows must match the solo export.
            area = fitz.Rect(0,0,595,775)
            assert doc[1].get_pixmap(clip=area).samples == one[0].get_pixmap(clip=area).samples
        page.click('#pageNext')
        assert 'Avery' in page.inner_text('#learnerPreview')
        if w<1024: page.click('#trace-edit')
        page.fill('#inputText','Avery\n' * 13)
        assert page.is_disabled('#downloadBtn')
        page.fill('#inputText','   ')
        assert page.is_disabled('#downloadBtn')
        page.fill('#inputText','Milo\nAvery\nSam')
        assert not page.is_disabled('#downloadBtn')
        page.check('#together')
        page.fill('#lineCopies','1')
        page.uncheck('#addCopyLine')
        if w<1024: page.keyboard.press('Escape')
        download('#downloadBtn','together',pages=1)
    def words():
        go('word-search-generator')
        download('.word-download','words',pages=2)
        if w<1024: page.click('#settings-toggle')
        page.fill('#input-words','TOOLONGFORTHISWORKSHEET')
        page.wait_for_function("document.querySelector('.word-download').disabled")
        assert 'TOOLONGFORTHISWORKSHEET' in page.inner_text('#omitted-words')
        page.fill('#input-words','RAIN\nTREE\nTOOLONGFORTHISWORKSHEET')
        page.wait_for_function("!document.querySelector('.word-download').disabled")
        if w<1024: page.keyboard.press('Escape')
        for choice in ['puzzle','key']:
            page.select_option('#pdf-contents',choice)
            assert '1 page' in page.inner_text('#print-summary')
            download('.word-download','words-'+choice)
            with fitz.open(out/f'{w}-words-{choice}.pdf') as doc:
                txt=doc[0].get_text()
                assert ('ANSWER KEY' in txt)==(choice=='key')
                assert 'TOOLONGFORTHISWORKSHEET' not in txt
    def craft():
        go('cut-and-paste-crafts2')
        page.wait_for_selector('#uploadBtn:enabled',timeout=35000)
        if page.locator('html').get_attribute('lang')=='en':page.click('#language')
        assert '就绪' in page.inner_text('#statusMessage')
        page.set_input_files('#fileInput',str(root/'images/fish-outline.png'))
        page.wait_for_function("document.querySelector('#statusMessage').innerText.includes('识别到')")
        page.locator('#mainCanvas').click()
        page.locator('.part-preview').first.wait_for()
        page.locator('#partColor').fill('#156453')
        page.click('#language')
        assert '1 piece' in page.inner_text('#statusMessage')
        download('#exportPdfBtn','craft')
        page.click('#deletePartBtn')
        assert page.is_disabled('#exportPdfBtn')
        # Removing a piece leaves the source drawing on the canvas.
        assert page.is_hidden('#fishStart') and page.is_enabled('#sampleBtn')
        page.once('dialog', lambda dialog: dialog.accept())
        page.click('#clearAllBtn')
        page.click('#fishStart')
        page.wait_for_function("document.querySelector('#statusMessage').innerText.includes('inside an outline')")
        page.locator('#mainCanvas').click()
        download('#exportPdfBtn','craft-example')
    def color():
        go('color-by-number')
        page.wait_for_selector('#outline-canvas:visible')
        shot('color')
        page.click('[data-view="img"]')
        page.click('#clear')
        page.locator('#img-canvas').scroll_into_view_if_needed()
        box=page.locator('#img-canvas').bounding_box()
        page.mouse.click(box['x']+1,box['y']+1)
        assert '#f9e5ac' in page.get_attribute('#swatches button','aria-label')
        page.mouse.click(box['x']+box['width']-1,box['y']+box['height']-1)
        assert page.locator('#swatches button').count()==2
        page.click('#generate')
        assert not page.is_disabled('[data-save="outline"]')
        for k in [4,7]:
            page.click(f'[data-preset="{k}"]')
            page.wait_for_function("count=>document.querySelector('#feedback').textContent.startsWith(count+' colors ·')",arg=k)
            for v in ['outline','filled','key']:download('[data-save="'+v+'"]',v+str(k),'png')
        page.set_input_files('#fileBrowser',str(root/'images/dot-studies/cup-scene.png'))
        page.wait_for_selector('#img-canvas:visible')
        page.click('#generate')
        download('[data-save="outline"]','own-outline','png')
    for test in [maze,dots,privacy,color,words,craft]:
        if sys.argv[1:] and test.__name__ not in sys.argv: continue
        try:
            test()
            assert not bad and not errors,(bad,errors)
            print(w,test.__name__,'PASS',flush=True)
        except Exception as err:
            import traceback
            traceback.print_exc()
            failures.append((w,test.__name__))
            print(w,test.__name__,'FAIL',str(err)[:370],errors,bad,flush=True)
            print(page.locator('body').inner_text()[-300:],flush=True)
            shot('error-'+test.__name__)
        errors.clear()
        bad.clear()
    ctx.close()

failures=[]
with sync_playwright() as pw:
    proxy={'server':os.environ['TEST_PROXY'],'bypass':'localhost,127.0.0.1'} if os.getenv('TEST_PROXY') else None
    browser=pw.chromium.launch(executable_path=os.getenv('BROWSER'),args=['--disable-dev-shm-usage'],proxy=proxy)
    for width in [1440,390]: run(browser,width)
    browser.close()
assert not failures,failures
