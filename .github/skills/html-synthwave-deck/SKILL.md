---
name: html-synthwave-deck
description: Create a self-contained HTML slide deck with a retro synthwave / 80s outrun theme (neon gradient title, striped sun, perspective grid, palms), keyboard navigation, slide counter and an optional live-demo slide pattern. Use when the user asks for an HTML presentation, talk deck, Tech SHOT slides, or a "synthwave/retro/outrun" deck.
---

# HTML synthwave deck

Template: `assets/template.html` (single file: inline CSS + JS, only external dependency is Google Fonts with system fallbacks).

## Create a new deck

1. Copy `assets/template.html` to `<talk>/index.html` (e.g. `deck/index.html`).
2. Replace every `{{PLACEHOLDER}}`:
   | Placeholder | Meaning |
   |---|---|
   | `{{DECK_TITLE}}` | Browser tab title |
   | `{{KICKER}}` | Small mono label above the title (rendered as `// LABEL`) |
   | `{{TITLE_LINE_1}}`, `{{TITLE_LINE_2}}` | Big neon title, keep each line ≤ ~10 chars at 128px |
   | `{{SECTION_KICKER}}`, `{{SLIDE_HEADING}}` | Content slide label + heading |
3. Duplicate `<section class="slide slide--content">` for each content slide. Keep ≤ 4 bullets per slide; put one takeaway in the `.panel`.
4. Verify `Select-String -Path <talk>\index.html -Pattern '\{\{'` returns nothing, then open the file.

## Slide types

- `slide--title` + `data-scene="full"`: sun, palms, bright grid.
- `slide--content` + `data-scene="dim"`: grid dimmed for readability.
- `slide--demo` (commented-out pattern in the template): a `.panel` with a `.btn[data-action]` and a `.demo-console[data-output]`. Uncomment, give it a unique `data-demo="..."`, and wire the click handler in the `// ===== Demo wiring` block at the end of the script (typically `fetch` to a local backend). Each slide fires a `slide:enter` event when shown, useful for auto-loading demo state.
- Live status panel (polling): for long-running jobs, listen for `slide:enter` on `document`, start `setInterval(fetch, 10000)` when `e.target` is the demo slide and clear it on any other slide. Show a status chip and an `offline` fallback with the start command if the fetch fails. Example: slide 6 of `deck/index.html` + `demo/status-api`.
- Static + live toggle: when live data is optional, make the static view the default (works offline) and add a small `Summary / Live` toggle top-right that fetches on first click and resets to static when another slide is entered. Example: the "What changed" slide (`data-demo="diff"`).

## Diagram components (use inside `slide--content`)

- `.flow`: left-to-right pipeline. `.node` boxes (`<b>` title + `<span>` text) separated by `<div class="arrow">&rarr;</div>`. `.node--hot` highlights the key box (wider, magenta). Add `.chips > .chip` for small tags.
- `.steps`: grid of 4 numbered `.step` cards (`.n` number, `<h4>`, `<p>`). `.step--win` makes the final step yellow. `.steps--2` makes a 2×2 grid (e.g. four options); `<span class="tag">` after the `<h4>` text adds a small mono label (`.tag--hot` = magenta).
- `.loopback`: small mono caption under a flow/steps row (`<b>&#8635;</b> text`).
- `.panel.wide` / `.cols.wide`: panel or two-column row with top spacing. `.panel.warn`: yellow warning panel. `<pre class="codeblock">` inside a panel shows a short file/JSONL sample (wraps, mono cyan).
- Keep slides to one diagram + at most one panel row. Don't use inline styles.

## Speaker notes

Notes live inside each slide as `<aside class="notes">` (hidden on the slide). The **Notes** button in the bottom-right nav toggles a panel (bottom-left, max 60vw / 50vh, scrolls) that shows the current slide's notes and follows navigation. Per slide: timing line, the spoken lines as a list, **Point at** and **Bridge**. Put "Possible questions" in the notes of the last (discussion) slide. Don't keep a separate notes file. Write the story around one concrete example the audience recognises. Only state what's publicly documented.

## Navigation (fixed rules, keep them)

- **Only** `←` (back) and `→` (forward). No other hotkeys: no Space/PgUp/PgDn/Home/End, no fullscreen key, no notes key, no click-to-advance.
- A minimal nav in the bottom-right corner: `NOTES  ‹  01 / 05  ›` with a notes toggle (button only, no key), prev/next buttons and a current/total counter. Prev is disabled on the first slide and next on the last.
- No fullscreen in v1. Use the browser's own F11 if needed.
- Arrow keys are ignored while focus is in an input/textarea on demo slides.
- The URL hash (`#3`) tracks the current slide, so reloading keeps your place.
- Every new deck must keep this navigation as is. Don't add new shortcuts unless the user asks for them.

## Re-skinning

All colors and fonts are CSS variables in `:root` at the top of the template.

## Stage / layout

The stage always fills the whole window (no letterbox, no clipping). `fit()` scales by `s = min(innerWidth/1600, innerHeight/900)` and stretches the logical stage to `innerWidth/s × innerHeight/s` (minimum 1600×900). So:

- Position content from the stage edges (`left/right/top/bottom` px) or with `%`. Never center with `display:grid; place-items:center` on an oversized item; it shifts off-screen.
- Motion: only the blinking kicker cursor animates (shows the deck is live). The grid and everything else stay still. No logo/badge and no speaker byline on the title slide.
- Keep anything placed near the bottom-right clear of the nav (nav: `right:56px; bottom:40px`).

## UI test before saying done (required)

Serve over http (Playwright blocks `file://`): `python -m http.server 8767 --directory <talk>`. Then, in one sequential Playwright script (not parallel calls), for each viewport 1280×720, 1536×730, 1920×1080, 1992×1150, 1000×900:

1. Load `#1`, screenshot; go to every slide with `ArrowRight` and screenshot after the fade (wait for `transitionend`, or ≥700 ms with the page in front).
2. Assert: stage rect = window (left/top 0, right/bottom = viewport), nav fully inside the window with padding, no overlap between nav and other elements, nothing clipped.
3. Actually look at the screenshots. Delete them before committing.

## Present

Open `index.html` directly in Edge/Chrome (double-click, or `Start-Process <talk>\index.html`). If a demo slide calls a local backend, serve the deck from that backend or allow CORS from `null`/`file://`.
