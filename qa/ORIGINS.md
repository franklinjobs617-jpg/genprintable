# Public release checks

Review the entire tracked delivery tree, including old direct URLs and files outside the sitemap. The inventory in [assets.json](assets.json) binds each worksheet, image, font and preview to its SHA-256 revision and source. A changed or unlisted asset needs a source review before updating that record. A hash detects changes. It cannot determine copyright ownership.

## Artwork and printable inventory

- The existing worksheet builders in scripts produce 58 PDFs. On the cleanup branch, a separate rebuild of those files yielded 231 matching page images at 0.65 scale with PyMuPDF. The same rebuild reproduced the pixels of 64 WebP previews. Run the builders in this order in a clean copy of the repository, with Python, ReportLab, Pillow and PyMuPDF.
  1. build_printables.py
  2. build_adult_dot_packs.py
  3. build_heart_mazes.py
  4. build_christmas.py
  5. build_printable_collections.py
  6. build_stained_glass.py
  7. build_tidal_rose.py
  8. build_pilot_printable_previews.py
- The two Avery files are browser exports, using Andika, 92, dotted letters, three repeats and a blank copy line. Their A4 and Letter raster output matched the current site tool in the test browser. The Avery preview depicts that sheet. The lettering and Ridge Lake SVG were introduced in 30574e9. The kite geometry and its corresponding preview were introduced in 1bc760e.
- scripts/build_studio.py draws the cup, auto-trace samples and two circular mazes. It reads the editable dots of the lamp and cup from the tool. Both print studies and both mazes include an answer on page 2. The owl illustration uses the six template pieces in owl_craft.
- scripts/build_poster_studies.py draws four original posters and a personal timing sheet. The poster files include 600, 750, 1500 and 1800 numbered dots. Their filenames are historical. The portrait is an invented geometric face. The chart records the user's own times. The 500–1000 abstract link leads to the 720-point set.
- The new A3 coloring file is a print layout of the seven-color Ridge Lake outline, filled artwork and key saved from script/color-studio.js. It uses the editable project SVG. The old coloring application and its code have been retired. The fish guide uses the local outline and its exported worksheet.
- The logo, favicon and seasonal sleigh are site decoration. The logo was introduced in 1bc0318 and the seasonal scene in bb78df3. Keep author records for brand artwork with the owner. A first commit alone is insufficient to establish a license.
- Site worksheet terms allow personal, homeschool and classroom printing. User uploads and remote service output must never be added to the downloadable collection without separate permission and review.

## Software and data boundaries

The locally distributed jsPDF build includes its license. The three locally hosted handwriting fonts have adjacent OFL files. Tailwind, Font Awesome, Google Fonts, OpenCV and html2canvas are runtime dependencies on applicable pages. Keep library licensing and version review separate from worksheet permissions. No remote stock images or remote PDF worksheets are required for the examples.

The home page, tools, children's collections and error page must not load advertising or analytics. Only the three /dots/adults/ collection pages include the ad loader. Analytics is allowed there, on two difficulty pages and on About, Contact, Terms, Privacy and Pricing. Only the optional prompt and background processing features may send their specified inputs, after a separate user action and explicit confirmation for each request. External processing is never part of the worksheet tests. Review consent behavior, account configuration, regional requirements and the actual audience separately before enabling ad serving. A checkbox alone does not establish age or parental consent.

## Verification before release

1. Run `python qa/audit.py` with lxml, PyMuPDF and Pillow. Inspect the complete file list and compare all first-party URLs with prior search landings and public links. Check all new or changed source artwork and material licenses. Keep a copy of private permission evidence outside this repository.
2. Run `python -m http.server 8767` at the repository root. In another shell run `python qa/browser.py` with Playwright Chromium installed. Alternatively set SITE to a preview origin and BROWSER to the Chromium binary. Use a clean profile. The test denies analytics, advertising and optional processing requests. It must fail if a tested editor attempts one. Screens and downloaded proofs go in out/ by default. Use test names and self-authored pictures only. Local dependency caching is optional.
3. Examine the first export before changing any setting, the solved version, invalid settings and recovery. Check dot numbering against the actual points, printable margins, the answer sheet and readability. Confirm color selection at the corners and compare all exported formats. Print a sample on paper for changes affecting fine lines or small type. Inspect touch controls and navigation on narrow screens.
4. Read the deployed status and final URL for each redirect in vercel.json. A local static server cannot validate hosting redirects. Check the custom 404 with a genuinely unknown path. It must return 404, with no advertising or tracking. Check that new PDFs return a PDF body and that legacy URLs no longer serve retired content. Review old deployment access and third-party caches separately.
5. Verify a clean search metadata diff against [routes.json](routes.json), derived from a985edb. Review intentional changes separately. Check that the sitemap, verification, robots.txt and ads.txt still match. Never submit a review request from tests.
