# Engineering Knowledge Base (`knowledge-base/`)

Static dark-mode engineering documentation site and curated archive built from raw study notes and public research papers. Source directories outside `knowledge-base/` (`/var/home/ombharati/notes/` Markdown folders and `/var/home/ombharati/notes/research-print/`) are strictly read-only inputs.

## Stack & Layout

- **`build.py`** — Single-file Python 3 generator (`markdown`, `pymdown-extensions`, `pygments`, `Pillow` for intrinsic image dimensions + `loading="lazy"`). Wipes and rebuilds `content/` and `site/` deterministically.
- **`content/`** — Curated Markdown chapters (`01-computer-science-and-c/` through `08-ai-and-llm-engineering/`), local diagram assets (`content/assets/`), and copied PDFs (`09-research-papers/`).
- **`site/`** — Generated static web output served as root (e.g., `python3 -m http.server -d /var/home/ombharati/notes/knowledge-base/site 8080`):
  - `index.html` — Homepage with search, `localStorage` (`ekb_study_v1`) study-continuity resume banner, expand/collapse controls, boxed chapter accordions, boxed article/paper grid, and study-materials disclaimer.
  - `articles/ch01-*.html` .. `ch09-*.html` — Article and PDF reader pages with sticky desktop chapter sidebar, mobile slide-out drawer (`inert` + Close), auto-hiding one-hand `.mobile-dock` (`Prev` / `Chapters` / `Contents` / `Next`), slide-up `#toc-sheet`, breadcrumbs, and Previous/Next navigation.
  - `papers/` — Local copies of the 110 public research PDFs.
  - `assets/tokens.css`, `base.css`, `style.css` — Editorial dark design tokens and mobile-first layout styles derived from Stitch (`#121415` canvas, `#1A1C1D` chapter cards, `#0C0E0F` topbar/footer/wells, `#E2E2E3` ink, `#A1A3A4` muted, `SF Pro Display` UI/body + `Tinos` serif headings + `SF Mono`/`JetBrains Mono` code), safe-area insets (`viewport-fit=cover`), `100dvh` drawers/viewer, contained horizontal overflow on equations/tables/code, and `6px` charcoal scrollbar in `.pdf-viewer`.
  - `assets/app.js` — Vanilla JS for chapter accordions, live search, `.code-bar` copy buttons, `#diagram-lightbox` (pinch/pan/wheel zoom for images and Mermaid diagrams), ToC sheet, `ekb_study_v1` scroll/PDF persistence, and windowed LRU `<canvas>` PDF reader with zoom (`0.75x`–`2.5x`) via CDN `pdfjs-dist@4.8.69` (with `<iframe>` fallback). Math and Mermaid load CDN `katex@0.16.11` and `mermaid@11` (monochrome `base` theme) when present.
- **`.stitch/`** — Reference HTML exports and PNG captures downloaded from StitchMCP (`home-user-stitch.html`, `home-user-stitch.png`, `home-monochrome.png`, `article-monochrome.png`, `home-mobile.png`, `article-mobile.png`).

## Design & UI Rule: StitchMCP First

Every UI, layout, or visual change must go through **StitchMCP** before updating CSS or HTML templates in `build.py`:

1. Work from the user's Stitch homepage design (`projects/8105506508589891624/screens/node_5788559784463672785`) and project `projects/2502720589213906882` (monochrome article baselines: `screens/d2721cd5e3dd48689baa58a9e2abc35a` desktop, `screens/9c042123b810414ea896bc8cf1bcc751` mobile).
2. Generate or iterate on the target screen via `StitchMCP` (`edit_screens` / `generate_screen_from_text`), download updated PNG/HTML with `download_file` into `.stitch/`, and inspect the PNG before coding.
3. Preserve the quiet monochrome deep-charcoal boxed visual system (neutral grays + white ink only; keep all color and `font-family` tokens inside `generate_tokens_css()`).

## Edit & Verify Workflow

Always edit `build.py` rather than generated files in `content/` or `site/`. A change is complete only when all checks pass:

1. **Rebuild**:
   ```bash
   python3 /var/home/ombharati/notes/knowledge-base/build.py
   ```
2. **JS syntax**:
   ```bash
   node --check /var/home/ombharati/notes/knowledge-base/site/assets/app.js
   ```
3. **Design & contrast lint (`0 FAIL` required)**:
   ```bash
   FIRST_MD=$(ls /var/home/ombharati/notes/knowledge-base/site/articles/ch01-*.html | head -n1)
   FIRST_PDF=$(ls /var/home/ombharati/notes/knowledge-base/site/articles/ch09-*.html | head -n1)
   node /var/home/ombharati/.gemini/config/skills/hallmark/scripts/sloplint.mjs \
     /var/home/ombharati/notes/knowledge-base/site/index.html "$FIRST_MD" "$FIRST_PDF" \
     /var/home/ombharati/notes/knowledge-base/site/assets/style.css \
     --genre modern-minimal --scope app --render
   ```
4. **Asset & link integrity**: Confirm `0` broken local `href`/`src` paths across `site/index.html` and `site/articles/*.html`, and confirm source folders outside `knowledge-base/` remain unmodified.
