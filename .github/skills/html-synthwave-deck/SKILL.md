---
name: html-synthwave-deck
description: Create a self-contained HTML slide deck with a retro synthwave / 80s outrun theme (neon gradient title, striped sun, perspective grid, palms), keyboard navigation, slide counter, speaker notes and an optional live-demo slide pattern. Use when the user asks for an HTML presentation, talk deck, Tech SHOT slides, or a "synthwave/retro/outrun" deck.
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
   | `{{SPEAKER_NAME}}`, `{{SPEAKER_ROLE}}`, `{{SPEAKER_META}}` | Bottom-left byline |
   | `{{BADGE}}` | 2–3 letter monogram bottom-right |
   | `{{SECTION_KICKER}}`, `{{SLIDE_HEADING}}` | Content slide label + heading |
3. Duplicate `<section class="slide slide--content">` for each content slide. Keep ≤ 4 bullets per slide; put one takeaway in the `.panel`.
4. Put speaker notes in `<aside class="notes">` inside each slide.
5. Verify `Select-String -Path <talk>\index.html -Pattern '\{\{'` returns nothing, then open the file.

## Slide types

- `slide--title` + `data-scene="full"`: sun, palms, bright grid.
- `slide--content` + `data-scene="dim"`: grid dimmed for readability.
- `slide--demo` (commented-out pattern in the template): a `.panel` with a `.btn[data-action]` and a `.demo-console[data-output]`. Uncomment, give it a unique `data-demo="..."`, and wire the click handler in the `// ===== Demo wiring` block at the end of the script (typically `fetch` to a local backend). Each slide fires a `slide:enter` event when shown, useful for auto-loading demo state.

## Controls

`→ ↓ Space PgDn` next · `← ↑ PgUp` back · `Home/End` · `F` fullscreen · `N` speaker notes · URL `#3` jumps to slide 3. Keys are ignored while typing in inputs/buttons on demo slides.

## Re-skinning

All colors and fonts are CSS variables in `:root` at the top of the template. The stage is a fixed 1600×900 canvas scaled to fit any screen, so layout is pixel-stable on any projector.

## Present

Open `index.html` directly in Edge/Chrome (double-click, or `Start-Process <talk>\index.html`), press `F`. If a demo slide calls a local backend, serve the deck from that backend or allow CORS from `null`/`file://`.
